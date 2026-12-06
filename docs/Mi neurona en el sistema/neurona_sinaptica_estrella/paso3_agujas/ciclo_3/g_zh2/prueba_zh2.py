"""Ciclo 3b (PROTOCOLO_CICLO_3.md §13): suplemento de potencia G_zh2, solo zh. Un único intento.

Mismos pesos congelados (`pesos_congelados_ciclo3.json`, commit 0356cb4), misma `rareza_EV.json`, mismo criterio
(§10.2: Δ MRR@5 modelo − piso con IC95 inferior > 0, ≥ 30 nodos y ≥ 10 documentos), en una base E ∪ V ∪ G_zh2.
G_nueva está gastada y NO entra en la base. No modifica `prueba_final.py` ni `ciclo3.py`: los importa y reutiliza sus
funciones (listas, rasgos, evaluación, criterio).

Comandos:
  validar_gn_zh2   valida `declaraciones_ciegas/ciego_gn_zh2.jsonl`: el `validar` de siempre (sobre un corpus armado
                   desde el paquete ciego: id + contenido) + tres candados de `syn` (a) ≥ 50 % de términos de 2–3
                   caracteres, (b) ≥ 250 pares de `syn` compartidos ∑ c·(c−1)/2, (c) ningún término en > 8 % de los
                   recuerdos. Normalización y separación idénticas al motor (`core.sinapsis._norma_sinonimo`, ",").
                   Código 1 si algo falla.
  final_zh2        el intento único:
                   1. candados: resultado inexistente (ni en disco ni en la historia de git), pesos / manifiesto /
                      declaraciones / este script subidos, huellas SHA-256 de archivo de todo lo sellado (SELLADOS,
                      sin abrir los pesos), corpus y paquete = manifiesto, `validar_gn_zh2`, y huellas de corpus,
                      ciego y configuración del Paso 3 = las de las bases congeladas (BASES_CONTROL_ZH);
                   2. base E ∪ V ∪ G_zh2 con el motor real; los recuerdos de G_zh2 salen del PAQUETE (id + contenido):
                      la construcción no recibe el documento de origen;
                   3. control estructural ciego sobre SQLite (sin rid → doc, sin pesos): en la lista primaria
                      G_zh2 → G_zh2, ≥ 100 candidatos `sinonimo_explicito` y ≥ 250 candidatos en total. Si no se
                      cumple: aborta (código 2), sin leer la verdad ni los pesos y sin escribir resultado;
                   4. solo entonces carga los pesos (y comprueba que sus huellas internas = SELLADOS) y la verdad,
                      y mide UNA vez (lista primaria {S}/{S} y ampliada
                      {S}/{S, E∪V}) y escribe `resultados/final_g_zh2_zh.json`. Un segundo intento se rechaza.
  hijo RUTA SALIDA (interno) construye la base.
  preparar_seco    (solo con CICLO3_SECO=1) arma una «G_zh2 de mentira» con los recuerdos de V zh (ids nuevos, sus
                   mismas declaraciones ciegas) para probar todo el camino; todo va a /tmp/capa_V/final_zh2_seco.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
CICLO3 = os.path.abspath(os.path.join(AQUI, ".."))
sys.path.insert(0, CICLO3)
import prueba_final as P  # noqa: E402

C, V, L = P.C, P.V, P.L
IDIOMA = "zh"
# --- candados (fijados en §13 antes de ver ninguna declaración de G_zh2)
SYN_PCT_2_3_MIN = 50.0     # (a) % de términos syn de 2 o 3 caracteres
SYN_PARES_MIN = 250        # (b) ∑ c·(c−1)/2 sobre términos syn
SYN_MAX_PCT = 8.0          # (c) % máximo de recuerdos con un mismo término syn
EST_SYN_MIN = 100          # control estructural: candidatos sinonimo_explicito en la lista primaria
EST_TOTAL_MIN = 250        # control estructural: candidatos totales en la lista primaria
# Huellas SHA-256 de los archivos sellados, escritas aquí para poder comprobarlas ANTES del control estructural sin
# abrir el contenido de los pesos (se comprueba el archivo entero, no se lee). `pesos_congelados_ciclo3.json` fija a su
# vez las demás; tras el control estructural se cargan y se exige que coincidan con estas.
SELLADOS = {
    "pesos_congelados_ciclo3.json": "92a5caf9b4f35bd27dfa888f04c9661f7a743533d827176f6ee5a12a61dcaf3a",   # 0356cb4
    "rareza_EV.json": "d903258848822eb195374b8c111850ce0a3a803c6470cc9adc4a6bd67ca5de0c",
    "prueba_final.py": "20250011cbd83be92ba9d4f0a2a547cc29977e4aeae35a93788faec85ea6cc56",
    "ciclo3.py": "c8346fd20bf5305ead59899208938752f27c48b7b60a7e71b053f2639c534a82",
    "unidades3.py": "a448dc98dbffe855814e5b21ee361ab50066dea4f8ddae48908d244406da63e4",
    "resultados/control_seco_ciclo3.json": "f0b481da70673420298f88cd6f929dafb224b6cc01f6523983cff0d49e27ac1c",
}
BASES_CONTROL_ZH = {   # = pesos_congelados_ciclo3.json["huellas_bases_control"]["zh"] (corpus, ciego y motor del Paso 3)
    "sha_corpus": "2170aabaabdc42d549c91be5590e59a037f1d0261b269888d7fd9d74490d6e57",
    "sha_ciego": "93d885d940d1413c2f48b16678902417b0479241f1f05cf4f013b17352020d4f",
    "sha_config": "3ec14158f360f2c52fc81ff1f71aa73964c6e901721fadc8ed1ed553304bcdd7",
}

SECO = bool(os.environ.get("CICLO3_SECO"))
if not SECO:
    ZH2_TMP = os.path.join(V.TMP, "g_zh2")                                   # corpus con la verdad (no se sube)
    MANIFIESTO = os.path.join(AQUI, "manifiesto_g_zh2.json")
    PAQUETE = os.path.join(AQUI, "paquete_ciego", "recuerdos_gn_zh2.jsonl")
    CIEGO = os.path.join(AQUI, "declaraciones_ciegas", "ciego_gn_zh2.jsonl")
    TMP_FINAL = os.path.join(V.TMP, "final_zh2")
    DEST = os.path.join(P.RES, "final_g_zh2_zh.json")
else:
    _S = os.path.join(V.TMP, "final_zh2_seco")
    ZH2_TMP = os.path.join(_S, "gzh2")
    MANIFIESTO = os.path.join(_S, "manifiesto.json")
    PAQUETE = os.path.join(_S, "recuerdos_gn_zh2.jsonl")
    CIEGO = os.path.join(_S, "ciego_gn_zh2.jsonl")
    TMP_FINAL = os.path.join(_S, "bases")
    DEST = os.path.join(_S, "resultados", "final_g_zh2_zh.json")
CORPUS_ZH2 = os.path.join(ZH2_TMP, "corpus_zh.json")
CIEGO_TMP = os.path.join(V.TMP, "g_zh2_ciego_seco" if SECO else "g_zh2_ciego")   # corpus id+contenido del paquete
PAQUETE_GN = os.path.join(CICLO3, "g_nueva", "paquete_ciego", "recuerdos_gn_zh.jsonl")   # solo para excluirla
EXCLUIR_SECO = os.path.join(V.TMP, "final_zh2_seco", "rids_V_como_S.json")
sha = P.sha


# ================================================================== paquete (id + contenido): lo único ciego
def paquete():
    return [json.loads(x) for x in open(PAQUETE, encoding="utf-8") if x.strip()]


def corpus_ciego_tmp():
    """Corpus id + contenido (sin documento) que lee `validar` y la construcción."""
    os.makedirs(CIEGO_TMP, exist_ok=True)
    c = [{"rid": p["id"], "contenido": p["contenido"], "part": "S"} for p in paquete()]
    json.dump(c, open(os.path.join(CIEGO_TMP, "corpus_%s.json" % IDIOMA), "w"), ensure_ascii=False)
    return c


def paquete_verificado():
    """Huellas del corpus (sin abrirlo) y del paquete iguales al manifiesto."""
    m = json.load(open(MANIFIESTO))
    assert sha(CORPUS_ZH2) == m["sha_archivo_corpus"], "corpus G_zh2 ≠ manifiesto (regenerar con corpus_g_zh2.py)"
    assert sha(PAQUETE) == m["sha_paquete"], "paquete ciego ≠ manifiesto"
    return m


# ================================================================== validar_gn_zh2
def metricas_syn(ruta):
    """Mismo corte y normalización que `core.sinapsis.vincular_por_sinonimos`: split(","), `_norma_sinonimo`,
    sin vacíos y sin repetidos dentro del recuerdo."""
    sys.path.insert(0, L.RAIZ)
    from core.sinapsis import _norma_sinonimo
    recs = [json.loads(x) for x in open(ruta, encoding="utf-8") if x.strip()]
    ocurr, df = [], Counter()
    for r in recs:
        s = r.get("syn") or ""
        if isinstance(s, list):
            s = ",".join(str(v) for v in s)
        t = list(dict.fromkeys(n for n in (_norma_sinonimo(x) for x in str(s).split(",")) if n))
        ocurr += t
        df.update(t)
    lar = Counter(len(t) for t in ocurr)
    n_rec = len(recs) or 1
    top = df.most_common(5)
    m = {"recuerdos": len(recs), "terminos": len(ocurr),
         "pct_2_3": round(100.0 * (lar[2] + lar[3]) / len(ocurr), 2) if ocurr else 0.0,
         "por_largo": {str(k): v for k, v in sorted(lar.items())},
         "terminos_compartidos": sum(1 for c in df.values() if c >= 2),
         "pares_compartidos": sum(c * (c - 1) // 2 for c in df.values()),
         "max_pct_recuerdos": round(100.0 * top[0][1] / n_rec, 2) if top else 0.0,
         "mas_frecuentes": [[t, c] for t, c in top]}
    m["candados"] = {"a_pct_2_3": m["pct_2_3"] >= SYN_PCT_2_3_MIN,
                     "b_pares": m["pares_compartidos"] >= SYN_PARES_MIN,
                     "c_anti_comodin": m["max_pct_recuerdos"] <= SYN_MAX_PCT}
    m["ok"] = all(m["candados"].values())
    return m


def validar_gn_zh2():
    paquete_verificado()
    corpus_ciego_tmp()
    tmp, rc = V.TMP, V.ruta_ciego
    V.TMP, V.ruta_ciego = CIEGO_TMP, (lambda l: CIEGO)
    try:
        ok, inf = V.validar(IDIOMA)
    finally:
        V.TMP, V.ruta_ciego = tmp, rc
    ms = metricas_syn(CIEGO) if os.path.exists(CIEGO) else {"ok": False, "error": "falta %s" % CIEGO}
    print("zh2 SYN", "OK" if ms["ok"] else "FALLA", json.dumps(ms, ensure_ascii=False), flush=True)
    return bool(ok and ms["ok"]), {"validar": inf, "syn": ms}


# ================================================================== construcción (hijo con el motor real)
def corpus_construccion():
    """E ∪ V del Paso 3 (sin la Guardia vieja) + G_zh2 desde el paquete (sin documento) como «S».
    G_nueva no entra. En seco, los recuerdos de V que hacen de G_zh2 salen de E ∪ V."""
    ev = [r for r in P.CORPUS_ORIGINAL(IDIOMA) if r["part"] != "G"]
    if SECO:
        fuera = set(json.load(open(EXCLUIR_SECO)))
        ev = [r for r in ev if r["rid"] not in fuera]
    s = [{"rid": p["id"], "contenido": p["contenido"], "part": "S"} for p in paquete()]
    assert not {r["rid"] for r in ev} & {r["rid"] for r in s}, "ids de G_zh2 repetidos con E ∪ V"
    return ev + s


def leer_ciego_construccion():
    viejo = P.LEER_CIEGO_ORIGINAL(IDIOMA)          # declaraciones del Paso 3 (E ∪ V ∪ G vieja)
    corpus_ciego_tmp()
    tmp, rc = V.TMP, V.ruta_ciego
    V.TMP, V.ruta_ciego = CIEGO_TMP, (lambda l: CIEGO)
    try:
        nuevo = P.LEER_CIEGO_ORIGINAL(IDIOMA)
    finally:
        V.TMP, V.ruta_ciego = tmp, rc
    assert not set(viejo) & set(nuevo), "ids de G_zh2 repetidos con el Paso 3"
    return {**viejo, **nuevo}


def verificar_zh2(ruta, idioma, escritor, claves=None):
    c = corpus_construccion()
    dec = leer_ciego_construccion()
    nombre = lambda rid: dec[rid]["concepto"].lower().replace(" ", "_")
    esperados = {nombre(r["rid"]) for r in c}
    crudo = json.load(open(os.path.join(V.TMP, "corpus_%s.json" % idioma)))
    rids_G = {r["rid"] for r in crudo if r["part"] == "G"}
    rids_GN = {json.loads(x)["id"] for x in open(PAQUETE_GN, encoding="utf-8") if x.strip()}
    con = sqlite3.connect("file:%s?mode=ro" % ruta, uri=True)
    lp = [x[0] for x in con.execute("SELECT concepto FROM largo_plazo")]
    cp = [x[0] for x in con.execute("SELECT concepto FROM corto_plazo")]
    con.close()
    lps = set(lp)
    v = {"esperados": len(esperados), "largo_plazo": len(lp), "distintas": len(lps),
         "conjunto_exacto": lps == esperados and len(lp) == len(esperados),
         "corto_plazo_ajenas": sum(1 for x in set(cp) if x not in esperados),
         "guardia_vieja_en_base": sum(1 for x in lp if x.rsplit("_", 1)[-1] in rids_G),
         "g_nueva_en_base": sum(1 for x in lp if x.rsplit("_", 1)[-1] in rids_GN),
         "g_zh2_en_base": sum(1 for r in c if r["part"] == "S" and nombre(r["rid"]) in lps)}
    v["claves_info_coinciden"] = None if claves is None else (
        {claves.get(r["rid"]) for r in c} == esperados and set(claves) == {r["rid"] for r in c})
    v["ok"] = bool(v["conjunto_exacto"] and v["corto_plazo_ajenas"] == 0 and v["guardia_vieja_en_base"] == 0
                   and v["g_nueva_en_base"] == 0 and v["g_zh2_en_base"] == sum(1 for r in c if r["part"] == "S")
                   and v["claves_info_coinciden"] is not False)
    return v


def hijo(ruta, salida):
    V.corpus = lambda l: corpus_construccion()
    V.leer_ciego = lambda l, c=None: leer_ciego_construccion()
    V.verificar_base = verificar_zh2
    V.hijo_construir(IDIOMA, "ciego", ruta, salida)


def _run(args, extra=None):
    e = dict(os.environ)
    e["HOME"] = os.path.join(V.TMP, "home", hashlib.sha256(repr(["zh2"] + args).encode()).hexdigest()[:16])
    e.update(L.BASE_ENV)
    e.update(extra or {})
    shutil.rmtree(e["HOME"], ignore_errors=True)
    os.makedirs(e["HOME"])
    p = subprocess.run([V.PY, os.path.abspath(__file__)] + [str(a) for a in args], env=e, cwd=C.CAPA_V,
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("falló %s (código %s):\n%s" % (args, p.returncode, p.stderr[-4000:]))


# ================================================================== control estructural ciego
def control_estructural(ruta, ids_S, claves):
    """Lista primaria G_zh2 → G_zh2 sin etiquetas: mismo canal 2 (`ciclo3.candidatos_sql`), mismo filtro de
    partición y mismo corte K_C que `prueba_final.nodos_lista`, pero sin documento ni pesos."""
    S = {claves[rid] for rid in ids_S}
    li = C.candidatos_sql(ruta, S)
    por_tipo, listas, truncadas = Counter(), 0, 0
    for raiz in sorted(li):
        cand = [x for x in li[raiz] if x[0] in S]
        listas += 1
        truncadas += len(cand) > C.K_C
        por_tipo.update(t for _v, t, _p in cand[:C.K_C])
    out = {"raices": len(S), "listas": listas, "truncadas_K_C": truncadas, "candidatos": sum(por_tipo.values()),
           "por_tipo": dict(sorted(por_tipo.items())), "sinonimo_explicito": por_tipo["sinonimo_explicito"],
           "umbrales": {"sinonimo_explicito": EST_SYN_MIN, "total": EST_TOTAL_MIN}}
    out["ok"] = bool(out["sinonimo_explicito"] >= EST_SYN_MIN and out["candidatos"] >= EST_TOTAL_MIN)
    return out


# ================================================================== final_zh2 (intento único)
def _en_historia(ruta):
    r = P._git("log", "--all", "--format=%H", "--", ruta)
    return bool(r.stdout.strip())


def cmd_final_zh2():
    if os.path.exists(DEST) or (not SECO and _en_historia(DEST)):
        raise SystemExit("ya existe %s (en disco o en git): un solo intento" % DEST)
    if SECO:
        com = {"pesos": "seco", "manifiesto": "seco", "ciego": "seco", "script": "seco"}
    else:
        com = {"pesos": P._subido(P.PESOS), "manifiesto": P._subido(MANIFIESTO), "ciego": P._subido(CIEGO),
               "script": P._subido(os.path.abspath(__file__))}
    # huellas de archivo (sin abrir los pesos): todo lo sellado sigue igual
    for k, v in SELLADOS.items():
        assert sha(os.path.join(CICLO3, k)) == v, "%s cambió (sellado)" % k
    paquete_verificado()
    ok, inf = validar_gn_zh2()
    if not ok:
        raise SystemExit("ciego_gn_zh2 no pasa validar_gn_zh2: %s" % json.dumps(inf, ensure_ascii=False)[:800])
    t0 = time.time()
    h = V.huellas_actuales(IDIOMA, "ciego")
    for k, v in BASES_CONTROL_ZH.items():
        assert h[k] == v, "%s ≠ el de las bases de control congeladas" % k
    h.update({"sha_paquete_zh2": sha(PAQUETE), "sha_ciego_zh2": sha(CIEGO),
              "sha_prueba_zh2": sha(os.path.abspath(__file__)), "modo": "final_zh2", "seco": SECO})
    d = os.path.join(TMP_FINAL, IDIOMA)
    ruta = os.path.join(d, "V.db")
    if os.path.exists(ruta + ".info.json") and \
            any(json.load(open(ruta + ".info.json")).get(k) != v for k, v in h.items()):
        shutil.rmtree(d)
    if not os.path.exists(ruta + ".info.json"):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        _run(["hijo", ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(h)})
    info = json.load(open(ruta + ".info.json"))
    assert all(info.get(k) == v for k, v in h.items()), "huellas de la base ≠ actuales"
    vb = verificar_zh2(ruta, IDIOMA, "ciego", info["claves"])
    assert vb["ok"], "verificación de la base falló: %s" % json.dumps(vb)

    # --- control estructural ciego: solo ids del paquete, claves y SQLite (sin rid → doc, sin pesos)
    est = control_estructural(ruta, [p["id"] for p in paquete()], info["claves"])
    print("zh2 ESTRUCTURAL", json.dumps(est, ensure_ascii=False), flush=True)
    if not est["ok"]:
        print("zh2 ABORTA: control estructural no cumplido; no se leyó la verdad ni los pesos; sin resultado", flush=True)
        sys.exit(2)

    # --- a partir de aquí: pesos congelados y verdad (rid → doc). Una sola medición.
    todo = json.load(open(P.PESOS))
    assert json.load(open(P.CONTROL))["ok"] and todo["sha_control_seco"] == SELLADOS["resultados/control_seco_ciclo3.json"]
    for k in ("prueba_final.py", "ciclo3.py", "unidades3.py", "rareza_EV.json"):
        assert todo["huellas"][k] == SELLADOS[k], "huella interna de %s ≠ sellada" % k
    assert {k: todo["huellas_bases_control"][IDIOMA][k] for k in BASES_CONTROL_ZH} == BASES_CONTROL_ZH
    gz = json.load(open(CORPUS_ZH2))
    assert sorted((r["rid"], r["contenido"]) for r in gz) == sorted((p["id"], p["contenido"]) for p in paquete())
    doc_S = {r["rid"]: r["doc"] for r in gz}
    doc_EV = {r["rid"]: r["doc"] for r in P.CORPUS_ORIGINAL(IDIOMA)}
    parte = {cl: ({"part": "S", "doc": doc_S[rid]} if rid in doc_S else {"part": "EV", "doc": doc_EV[rid]})
             for rid, cl in info["claves"].items()}
    for p in parte.values():
        p["idioma"] = IDIOMA
    rec, _ar = C.leer3(ruta)
    assert set(parte) == set(rec)
    pz = todo["modelo"]
    assert pz["columnas"][-len(P.COLS):] == list(P.COLS) and pz["tipo"] == P.MODELO
    base = {IDIOMA: (ruta, rec, parte)}
    tab = C._tabla("EV")
    Dp, trp = P.datos(base, tab, {"S"}, {"S"})
    Da, tra = P.datos(base, tab, {"S"}, {"S", "EV"})
    fp, fa = P.evaluar_listas(Dp, pz), P.evaluar_listas(Da, pz)
    por_tipo = lambda fs: {t: {"nodos": len(v), "dif": round(sum(v) / len(v), 6)} for t, v in sorted(
        {t: [f["modelo"][0] - f["piso"][0] for f in fs if f["tipo_verdadero"] == t]
         for t in {f["tipo_verdadero"] for f in fs}}.items())}
    out = {"ciclo": "3b", "idioma": IDIOMA, "commits": com, "pesos_sha256": sha(P.PESOS), "huellas": h,
           "verificacion_base": vb, "validar_gn_zh2": inf, "control_estructural": est,
           "recuerdos_g_zh2": len(gz), "documentos_g_zh2": len(set(doc_S.values())),
           "primaria_G_zh2": {"truncadas_K_C": trp, **P.criterio(fp)},
           "ampliada_E_V_G_zh2": {"truncadas_K_C": tra, **P.criterio(fa)},
           "por_tipo_del_verdadero_primaria": por_tipo(fp), "por_tipo_del_verdadero_ampliada": por_tipo(fa),
           "nodos_primaria": fp, "nodos_ampliada": fa,
           "info_construccion": {k: v for k, v in info.items() if k != "claves"},
           "t_total_s": round(time.time() - t0, 1), "seco": SECO}
    r = out["primaria_G_zh2"]["dif_MRR5"][IDIOMA]
    out["pasa"] = bool(r.get("medible") and r.get("cumple"))
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    json.dump(out, open(DEST, "w"), ensure_ascii=False, indent=1)
    print("zh2 FINAL", json.dumps({"pasa": out["pasa"], **r}, ensure_ascii=False), flush=True)


# ================================================================== prueba en seco
def cmd_preparar_seco():
    assert SECO, "solo con CICLO3_SECO=1"
    vs = [r for r in P.CORPUS_ORIGINAL(IDIOMA) if r["part"] == "V"]
    gz = [{"doc": "seco/" + r["doc"], "k": r["k"], "part": "GZH2", "contenido": r["contenido"],
           "rid": IDIOMA + hashlib.sha256(("seco_zh2|" + r["rid"]).encode()).hexdigest()[:8]} for r in vs]
    nuevo = {r["rid"]: g["rid"] for r, g in zip(vs, gz)}
    for x in (ZH2_TMP, os.path.dirname(PAQUETE), os.path.dirname(CIEGO)):
        os.makedirs(x, exist_ok=True)
    json.dump(gz, open(CORPUS_ZH2, "w"), ensure_ascii=False)
    json.dump(sorted(nuevo), open(EXCLUIR_SECO, "w"))
    with open(PAQUETE, "w", encoding="utf-8") as f:
        for g in gz:
            f.write(json.dumps({"id": g["rid"], "contenido": g["contenido"]}, ensure_ascii=False) + "\n")
    with open(CIEGO, "w", encoding="utf-8") as f:
        for linea in open(P.RUTA_CIEGO_ORIGINAL(IDIOMA), encoding="utf-8"):
            if linea.strip():
                x = json.loads(linea)
                if x["id"] in nuevo:
                    f.write(json.dumps(dict(x, id=nuevo[x["id"]]), ensure_ascii=False) + "\n")
    json.dump({"sha_archivo_corpus": sha(CORPUS_ZH2), "sha_paquete": sha(PAQUETE), "recuerdos": len(gz)},
              open(MANIFIESTO, "w"), indent=1)
    print("seco preparado:", len(gz), "recuerdos de V zh como G_zh2", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "validar_gn_zh2":
        sys.exit(0 if validar_gn_zh2()[0] else 1)
    elif cmd == "final_zh2":
        cmd_final_zh2()
    elif cmd == "hijo":
        hijo(*sys.argv[2:])
    elif cmd == "preparar_seco":
        cmd_preparar_seco()
    else:
        raise SystemExit(__doc__)
