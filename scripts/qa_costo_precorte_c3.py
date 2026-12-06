#!/usr/bin/env python3
"""Costo de C3 en Canal 2 y efecto de un precorte por peso crudo (solo medición; no cambia el motor).

Preguntas (auditoría 06-12-2026, hallazgo #4):
  1. ¿Cuánto cuesta ordenar con C3 una raíz según su número de candidatos (caché fría y caliente)?
  2. Si antes de C3 se recortara a los K candidatos no manuales de mayor peso crudo, ¿cambiaría el top-5 que
     ve el agente? ¿Cuántos vecinos que C3 sí mostraba quedarían fuera?

Trabaja sobre una COPIA de la base indicada (nunca sobre la original). La copia se abre primero con el motor
(`SQLiteMemoryBioRAG`) para aplicar las migraciones de esquema, como hace el gate: sin la columna
`sustantivos_clave_exactos`, C3 falla y Canal 2 vuelve al orden histórico (fallback seguro), lo que invalidaría la
medición. Cada llamada a C3 se cuenta y el script aborta si alguna falla. Solo escribe en la copia (raíces densas
sintéticas). No imprime títulos ni contenidos: solo conteos y tiempos.

Uso:
  python scripts/qa_costo_precorte_c3.py --db snapshots/qa_escape_qcr_20260811.db --salida evidencia.json
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import statistics
import sys
import tempfile
import time
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.memory import anchor_c2  # noqa: E402
from core.memory.synapses import obtener_asociaciones_enriquecidas  # noqa: E402

KS = (25, 50, 100, 250)
FALLOS = []


def c3(cursor, raiz, pool):
    try:
        return anchor_c2.rank(cursor, raiz, pool)
    except Exception as exc:  # se registra y se relanza: el fallback histórico no debe pasar por medición
        FALLOS.append(type(exc).__name__ + ": " + str(exc))
        raise
DENSAS = (100, 250, 500, 1000, 2000, 5000)
REPETICIONES = 3


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def raices_con_candidatos(db, minimo):
    filas = db.execute(
        "SELECT s.origen, s.destino FROM sinapsis s JOIN largo_plazo l ON l.concepto = s.destino "
        "WHERE s.peso >= 0.5 AND l.estado = 'activo' "
        "UNION SELECT s.destino, s.origen FROM sinapsis s JOIN largo_plazo l ON l.concepto = s.origen "
        "WHERE s.peso >= 0.5 AND l.estado = 'activo'").fetchall()
    grado = {}
    for r, v in set(filas):
        if r != v:
            grado[r] = grado.get(r, 0) + 1
    activos = {c for (c,) in db.execute("SELECT concepto FROM largo_plazo WHERE estado = 'activo'")}
    return sorted((r for r, g in grado.items() if g >= minimo and r in activos), key=lambda r: (-grado[r], r)), grado


def precorte(k):
    """Ordenador que recorta a K no manuales por peso crudo antes de C3; lo recortado va al final."""
    def ordenar(store, raiz, pool):
        manual = [i for i, a in enumerate(pool) if a["tipo_sinapsis"] in ("manual", "manual_v7")]
        resto = [i for i, a in enumerate(pool) if i not in set(manual)]
        resto.sort(key=lambda i: (-pool[i]["peso_crudo"], i))
        dentro, fuera = sorted(manual + resto[:k]), resto[k:]
        sub = [pool[i] for i in dentro]
        orden = c3(store.cursor, raiz, sub)
        return [dentro[j] for j in orden] + sorted(fuera)
    return ordenar


def visibles(store, raiz, ordenar=None):
    """Top visible de una raíz. Con ordenador, exige que este haya terminado: si Canal 2 cayó al histórico
    por cualquier excepción (también un error del propio script), se aborta en vez de medir el fallback."""
    if not ordenar:
        return [a["concepto"] for a in obtener_asociaciones_enriquecidas(store, [raiz])[raiz]]
    hecho = []

    def envoltura(r, p):
        out = ordenar(store, r, p)
        hecho.append(1)
        return out
    filas = obtener_asociaciones_enriquecidas(store, [raiz], ordenar_candidatos=envoltura)[raiz]
    if filas and not hecho:
        raise SystemExit("el ordenador no terminó en una raíz: Canal 2 cayó al histórico; medición inválida")
    return [a["concepto"] for a in filas]


def cronometrar(fn):
    t = time.perf_counter()
    out = fn()
    return out, (time.perf_counter() - t) * 1000.0


def medir_real(store, raices, grado):
    filas = []
    for r in raices:
        hist, _ = cronometrar(lambda: visibles(store, r))
        t_hist = min(cronometrar(lambda: visibles(store, r))[1] for _ in range(REPETICIONES))
        con_c3 = visibles(store, r, lambda s, rr, p: c3(s.cursor, rr, p))
        t_c3 = min(cronometrar(lambda: visibles(store, r, lambda s, rr, p: c3(s.cursor, rr, p)))[1]
                   for _ in range(REPETICIONES))
        fila = {"n_candidatos": grado[r], "t_hist_ms": round(t_hist, 3), "t_c3_ms": round(t_c3, 3),
                "c3_cambia_top5_vs_hist": con_c3 != hist}
        for k in KS:
            cortado = visibles(store, r, precorte(k))
            perdidos = [v for v in con_c3 if v not in cortado]
            fila["k%d" % k] = {"activo": grado[r] > k, "top5_cambia": cortado != con_c3, "perdidos": len(perdidos)}
        filas.append(fila)
    return filas


def resumen_real(filas):
    out = {"raices": len(filas),
           "n_candidatos": {"mediana": statistics.median(f["n_candidatos"] for f in filas),
                            "max": max(f["n_candidatos"] for f in filas)},
           "t_hist_ms_mediana": round(statistics.median(f["t_hist_ms"] for f in filas), 3),
           "t_c3_ms_mediana": round(statistics.median(f["t_c3_ms"] for f in filas), 3),
           "t_c3_ms_p95": round(sorted(f["t_c3_ms"] for f in filas)[int(.95 * len(filas)) - 1], 3),
           "t_c3_ms_max": round(max(f["t_c3_ms"] for f in filas), 3),
           "c3_cambia_top5_vs_hist": sum(f["c3_cambia_top5_vs_hist"] for f in filas)}
    for k in KS:
        out["precorte_k%d" % k] = {
            "raices_donde_recorta": sum(f["k%d" % k]["activo"] for f in filas),
            "raices_top5_cambia": sum(f["k%d" % k]["top5_cambia"] for f in filas),
            "vecinos_c3_perdidos": sum(f["k%d" % k]["perdidos"] for f in filas)}
    return out


def raiz_densa(db, n, plantilla):
    """Añade a la COPIA una raíz sintética con n vecinos activos (co_ocurrencia, pesos 0,5–0,99)."""
    raiz = "zz_densa_%d" % n
    cols = [c[1] for c in db.execute("PRAGMA table_info(largo_plazo)")]
    base = dict(zip(cols, plantilla))
    filas = []
    for i in range(n + 1):
        f = dict(base)
        f.update(concepto=raiz if i == 0 else "%s_v%05d" % (raiz, i), estado="activo",
                 contenido="registro sintético %d de prueba de densidad para la raíz %d" % (i, n))
        if "id" in f:
            f["id"] = None
        filas.append([f[c] for c in cols])
    marks = ",".join("?" * len(cols))
    db.executemany("INSERT INTO largo_plazo (%s) VALUES (%s)" % (",".join(cols), marks), filas)
    db.executemany("INSERT INTO sinapsis (origen, destino, peso, tipo) VALUES (?, ?, ?, 'co_ocurrencia')",
                   [(raiz, "%s_v%05d" % (raiz, i), 0.5 + 0.49 * ((i * 7919) % 1000) / 1000.0)
                    for i in range(1, n + 1)])
    db.commit()
    return raiz


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--minimo", type=int, default=6, help="mínimo de candidatos para medir una raíz real")
    a = ap.parse_args()
    sha_original = sha(a.db)
    tmp = tempfile.mkdtemp(prefix="c3_costo_")
    copia = os.path.join(tmp, "copia.db")
    shutil.copyfile(a.db, copia)
    from core.memory_store import SQLiteMemoryBioRAG
    motor = SQLiteMemoryBioRAG(copia)  # migraciones de esquema, solo en la copia
    motor.cerrar_sistema()
    db = sqlite3.connect(copia)
    store = SimpleNamespace(cursor=db.cursor(), conn=db)

    anchor_c2._load.cache_clear()
    r0, _ = raices_con_candidatos(db, a.minimo)
    _, t_frio = cronometrar(lambda: visibles(store, r0[0], lambda s, rr, p: c3(s.cursor, rr, p)))
    raices, grado = raices_con_candidatos(db, a.minimo)
    real = medir_real(store, raices, grado)

    plantilla = db.execute("SELECT * FROM largo_plazo WHERE estado = 'activo' LIMIT 1").fetchone()
    densas = []
    for n in DENSAS:
        r = raiz_densa(db, n, plantilla)
        t_hist = min(cronometrar(lambda: visibles(store, r))[1] for _ in range(REPETICIONES))
        t_c3 = min(cronometrar(lambda: visibles(store, r, lambda s, rr, p: c3(s.cursor, rr, p)))[1]
                   for _ in range(REPETICIONES))
        densas.append({"n_candidatos": n, "t_hist_ms": round(t_hist, 2), "t_c3_ms": round(t_c3, 2),
                       "ms_por_candidato_c3": round(t_c3 / n, 4)})
    db.close()
    shutil.rmtree(tmp)
    if FALLOS:
        raise SystemExit("C3 falló %d veces (la medición caería al histórico): %s" % (len(FALLOS), FALLOS[:3]))
    assert sha(a.db) == sha_original, "la base original cambió"
    out = {"base_sha256": sha_original, "minimo_candidatos": a.minimo, "repeticiones_min_de": REPETICIONES,
           "t_c3_primera_llamada_frio_ms": round(t_frio, 2), "fallos_c3": len(FALLOS), "real": resumen_real(real),
           "densas_sinteticas": densas}
    json.dump(out, open(a.salida, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
