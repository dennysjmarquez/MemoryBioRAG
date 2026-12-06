#!/usr/bin/env python3
"""Rareza local frente a C3 congelado (DEV, en sombra). Protocolo fijado en bc61893:
docs/Mi neurona en el sistema/neurona_sinaptica_estrella/rareza_local/PROTOCOLO_RAREZA_LOCAL.md

Subcomandos:
  desarrollo   80 casos (5 por escenario e idioma): solo comprueba que el arnés funciona.
  reservado    400 casos (25 por celda). Se ejecuta UNA vez; se niega a ejecutarse si el resultado ya existe.
  snapshot     enlaces del agente enmascarados en una COPIA del snapshot de QA (§4.2).
  costo        costo de A0 frente a A1 con caché fría, clave caliente y firma caliente, sobre la copia del snapshot.
  casos        escribe los casos de un conjunto en JSON, para el arnés MCP (scripts/qa_rareza_local_mcp.py).

Ambos brazos ven exactamente la misma base y el mismo pool. El ordenador se pasa por `_ordenar`, que propaga
cualquier excepción: aquí no hay vuelta silenciosa al orden histórico.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sqlite3
import statistics
import sys
import tempfile
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core.memory import anchor_c2  # noqa: E402
from core.memory import c3_units as U3  # noqa: E402
from core.memory.synapses import obtener_asociaciones_enriquecidas  # noqa: E402
import rareza_local_c3 as RL  # noqa: E402

DOCS = ROOT / "docs" / "Mi neurona en el sistema" / "neurona_sinaptica_estrella" / "rareza_local"
RESERVADO = DOCS / "resultados_reservado.json"
IDIOMAS = ("es", "en", "zh", "ja")
ESCENARIOS = ("S1", "S2", "S3", "S4")
POR_CELDA = {"desarrollo": 5, "reservado": 25}
N_BASE = 300
N_DISTRACTORES = 9
PESO, TIPO = 0.70, "co_ocurrencia"
RELOJ = 1793059200.0
N_RELLENO = 36
PALABRAS_POR_RECUERDO = 10

RELLENO_BRUTO = {
    "es": ("sistema datos usuario archivo proceso versión servidor cambio prueba error memoria registro búsqueda "
           "resultado configuración tarea equipo reunión documento página función modelo valor lista cliente red "
           "seguridad código acceso informe fecha mensaje correo nombre problema solución revisión pantalla carpeta "
           "copia permiso tabla"),
    "en": ("system data user file process version server change test error memory record search result "
           "configuration task team meeting document page function model value list client network security code "
           "access report date message email name problem solution review screen folder copy permission table"),
    "zh": ("数据 变化 错误 记忆 记录 结果 配置 任务 会议 功能 模型 安全 报告 日期 消息 邮件 名称 问题 审查 目录 天下 人民 "
           "时间 地方 山水 春天 故事 先生 朋友 世界 历史 文化 生活 工作 学习 意思 心中 自己 国家 社会 经济 发展 关系 方法"),
    "ja": ("データ 処理 版本 試験 誤差 記憶 記録 結果 設定 作業 会議 文書 機能 模型 一覧 顧客 通信 安全 符号 接続 報告 名前 "
           "問題 解決 確認 画面 資料 表示 管理 情報 時間 世界 自分 社会 学校 先生 友達 言葉 気持 仕事 生活 研究"),
}
SEPARADOR = {"es": " ", "en": " ", "zh": "，", "ja": "、"}
_ONSETS = "b d f g k l m n p r s t v z br tr gl kr pl dr".split()
_VOCALES = "a e i o u".split()
_CODAS = ["", "", "n", "r", "l", "k", "s"]
_HAN = "翠岚澜琨珩瑶璟玥钰霁沅芮蓁苒菁筠岫崧峤溟涣澈泓浔沐渝骐骁昀晟煜炜熠烨曦晞淼焱鑫垚犇骉"
_KATA = "カキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモラリルレロガギグゲゴザジズゼゾバビブベボパピプペポ"


def _rareza():
    return anchor_c2._load()[2]["unidades"]


def relleno(idioma, tabla):
    """Palabras comunes presentes en la tabla congelada (r_EV < 0,9); las N_RELLENO primeras válidas."""
    ok = [w for w in RELLENO_BRUTO[idioma].split()
          if U3.unidades_lista(w) and all(tabla.get(u, 1.0) < 0.9 for u in U3.unidades_lista(w))]
    if len(ok) < N_RELLENO:
        raise RuntimeError(f"Relleno insuficiente para {idioma}: {len(ok)}")
    return ok[:N_RELLENO]


class Vocabulario:
    def __init__(self, rng, idioma, tabla, ocupadas):
        self.rng, self.idioma, self.tabla, self.ocupadas = rng, idioma, tabla, ocupadas

    def _candidato(self):
        r = self.rng
        if self.idioma in ("es", "en"):
            return "".join(r.choice(_ONSETS) + r.choice(_VOCALES) + r.choice(_CODAS) for _ in range(3))
        if self.idioma == "zh":
            return "".join(r.sample(_HAN, 2))
        return "".join(r.choice(_KATA) for _ in range(3))

    def nuevo(self):
        for _ in range(10000):
            w = self._candidato()
            us = U3.unidades_lista(w)
            if us and all(u not in self.tabla and u not in self.ocupadas for u in us):
                self.ocupadas.update(us)
                return w
        raise RuntimeError("No se pudo generar un pseudotérmino fuera de la tabla")


def _semilla(*partes):
    return int(hashlib.sha256("|".join(("rareza_local",) + partes).encode()).hexdigest()[:16], 16)


def generar_caso(conjunto, escenario, idioma, i, tabla):
    rng = random.Random(_semilla(conjunto, escenario, idioma, str(i)))
    fill = relleno(idioma, tabla)
    ocupadas = set().union(*(U3.unidades(w) for w in fill))
    voc = Vocabulario(rng, idioma, tabla, ocupadas)
    estructura, n_base = escenario, N_BASE
    if escenario == "S4":
        estructura = ("S1", "S2", "S3", "S3")[i % 4]
        n_base = rng.choice((8, 15, 30))
    filas, vistos = [], set()

    def concepto():
        while True:
            tok = "k" + "%07x" % rng.getrandbits(28)
            c = f"{tok}_{idioma}{rng.getrandbits(32):08x}"
            if tok not in tabla and c not in vistos:
                vistos.add(c)
                return c

    def agregar(terminos, compartidas=(), n_comp=0, rol="fondo"):
        resto = [w for w in fill if w not in compartidas]
        palabras = rng.sample(list(compartidas), n_comp) + rng.sample(resto, PALABRAS_POR_RECUERDO - n_comp)
        palabras += list(terminos)
        rng.shuffle(palabras)
        c = concepto()
        filas.append(dict(concepto=c, contenido=SEPARADOR[idioma].join(palabras), sk=", ".join(terminos), rol=rol))
        return c

    F_R = rng.sample(fill, 8)
    if estructura == "S1":
        P, pista = voc.nuevo(), voc.nuevo()
        raiz = agregar([P, pista], rol="raiz")
        oro = agregar(([P] if rng.random() < 0.5 else []) + [pista], F_R, rng.randint(0, 2), "oro")
        dis = [agregar([P], F_R, rng.randint(0, 2), "distractor") for _ in range(N_DISTRACTORES)]
        for _ in range(n_base):
            agregar([P] if rng.random() < 0.8 else [])
    elif estructura == "S2":
        P, Q, pista = voc.nuevo(), voc.nuevo(), voc.nuevo()
        raiz = agregar([P, Q, pista], rol="raiz")
        oro = agregar([pista], F_R, rng.randint(0, 1), "oro")
        dis = [agregar([P, Q], F_R, rng.randint(1, 3), "distractor") for _ in range(N_DISTRACTORES)]
        for _ in range(n_base):
            agregar([t for t, p in ((P, 0.85), (Q, 0.7)) if rng.random() < p])
    else:
        k = rng.choice((2, 4))
        proyectos = [voc.nuevo() for _ in range(k)]
        raiz = agregar([proyectos[0]], rol="raiz")
        oro = agregar([proyectos[0]], F_R, rng.randint(0, 2), "oro")
        dis = [agregar([rng.choice(proyectos[1:])], F_R, rng.randint(0, 2), "distractor")
               for _ in range(N_DISTRACTORES)]
        for _ in range(n_base):
            agregar([rng.choice(proyectos)])
    orden = filas[:]
    rng.shuffle(orden)
    return dict(id=f"{conjunto}:{escenario}:{idioma}:{i}", conjunto=conjunto, escenario=escenario,
                estructura=estructura, idioma=idioma, n_base=n_base, raiz=raiz, oro=oro, candidatos=[oro] + dis,
                filas=orden)


def casos(conjunto):
    tabla = _rareza()
    return [generar_caso(conjunto, e, l, i, tabla)
            for e in ESCENARIOS for l in IDIOMAS for i in range(POR_CELDA[conjunto])]


def poblar(db, caso):
    db.executemany(
        "INSERT INTO largo_plazo(concepto, categoria, contenido, peso_sinaptico, estado, ultimo_acceso, sinonimos, "
        "creado_en, sustantivos_clave, sustantivos_clave_exactos) VALUES (?, 1, ?, 1.0, 'activo', ?, '', ?, ?, ?)",
        [(f["concepto"], f["contenido"], RELOJ, RELOJ, f["sk"], f["sk"]) for f in caso["filas"]])
    db.executemany("INSERT INTO sinapsis(origen, destino, peso, tipo, creado_en, ultimo_uso) VALUES (?, ?, ?, ?, ?, ?)",
                   [(caso["raiz"], c, PESO, TIPO, RELOJ, RELOJ) for c in caso["candidatos"]])
    db.commit()


def plantilla(destino: Path):
    from core.memory_store import SQLiteMemoryBioRAG
    m = SQLiteMemoryBioRAG(str(destino))
    m.conn.commit()
    m.conn.close()
    con = sqlite3.connect(destino)
    if con.execute("SELECT COUNT(*) FROM largo_plazo").fetchone()[0]:
        raise RuntimeError("La plantilla no está vacía")
    return con


def visible(db, raiz, ordenar):
    store = SimpleNamespace(cursor=db.cursor())
    pool = []

    def _ord(r, p):
        pool.extend(a["concepto"] for a in p)
        return ordenar(store.cursor, r, p)

    fila = obtener_asociaciones_enriquecidas(store, [raiz], estable_por_raiz=True, _ordenar=_ord)
    if not pool:
        raise RuntimeError("El ordenador no se ejecutó")
    return [a["concepto"] for a in fila[raiz]], pool


def brazos():
    cache, cache_inf = RL.CacheRarezaLocal(), RL.CacheRarezaLocal(n0=None)
    return {
        "A0": anchor_c2.rank,
        "A1": lambda cur, r, p: RL.rank_local(cur, r, p, cache=cache),
        "A1_sin_suavizado": lambda cur, r, p: RL.rank_local(cur, r, p, cache=cache_inf),
    }


def puesto(lista, oro):
    return lista.index(oro) + 1 if oro in lista else None


def evaluar_caso(tpl, caso):
    with sqlite3.connect(":memory:") as db:
        tpl.backup(db)
        poblar(db, caso)
        out = dict(id=caso["id"], escenario=caso["escenario"], estructura=caso["estructura"],
                   idioma=caso["idioma"], n_base=caso["n_base"], N=len(caso["filas"]))
        for nombre, ordenar in brazos().items():
            lista, pool = visible(db, caso["raiz"], ordenar)
            if sorted(pool) != sorted(caso["candidatos"]):
                raise RuntimeError(f"Pool inesperado en {caso['id']}")
            out[nombre] = dict(puesto=puesto(lista, caso["oro"]), visible=lista)
    db.close()
    return out


def rr(p):
    return 1.0 / p if p else 0.0


def bootstrap(deltas, n=2000, semilla=2711):
    if not deltas:
        return None
    rng = random.Random(semilla)
    medias = sorted(statistics.fmean(rng.choices(deltas, k=len(deltas))) for _ in range(n))
    return [medias[int(0.025 * n)], medias[int(0.975 * n) - 1]]


def resumir(filas, brazo="A1"):
    d = [rr(f[brazo]["puesto"]) - rr(f["A0"]["puesto"]) for f in filas]
    a0 = [f["A0"]["puesto"] for f in filas]
    a1 = [f[brazo]["puesto"] for f in filas]
    return dict(
        n=len(filas),
        mrr5_A0=round(statistics.fmean(rr(p) for p in a0), 4),
        mrr5_brazo=round(statistics.fmean(rr(p) for p in a1), 4),
        delta_mrr5=round(statistics.fmean(d), 4), ic95=[round(x, 4) for x in bootstrap(d)],
        at1_A0=sum(p == 1 for p in a0), at1_brazo=sum(p == 1 for p in a1),
        at5_A0=sum(p is not None for p in a0), at5_brazo=sum(p is not None for p in a1),
        suben=sum(x > 1e-12 for x in d), bajan=sum(x < -1e-12 for x in d),
        entran_top5=sum(p0 is None and p1 is not None for p0, p1 in zip(a0, a1)),
        salen_top5=sum(p0 is not None and p1 is None for p0, p1 in zip(a0, a1)),
    )


def agregados(filas):
    out = {}
    for brazo in ("A1", "A1_sin_suavizado"):
        g = {}
        g["S1+S2"] = resumir([f for f in filas if f["escenario"] in ("S1", "S2")], brazo)
        for e in ESCENARIOS:
            g[e] = resumir([f for f in filas if f["escenario"] == e], brazo)
            for l in IDIOMAS:
                g[f"{e}/{l}"] = resumir([f for f in filas if f["escenario"] == e and f["idioma"] == l], brazo)
        for l in IDIOMAS:
            g[f"S3+S4/{l}"] = resumir([f for f in filas if f["escenario"] in ("S3", "S4") and f["idioma"] == l], brazo)
        for est in ("S1", "S2", "S3"):
            g[f"S4[{est}]"] = resumir([f for f in filas if f["escenario"] == "S4" and f["estructura"] == est], brazo)
        out[brazo] = g
    return out


def criterios_sinteticos(g):
    a = g["A1"]
    return {
        "P1": a["S1+S2"]["delta_mrr5"] > 0 and a["S1+S2"]["ic95"][0] > 0,
        "P2": a["S3"]["salen_top5"] == 0 and a["S3"]["ic95"][0] >= -0.02,
        "P3": a["S4"]["ic95"][0] >= -0.02 and a["S4"]["salen_top5"] <= 0.02 * a["S4"]["n"],
        "P4": all(a[f"S3+S4/{l}"]["delta_mrr5"] >= -0.01 for l in IDIOMAS),
    }


def correr(conjunto, salida):
    t0 = perf_counter()
    with tempfile.TemporaryDirectory(prefix="rareza_local_") as tmp:
        tpl = plantilla(Path(tmp) / "plantilla.db")
        cs = casos(conjunto)
        filas = [evaluar_caso(tpl, c) for c in cs]
        tpl.close()
    g = agregados(filas)
    res = dict(conjunto=conjunto, protocolo="bc61893", n=len(filas), segundos=round(perf_counter() - t0, 1),
               huella_casos=hashlib.sha256(json.dumps(cs, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
               relleno={l: relleno(l, _rareza()) for l in IDIOMAS},
               agregados=g, criterios=criterios_sinteticos(g), casos=filas)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res


# ---------------------------------------------------------------- snapshot real (§4.2)

def copia_migrada(db: Path, tmp: Path) -> Path:
    copia = tmp / "snap.db"
    src = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    dst = sqlite3.connect(copia)
    src.backup(dst)
    src.close()
    dst.close()
    from core.memory_store import SQLiteMemoryBioRAG
    m = SQLiteMemoryBioRAG(str(copia))     # migra el esquema SOLO en la copia
    m.conn.commit()
    m.conn.close()
    return copia


def raices_enmascarables(db):
    by_root = {}
    for root, a, b, w, kind in db.execute('''
        SELECT l.concepto,s.origen,s.destino,s.peso,s.tipo FROM sinapsis s
        JOIN largo_plazo l ON l.concepto IN (s.origen,s.destino)
        JOIN largo_plazo v ON v.concepto=CASE WHEN l.concepto=s.origen THEN s.destino ELSE s.origen END
        WHERE l.estado='activo' AND v.estado='activo' AND s.origen<>s.destino AND s.peso>=.5
        ORDER BY l.concepto,s.origen,s.destino'''):
        by_root.setdefault(root, []).append((a, b, w, kind))
    out = []
    for root, edges in by_root.items():
        manual = [e for e in edges if e[3] in ("manual", "manual_v7")]
        if len(manual) == 1 and len({b if a == root else a for a, b, _, _ in edges}) >= 8:
            a, b, _w, _k = manual[0]
            out.append((root, a, b, sorted(e[2] for e in edges)[len(edges) // 2]))
    return out


def snapshot(db_path: Path, salida: Path):
    t0 = perf_counter()
    with tempfile.TemporaryDirectory(prefix="rareza_local_snap_") as tmp:
        copia = copia_migrada(db_path, Path(tmp))
        with sqlite3.connect(":memory:") as db:
            src = sqlite3.connect(copia)
            src.backup(db)
            src.close()
            n_activos = db.execute("SELECT COUNT(*) FROM largo_plazo WHERE estado='activo'").fetchone()[0]
            ords = brazos()
            filas = []
            for root, a, b, w in raices_enmascarables(db):
                target = b if a == root else a
                db.execute("SAVEPOINT mask")
                try:
                    db.execute("UPDATE sinapsis SET tipo=?, peso=? WHERE origen=? AND destino=?", (TIPO, w, a, b))
                    fila = dict(id=root, escenario="snapshot", estructura="snapshot", idioma="no_etiquetado")
                    for nombre, ordenar in ords.items():
                        lista, pool = visible(db, root, ordenar)
                        if target not in pool:
                            raise RuntimeError(f"Objetivo no elegible en {root}")
                        fila[nombre] = dict(puesto=puesto(lista, target), visible=lista)
                    fila["pool"] = len(pool)
                    filas.append(fila)
                finally:
                    db.execute("ROLLBACK TO mask")
                    db.execute("RELEASE mask")
        db.close()
    res = dict(base=str(db_path.name), n_activos=n_activos, protocolo="bc61893", segundos=round(perf_counter() - t0, 1),
               A1=resumir(filas, "A1"), A1_sin_suavizado=resumir(filas, "A1_sin_suavizado"), casos=filas)
    a = res["A1"]
    res["criterios"] = {"P5": a["ic95"][0] >= -0.02 and a["salen_top5"] <= a["entran_top5"]}
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res


# ---------------------------------------------------------------- costo (§3)

def _pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def costo(db_path: Path, salida: Path, raices: int):
    with tempfile.TemporaryDirectory(prefix="rareza_local_costo_") as tmp:
        copia = copia_migrada(db_path, Path(tmp))
        db = sqlite3.connect(copia)
        n_activos = db.execute("SELECT COUNT(*) FROM largo_plazo WHERE estado='activo'").fetchone()[0]
        lista = [r for r, in db.execute('''
            SELECT l.concepto FROM largo_plazo l JOIN sinapsis s ON l.concepto IN (s.origen, s.destino)
            WHERE l.estado='activo' AND s.peso>=.5 GROUP BY l.concepto HAVING COUNT(*) >= 6
            ORDER BY l.concepto''')]
        rng = random.Random(2711)
        muestra = sorted(rng.sample(lista, min(raices, len(lista))))
        anchor_c2._load()
        cache = RL.CacheRarezaLocal()
        ordenar_a1 = lambda cur, r, p: RL.rank_local(cur, r, p, cache=cache)  # noqa: E731
        t = {"A0": [], "A1_clave_caliente": [], "A1_firma_caliente": []}
        # Fría: primera llamada de A1 en esta conexión (reconstruye la tabla local).
        t0 = perf_counter()
        visible(db, muestra[0], ordenar_a1)
        fria_total = (perf_counter() - t0) * 1000
        fria_tabla = cache.tiempos["reconstruccion"][0]
        for raiz in muestra:
            for nombre, ordenar in (("A0", anchor_c2.rank), ("A1_clave_caliente", ordenar_a1)):
                t0 = perf_counter()
                visible(db, raiz, ordenar)
                t[nombre].append((perf_counter() - t0) * 1000)
            # Escritura irrelevante en la misma conexión (como el MCP al tocar ultimo_acceso): fuerza la firma.
            db.execute("UPDATE largo_plazo SET ultimo_acceso=ultimo_acceso WHERE concepto=?", (raiz,))
            t0 = perf_counter()
            visible(db, raiz, ordenar_a1)
            t["A1_firma_caliente"].append((perf_counter() - t0) * 1000)
        db.rollback()
        reconstrucciones = []
        for _ in range(5):
            c2 = RL.CacheRarezaLocal()
            c2.tabla(db, anchor_c2._load()[2])
            reconstrucciones.append(c2.tiempos["reconstruccion"][0])
        db.close()
    res = dict(base=db_path.name, n_activos=n_activos, raices=len(muestra), protocolo="bc61893",
               fria=dict(primera_llamada_ms=round(fria_total, 2), reconstruccion_tabla_ms=round(fria_tabla, 2),
                         reconstruccion_repetida_ms=[round(x, 2) for x in reconstrucciones]),
               por_raiz_ms={k: dict(mediana=round(statistics.median(v), 2), p95=round(_pct(v, .95), 2),
                                    max=round(max(v), 2)) for k, v in t.items()},
               eventos_cache=dict(cache.eventos),
               tiempos_cache_ms={k: dict(mediana=round(statistics.median(v), 3), max=round(max(v), 3))
                                 for k, v in cache.tiempos.items() if v})
    m = res["por_raiz_ms"]
    res["criterios"] = {"P7_clave": m["A1_clave_caliente"]["mediana"] <= 1.10 * m["A0"]["mediana"],
                        "P7_firma": m["A1_firma_caliente"]["mediana"] <= 1.10 * m["A0"]["mediana"]}
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("desarrollo")
    d.add_argument("--salida", type=Path, default=Path(tempfile.gettempdir()) / "rareza_local_desarrollo.json")
    sub.add_parser("reservado")
    s = sub.add_parser("snapshot")
    s.add_argument("--db", type=Path, required=True)
    s.add_argument("--salida", type=Path, required=True)
    c = sub.add_parser("costo")
    c.add_argument("--db", type=Path, required=True)
    c.add_argument("--salida", type=Path, required=True)
    c.add_argument("--raices", type=int, default=200)
    k = sub.add_parser("casos")
    k.add_argument("conjunto", choices=sorted(POR_CELDA))
    k.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "desarrollo":
        r = correr("desarrollo", a.salida)
    elif a.cmd == "reservado":
        if RESERVADO.exists():
            raise SystemExit(f"El reservado ya se ejecutó: {RESERVADO}. No se repite.")
        r = correr("reservado", RESERVADO)
    elif a.cmd == "snapshot":
        r = snapshot(a.db, a.salida)
    elif a.cmd == "costo":
        r = costo(a.db, a.salida, a.raices)
    else:
        a.salida.write_text(json.dumps(casos(a.conjunto), ensure_ascii=False))
        print(a.salida)
        return
    r = {k: v for k, v in r.items() if k not in ("casos", "relleno")}
    if "agregados" in r:
        r["agregados"] = {b: {k: v for k, v in g.items() if "/" not in k} for b, g in r["agregados"].items()}
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
