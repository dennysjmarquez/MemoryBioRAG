"""Paso 4, Fase 4A.1: examen propio J1 congelado y puertas E1–E6 (PROTOCOLO_PASO4.md v1.2, §3, §5, §11).

Uso:  python examen_j1.py examen <idioma>      (requiere el mundo W verificado: mundos.py W <idioma>)

Qué hace, en orden, sin entrenar nada:
  1. Pistas de cada recuerdo B ACTIVO de W (§3.1 v1.2, enmienda 4): df contado como U3.unidades(concepto + contenido)
     sobre TODO W (activos y dormidos); especificas(B) = unidades U3 del contenido de B (sin repetir, en orden) con
     df ≤ DF_MAX = 10, FILTRADAS ANTES de muestrear; sueños s ∈ {1..6} × niveles n ∈ {3,2,1} cuando
     |especificas| ≥ n, muestra sha256("B|s|n") sobre especificas. Nunca el nombre de B. Solo B activos: un B no
     activo no puede estar en ninguna L_A (`_SQL_CANAL2` exige l.estado = 'activo'), así que genera 0 preguntas
     (equivalencia exacta, §3.2).
  2. Búsqueda ciega (§3.2): el hijo `repaso` del Paso 2b TAL CUAL (copia limpia A4 sin sinapsis, sin latentes, sin
     asociaciones, sin emergentes; ENV_LIMPIO; buscar_por_frase(limite=6, profundo, sin inferencia,
     ignore_peso_sinaptico)), con la base W en solo lectura y su SHA-256 igual antes y después.
  3. Preguntas (§3.3) q = (A, B) únicas, rescate y dificultad; exclusión de aristas manuales (contadas).
  4. Particiones (§5, enmienda 1): q ∈ h(B) = sha256("p4|idioma|doc(B)") % 5. Solo en Estudio: h(A) ∈ Estudio y
     L_A^E = L_A ∩ Estudio filtrada antes de K_c (como `nodos_lista`); < 2 → descartada (contada). Validación y Guardia
     conservan todo A y L_A completa.
  5. Rasgos de las 17 columnas del ancla con y sin la máscara M(q) = ⋃ U3(p) (§3.4) y los 8 indicadores (§6.2);
     solo para Estudio y Validación. La Guardia SOLO SE CUENTA: no se calculan sus rasgos ni sus métricas.
  6. Puertas E1–E6 y diagnósticos de Estudio ∪ Validación (§11). E4 es el único uso de la verdad de documento antes
     del veredicto (solo Estudio ∪ Validación, para validar el examen).

Salidas:
  paso4_neurona/examen/examen_j1_<l>.json.gz  examen congelado: pistas (texto + unidades + top ciego) y preguntas
                                               (A, B, L_A con tipo y peso, partición, rescate, dificultad, categoría,
                                               pistas que la generaron). SIN documentos ni ninguna otra verdad.
  paso4_neurona/resultados/puertas_<l>.json    E1–E6, diagnósticos, huellas y tiempos.
"""
import gzip
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import mundos as M  # noqa: E402  (fija las rutas de /tmp/paso4 e importa el Ciclo 3 sin modificarlo)

P, C, V = M.P, M.C, M.V
U3 = C.U3
np = C.np
P2B = os.path.abspath(os.path.join(AQUI, "..", "paso2b_examen_rescate_pud"))
sys.path.insert(0, P2B)
import examen_rescate_pud as b  # noqa: E402  (hijo `repaso` y ENV_LIMPIO del Paso 2b, sin cambios)

TMP = os.path.join(M.TMP4, "examen")
EXAMEN = os.path.join(AQUI, "examen")
RES = M.RES
VERSION = "v1.2"
SUENOS, NIVELES, DF_MAX = (1, 2, 3, 4, 5, 6), (3, 2, 1), 10      # v1.2: 6 noches (antes 1–3, como el Paso 2b)
assert (NIVELES, DF_MAX) == (b.NIVELES, b.DF_MAX)
TOP_CIEGO = 5
K_C = C.K_C
N_REPRO = 150
TRABAJOS = int(os.environ.get("P4_TRABAJOS", "2"))
PARTES = {0: "guardia", 1: "validacion", 2: "estudio", 3: "estudio", 4: "estudio"}
GRUPOS = ("sinonimo_explicito", "co_ocurrencia", "pmi_hebbiano")
MANUALES = C.MANUALES
N_BOOT, SEMILLA_E4 = 2000, 2026
# umbrales de las puertas (§11, fijados en v1.1 antes de construir el examen)
E1 = {"estudio": {"preguntas": 150, "B": 60, "A": 40, "documentos": 20},
      "validacion": {"preguntas": 50, "documentos": 10}, "guardia": {"preguntas": 50, "documentos": 10}}
E2_A_MAX, E2_TOP3_MAX, E3_MAX = 0.10, 0.25, 0.80


def h_doc(idioma, doc):
    return int(hashlib.sha256(("p4|" + idioma + "|" + doc).encode()).hexdigest(), 16) % 5


def grupo(t):
    return t if t in GRUPOS else "resto"


# ================================================================== 1. pistas
def texto_concepto(c):
    return C._SUFIJO.sub("", c).replace("_", " ")


def df_W(rec):
    df = Counter()
    for c, x in rec.items():
        df.update(U3.unidades(texto_concepto(c) + " " + x["contenido"]))
    return df


def pistas_de(B, contenido, df):
    """v1.2 (§3.1): primero las unidades específicas (df ≤ DF_MAX), después la muestra de tamaño nivel sobre ellas.
    Devuelve (pistas, número de unidades específicas)."""
    textos = []
    for u in U3.unidades_lista(contenido):
        if u not in textos:
            textos.append(u)
    especificas = [u for u in textos if df.get(u, 0) <= DF_MAX]
    out, vistas = [], set()
    for s in SUENOS:
        for nivel in NIVELES:
            if len(especificas) < nivel:
                continue
            semilla = int(hashlib.sha256(("%s|%d|%d" % (B, s, nivel)).encode()).hexdigest(), 16)
            idx = sorted(random.Random(semilla).sample(range(len(especificas)), nivel))
            unid = [especificas[i] for i in idx]
            p = " ".join(unid)
            if p in vistas:
                continue
            vistas.add(p)
            assert all(df.get(u, 0) <= DF_MAX for u in unid)
            out.append({"x": B, "s": s, "nivel": nivel, "pista": p, "unidades": unid})
    return out, len(especificas)


# ================================================================== 2. búsqueda ciega (hijo del Paso 2b)
def _run_repaso(base, pj, sal):
    e = dict(os.environ)
    e["HOME"] = os.path.join(TMP, "home", hashlib.sha256(repr([base, pj]).encode()).hexdigest()[:16])
    e.update(b.ENV_LIMPIO)
    shutil.rmtree(e["HOME"], ignore_errors=True)
    os.makedirs(e["HOME"])
    p = subprocess.run([sys.executable, os.path.join(P2B, "examen_rescate_pud.py"), "repaso", base, pj, sal], env=e,
                       cwd=P2B, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("falló repaso %s:\n%s" % (pj, p.stderr[-4000:]))
    return json.load(open(sal))


def buscar(base, pistas, d, nombre, trabajos):
    """Reparte las pistas en `trabajos` trozos contiguos (procesos hijo independientes, cada uno con su copia limpia)
    y concatena en el orden original."""
    n = len(pistas)
    cortes = [round(i * n / trabajos) for i in range(trabajos + 1)]
    trozos = []
    for i in range(trabajos):
        pj = os.path.join(d, "%s_%d.json" % (nombre, i))
        json.dump(pistas[cortes[i]:cortes[i + 1]], open(pj, "w"), ensure_ascii=False)
        trozos.append((pj, os.path.join(d, "rep_%s_%d.json" % (nombre, i))))
    with ThreadPoolExecutor(trabajos) as ex:
        reps = list(ex.map(lambda t: _run_repaso(base, t[0], t[1]), trozos))
    regs = [g for r in reps for g in r["registros"]]
    assert [(g["x"], g["pista"]) for g in regs] == [(p["x"], p["pista"]) for p in pistas]
    return regs, [{"vista_fin": r["vista_fin"], "sha_antes": r["sha_antes"], "sha_despues": r["sha_despues"]}
                  for r in reps]


# ================================================================== 3–4. preguntas y particiones
def preguntas(regs, ruta, parte_de, idioma):
    """parte_de: concepto → h(doc) (0..4). Devuelve preguntas y conteos de descartes."""
    cand_A = sorted({A for g in regs for A in g["top"][:TOP_CIEGO] if A != g["x"]})
    li = C.candidatos_sql(ruta, set(cand_A))
    Q, cuenta = {}, Counter()
    for k, g in enumerate(regs):
        B = g["x"]
        enc = B in g["top"][:TOP_CIEGO]
        d_p = 3 if not enc else (1 if g["nivel"] == 3 else 2)
        for A in [c for c in g["top"][:TOP_CIEGO] if c != B]:
            if A not in parte_de:
                cuenta["top_fuera_de_W"] += 1
                continue
            lista = li.get(A, [])[:K_C]
            if len(lista) < 2 or B not in [v for v, _t, _p in lista]:
                continue
            q = Q.get((A, B))
            if q is None:
                q = Q[(A, B)] = {"A": A, "B": B, "pistas": [], "d": 3}
            q["pistas"].append(k)
            q["d"] = min(q["d"], d_p)
    out = []
    for (A, B), q in sorted(Q.items()):
        lista = li[A][:K_C]
        t_AB = next(t for v, t, _p in lista if v == B)
        cuenta["generadas"] += 1
        if t_AB in MANUALES:
            cuenta["excluidas_arista_manual"] += 1
            continue
        hB = parte_de[B]
        parte = PARTES[hB]
        q["parte"] = parte
        q["A_otra_particion"] = PARTES[parte_de[A]] != parte
        if parte == "estudio":
            if PARTES[parte_de[A]] != "estudio":
                cuenta["estudio_descartadas_A_fuera"] += 1
                continue
            lE = [x for x in li[A] if PARTES[parte_de[x[0]]] == "estudio"][:K_C]   # filtro antes del corte
            if len(lE) < 2:
                cuenta["estudio_descartadas_LAE_menor_2"] += 1
                continue
            assert B in [v for v, _t, _p in lE]
            lista = lE
        q["cand"] = [[v, t, float(p)] for v, t, p in lista]
        q["tipo_AB"] = t_AB
        q["rescate"] = q["d"] == 3
        q["categoria"] = "%s|%s" % (grupo(t_AB), "rescate" if q["rescate"] else "orden")
        q["idioma"] = idioma
        out.append(q)
    return out, dict(cuenta)


# ================================================================== 5. rasgos con máscara (§3.4) e indicadores (§6.2)
class RasgosMascara(C.Rasgos):
    """`Rasgos.f` con las unidades de M restadas. Comparte la caché sin máscara; fórmulas de las agujas y r0 intactas."""

    def __init__(self, base, mascara):
        self.rec, self.ru, self.rd = base.rec, base.ru, base.rd
        self._base, self._m, self._c = base, frozenset(mascara), {}

    def f(self, c):
        if c not in self._c:
            fb, m = self._base.f(c), self._m
            vec = {u: v for u, v in fb["vec"].items() if u not in m}
            ks = [u - m for u, _w in fb["kitems"]]
            ss = [u - m for u, _w in fb["sitems"]]
            self._c[c] = {
                "vec": vec, "norma": math.sqrt(sum(v * v for v in vec.values())),
                "todas": fb["todas"] - m, "TS": fb["TS"] - m,
                "kitems": [(u, self.rs(u)) for u in ks if u], "sitems": [(u, self.rs(u)) for u in ss if u],
                "txt_x": fb["txt_x"] - m, "txt_syn": fb["txt_syn"] - m, "tem": fb["tem"],
                "bridges": [u for u in (x - m for x in fb["bridges"]) if u]}
        return self._c[c]


def indicadores_recuerdo(x):
    """(sin dimensiones temáticas declaradas, sin sustantivos_clave, sin bridges, sin syn); excluye auto_generada = 1."""
    return (float(not C.tematicas(x)), float(not C._items(x["sk"])), float(not any(s.strip() for s in x["bridges"])),
            float(not C._items(x["syn"])))


def indicadores(rec, A, v):
    a, w = indicadores_recuerdo(rec[A]), indicadores_recuerdo(rec[v])
    return [a[0], w[0], a[1], w[1], a[2], w[2], a[3], w[3]]


def mascara(q, pistas):
    return set().union(*[U3.unidades(pistas[k]["pista"]) for k in q["pistas"]])


def rasgos_pregunta(q, ras, pistas, con_mascara):
    r = RasgosMascara(ras, mascara(q, pistas)) if con_mascara else ras
    return C.phi({"A": q["A"], "cand": q["cand"]}, r, list(P.COLS))


def puesto_servido(orden, tipos, j_B, subir_manuales):
    m = C.mostrados(orden, tipos, subir_manuales)
    return m.index(j_B) + 1 if j_B in m else 0


def metr(r):
    return (float(r == 1), 1.0 / r if r else 0.0, float(r >= 1))


# ================================================================== comando
def cmd_examen(idioma):
    t0 = time.time()
    rep_W = json.load(open(os.path.join(RES, "mundo_W_%s.json" % idioma)))
    ruta = M.ruta_W(idioma)
    assert P.sha(ruta) == rep_W["sha_base"], "la base W no es la verificada por mundos.py"
    info = json.load(open(ruta + ".info.json"))
    rec, _ar = C.leer3(ruta)
    parte = M.parte_mundo(idioma, "W", info["claves"])          # verdad: solo h(doc) y E4
    parte_de = {c: h_doc(idioma, p["doc"]) for c, p in parte.items()}
    pz = json.load(open(P.PESOS))["modelo"]
    assert pz["columnas"] == ["onehot:" + t for t in C.TIPOS_AUTO] + ["peso"] + list(P.COLS) and pz["eps"] == 0
    mod = P.modelo_de(pz)
    d = os.path.join(TMP, idioma)
    os.makedirs(d, exist_ok=True)

    # 1. pistas (df sobre todo W; pistas solo de B activos: §3.1–3.2 v1.2)
    df = df_W(rec)
    activos = sorted(c for c, x in rec.items() if x["estado"] == "activo")
    todas, n_esp = [], []
    for B in activos:
        ps, ne = pistas_de(B, rec[B]["contenido"], df)
        todas += ps
        n_esp.append(ne)
    for p in todas:   # U3(pista) = unidades de la pista (la máscara usa U3(p))
        assert U3.unidades(p["pista"]) == set(p["unidades"]), p
    t_p = time.time()

    # 2. búsqueda ciega + segundo repaso de los 150 primeros B (E5)
    regs, limp = buscar(ruta, todas, d, "pistas", TRABAJOS)
    primeros = set(activos[:N_REPRO])                                   # E5 v1.2: 150 primeros B activos
    sub = [p for p in todas if p["x"] in primeros]
    regs2, limp2 = buscar(ruta, sub, d, "repro", 1)
    por = {(g["x"], g["pista"]): g["top"] for g in regs}
    repro_iguales = sum(por[(g["x"], g["pista"])] == g["top"] for g in regs2)
    t_b = time.time()

    # 3–4. preguntas y particiones
    Qs, cuenta = preguntas(regs, ruta, parte_de, idioma)
    t_q = time.time()

    # E6
    doc_part = {}
    for c, p in parte.items():
        doc_part.setdefault(p["doc"], set()).add(parte_de[c])
    e6 = {"documentos_en_dos_particiones": sum(len(v) > 1 for v in doc_part.values()),
          "estudio_A_fuera": sum(q["parte"] == "estudio" and PARTES[parte_de[q["A"]]] != "estudio" for q in Qs),
          "estudio_candidatos_fuera": sum(PARTES[parte_de[v]] != "estudio" for q in Qs if q["parte"] == "estudio"
                                          for v, _t, _p in q["cand"]),
          "validacion_A_de_otra_particion": sum(q["parte"] == "validacion" and q["A_otra_particion"] for q in Qs),
          "guardia_A_de_otra_particion": sum(q["parte"] == "guardia" and q["A_otra_particion"] for q in Qs)}
    e6["cumple"] = e6["documentos_en_dos_particiones"] == 0 and e6["estudio_A_fuera"] == 0 \
        and e6["estudio_candidatos_fuera"] == 0

    # E1 (la Guardia solo en números)
    vol = {}
    for pt in ("estudio", "validacion", "guardia"):
        qs = [q for q in Qs if q["parte"] == pt]
        vol[pt] = {"preguntas": len(qs), "B": len({q["B"] for q in qs}), "A": len({q["A"] for q in qs}),
                   "documentos": len({parte[q["B"]]["doc"] for q in qs}),
                   "rescate": sum(q["rescate"] for q in qs), "d": dict(sorted(Counter(q["d"] for q in qs).items()))}
    e1 = {"volumen": vol, "umbrales": E1,
          "cumple": all(vol[pt][k] >= u for pt, us in E1.items() for k, u in us.items())}

    # E2 (Estudio)
    est = [q for q in Qs if q["parte"] == "estudio"]
    porA = sorted(Counter(q["A"] for q in est).values(), reverse=True)
    e2 = {"share_A_max": round(porA[0] / len(est), 4) if est else None,
          "share_top3_A": round(sum(porA[:3]) / len(est), 4) if est else None,
          "umbrales": {"A_max": E2_A_MAX, "top3": E2_TOP3_MAX}}
    e2["cumple"] = bool(est) and e2["share_A_max"] <= E2_A_MAX and e2["share_top3_A"] <= E2_TOP3_MAX

    # 5. rasgos (Estudio y Validación; la Guardia no se toca)
    ras = C.Rasgos(rec, C._tabla("EV"))
    filas = []
    for q in Qs:
        if q["parte"] == "guardia":
            continue
        tipos = [t for _v, t, _p in q["cand"]]
        j_B = [v for v, _t, _p in q["cand"]].index(q["B"])
        Xm = rasgos_pregunta(q, ras, todas, True)
        Xs = rasgos_pregunta(q, ras, todas, False)
        F = np.array([indicadores(rec, q["A"], v) for v, _t, _p in q["cand"]], float)
        assert Xm.shape == Xs.shape == (len(tipos), 17) and F.shape == (len(tipos), 8)
        oA_m, oA_s = C.ordenar(mod, Xm, 0.0), C.ordenar(mod, Xs, 0.0)
        filas.append({"q": q, "piso": puesto_servido(list(range(len(tipos))), tipos, j_B, False),
                      "ancla_m": puesto_servido(oA_m, tipos, j_B, True),
                      "ancla_s": puesto_servido(oA_s, tipos, j_B, True),
                      "masc_cambia_columnas": int((Xm != Xs).any(axis=0).sum()),
                      "indicadores_A": F[0, 0::2].tolist(), "indicadores_v_media": F[:, 1::2].mean(0).tolist()})
    t_r = time.time()

    # E3 (Estudio, con máscara)
    fe = [f for f in filas if f["q"]["parte"] == "estudio"]
    e3 = {"ancla_B_primero": round(sum(f["ancla_m"] == 1 for f in fe) / len(fe), 4) if fe else None,
          "umbral": E3_MAX}
    e3["cumple"] = bool(fe) and e3["ancla_B_primero"] <= E3_MAX

    # E4 (Estudio ∪ Validación; verdad de documento solo aquí)
    doc = {c: p["doc"] for c, p in parte.items()}
    dif_por_A = {}
    for f in filas:
        q = f["q"]
        base = sum(doc[v] == doc[q["A"]] for v, _t, _p in q["cand"]) / len(q["cand"])
        dif_por_A.setdefault(q["A"], []).append(float(doc[q["B"]] == doc[q["A"]]) - base)
    As = sorted(dif_por_A)
    tot = [x for a in As for x in dif_por_A[a]]
    rng = random.Random(SEMILLA_E4)
    boots = []
    for _ in range(N_BOOT):
        m = [x for a in (rng.choice(As) for _ in As) for x in dif_por_A[a]]
        boots.append(sum(m) / len(m))
    boots.sort()
    e4 = {"preguntas": len(tot), "A": len(As), "diferencia_media": round(sum(tot) / len(tot), 4),
          "IC95": [round(boots[int(.025 * N_BOOT)], 4), round(boots[int(.975 * N_BOOT) - 1], 4)],
          "frac_B_mismo_doc": round(sum(doc[f["q"]["B"]] == doc[f["q"]["A"]] for f in filas) / len(filas), 4)}
    e4["cumple"] = e4["IC95"][0] > 0

    # E5
    e5 = {"copia_ciega_fin": [x["vista_fin"] for x in limp + limp2],
          "sha_W_sin_cambio": all(x["sha_antes"] == x["sha_despues"] == rep_W["sha_base"] for x in limp + limp2),
          "sha_W_final": P.sha(ruta) == rep_W["sha_base"],
          "repaso2_iguales": "%d/%d" % (repro_iguales, len(regs2))}
    e5["cumple"] = all(v == 0 for x in e5["copia_ciega_fin"] for v in x.values()) and e5["sha_W_sin_cambio"] \
        and e5["sha_W_final"] and repro_iguales == len(regs2)

    # diagnósticos (sin puerta): ancla frente al piso por categoría (J1 con máscara), máscara sí/no en Estudio
    def resumen(fs, clave):
        n = len(fs)
        if not n:
            return {"preguntas": 0}
        ms = [metr(f[clave]) for f in fs]
        return {"preguntas": n, "R@1": round(sum(m[0] for m in ms) / n, 4), "MRR@5": round(sum(m[1] for m in ms) / n, 4),
                "R@5": round(sum(m[2] for m in ms) / n, 4),
                "sumas_R1_RR5_R5": [round(sum(m[i] for m in ms), 4) for i in range(3)]}
    cats = sorted({f["q"]["categoria"] for f in filas})
    diag = {"estudio_y_validacion": {
        "total": {"piso": resumen(filas, "piso"), "ancla_con_mascara": resumen(filas, "ancla_m"),
                  "ancla_sin_mascara": resumen(filas, "ancla_s")},
        "por_categoria": {c: {"piso": resumen([f for f in filas if f["q"]["categoria"] == c], "piso"),
                              "ancla": resumen([f for f in filas if f["q"]["categoria"] == c], "ancla_m")}
                          for c in cats}}}
    for c, r in diag["estudio_y_validacion"]["por_categoria"].items():
        r["ancla_bajo_el_piso_en"] = [k for k, nm in enumerate(("R@1", "MRR@5", "R@5"))
                                      if r["ancla"]["sumas_R1_RR5_R5"][k] < r["piso"]["sumas_R1_RR5_R5"][k]]
        r["ancla_bajo_el_piso_en"] = [("R@1", "MRR@5", "R@5")[k] for k in r["ancla_bajo_el_piso_en"]]
    diag["estudio"] = {"ancla_con_mascara": resumen(fe, "ancla_m"), "ancla_sin_mascara": resumen(fe, "ancla_s"),
                       "piso": resumen(fe, "piso")}
    diag["validacion"] = {k: resumen([f for f in filas if f["q"]["parte"] == "validacion"], c)
                          for k, c in (("piso", "piso"), ("ancla_con_mascara", "ancla_m"))}
    diag["mascara_columnas_cambiadas_media"] = round(sum(f["masc_cambia_columnas"] for f in filas) / len(filas), 3)
    diag["indicadores"] = {
        "A_sin_[dims,sk,bridges,syn]": [round(sum(f["indicadores_A"][i] for f in filas) / len(filas), 4)
                                        for i in range(4)],
        "v_sin_[dims,sk,bridges,syn]": [round(sum(f["indicadores_v_media"][i] for f in filas) / len(filas), 4)
                                        for i in range(4)]}
    motor = Counter("guardia" if int(hashlib.sha256(q["B"].encode()).hexdigest()[:8], 16) % 5 == 0 else "resto"
                    for q in Qs)
    diag["sensibilidad_regla_motor_preguntas"] = dict(motor)

    # examen congelado (sin verdad)
    os.makedirs(EXAMEN, exist_ok=True)
    ex = {"idioma": idioma, "protocolo": "PROTOCOLO_PASO4.md " + VERSION, "sha_base_W": rep_W["sha_base"],
          "constantes": {"DF_MAX": DF_MAX, "SUENOS": SUENOS, "NIVELES": NIVELES, "TOP_CIEGO": TOP_CIEGO, "K_C": K_C,
                         "filtro_df": "antes de muestrear", "B": "solo activos",
                         "particion": "sha256('p4|idioma|doc(B)') % 5: 0 guardia, 1 validacion, 2-4 estudio"},
          "pistas": [{k: g[k] for k in ("x", "s", "nivel", "pista", "unidades", "top")} for g in regs],
          "preguntas": [{k: q[k] for k in ("A", "B", "parte", "pistas", "d", "rescate", "tipo_AB", "categoria",
                                          "A_otra_particion", "cand")} for q in Qs]}
    ruta_ex = os.path.join(EXAMEN, "examen_j1_%s.json.gz" % idioma)
    with gzip.GzipFile(ruta_ex, "wb", mtime=0) as fz:
        fz.write(json.dumps(ex, ensure_ascii=False, sort_keys=True).encode())
    out = {"idioma": idioma, "examen": os.path.relpath(ruta_ex, AQUI), "sha_examen": P.sha(ruta_ex),
           "sha_base_W": rep_W["sha_base"],
           "huellas_codigo": {"examen_j1.py": P.sha(os.path.abspath(__file__)),
                              "mundos.py": P.sha(os.path.join(AQUI, "mundos.py")),
                              "examen_rescate_pud.py": P.sha(os.path.join(P2B, "examen_rescate_pud.py")),
                              "pesos_congelados_ciclo3.json": P.sha(P.PESOS)},
          "protocolo": VERSION, "recuerdos_W": len(rec), "B_activos": len(activos), "pistas": len(todas),
          "pistas_por_nivel": dict(sorted(Counter(p["nivel"] for p in todas).items())),
          "unidades_especificas_por_B": {"media": round(sum(n_esp) / len(n_esp), 2), "cero": n_esp.count(0),
                                         "menos_de_3": sum(n < 3 for n in n_esp)},
          "B_con_pistas": len({p["x"] for p in todas}), "repaso2_B": len(primeros), "conteos_preguntas": cuenta,
          "E1": e1, "E2": e2, "E3": e3, "E4": e4, "E5": e5, "E6": e6,
          "puertas_cumplen": {k: v["cumple"] for k, v in (("E1", e1), ("E2", e2), ("E3", e3), ("E4", e4), ("E5", e5),
                                                           ("E6", e6))},
          "diagnosticos": diag,
          "tiempos_s": {"pistas": round(t_p - t0, 1), "busqueda": round(t_b - t_p, 1),
                        "preguntas": round(t_q - t_b, 1), "rasgos": round(t_r - t_q, 1),
                        "total": round(time.time() - t0, 1)}}
    out["todas_las_puertas"] = all(out["puertas_cumplen"].values())
    json.dump(out, open(os.path.join(RES, "puertas_%s.json" % idioma), "w"), ensure_ascii=False, indent=1)
    print(idioma, "PUERTAS", json.dumps(out["puertas_cumplen"]), "volumen",
          json.dumps({k: v["preguntas"] for k, v in vol.items()}), flush=True)


if __name__ == "__main__":
    {"examen": cmd_examen}[sys.argv[1]](sys.argv[2])
