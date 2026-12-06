"""Ciclo 3, paso 6: congelado del modelo final y prueba única sobre G_nueva (PROTOCOLO_CICLO_3.md §10).

Decisiones de Dennys del 1-12 (tras auditar `2e050de`…`f817c20`):
  - C3.4: vale la lectura «en frío». Entran las 7 agujas que pasaron todas las puertas: C_tfidf, R_max, R_pistas,
    X_r0_max, X_r0_min, S_tem_idf, B_r0 (Syn_cruzado fuera por C3.7). Sin podar nada por la ablación.
  - Modelo: lineal (el MLP no superó al lineal).
  - Rareza para G_nueva: `rareza_EV.json` (congelada en `21388ec`).
  - Ajuste final: E ∪ V tratado como UNA sola partición de entrenamiento (listas de raíces de E ∪ V con vecinos de
    E ∪ V), con la misma validación cruzada interna de 5 pliegues por `idioma|doc` para fijar ε.

No toca `core/`, `tests/` ni la DB viva. La Guardia vieja no se lee ni se ingiere en ningún modo.

Comandos (en este orden; cada uno exige lo anterior):
  congelar          1) control en seco sobre las bases de control E ∪ V (`prueba_sellada.base(l, 'control')`): el
                       camino sellado de este archivo (modelo ajustado con E y `rareza_E.json`, ida y vuelta por JSON,
                       evaluación con V haciendo de G_nueva) debe reproducir EXACTAMENTE la dirección E → V publicada
                       en `resultados/e_v.json` (pesos, σ, ε, y nodo por nodo el piso y el modelo);
                    2) equivalencia de entradas de construcción: el corpus y las declaraciones que usaría la base
                       final en modo control son idénticos a los de `prueba_sellada` (mismo conjunto → misma base);
                    3) si todo está en verde: modelo lineal final con E ∪ V y `rareza_EV.json` →
                       `pesos_congelados_ciclo3.json` + `resultados/control_seco_ciclo3.json`.
                    Se sube en un commit ANTERIOR a construir cualquier base con G_nueva.
  validar_gn L…     `validar` y control de plantillas del laboratorio sobre las declaraciones ciegas de G_nueva
                    (`g_nueva/declaraciones_ciegas/ciego_gn_<l>.jsonl`), igual que antes. Código 1 si falla.
  final L           UN SOLO INTENTO por idioma. Exige: pesos congelados en git, sin cambios y subidos; control en
                    seco en verde con este mismo archivo (sha); corpus de G_nueva = manifiesto subido; paquete
                    ciego = corpus; `validar_gn` en verde; que no exista ya el resultado. Construye la base
                    E ∪ V ∪ G_nueva con el motor real (mismo reloj, sueños, orden barajado y escritor ciego), mide con
                    el modelo congelado y escribe `resultados/final_g_nueva_<l>.json`.
  resumen           criterio §10.2 en los 4 idiomas → `resultados/final_g_nueva_resumen.json`.

Prueba en seco del camino `final` (sin G_nueva y sin gastar el intento): con CICLO3_SECO=1, `preparar_seco L` arma una
«G_nueva de mentira» con los documentos de V del idioma (ids nuevos, mismas declaraciones ciegas) y la base se
construye con E ∪ V_seco. Todo va a /tmp/capa_V/final_seco (nada al repositorio); no exige git para el manifiesto.

Criterio (fijado en el protocolo, un solo intento): Δ MRR@5 (modelo − piso real) con IC95 inferior > 0 en cada
idioma, con potencia (≥ 30 nodos y ≥ 10 documentos). Primario: listas G_nueva–G_nueva. Informativo: lista ampliada
(raíz en G_nueva, vecinos de E ∪ V ∪ G_nueva; los de E ∪ V son siempre negativos), Recall@5, nDCG@5, tipo de arista.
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
sys.path.insert(0, AQUI)
import ciclo3 as C  # noqa: E402

V, L, PS, np = C.V, C.L, C.PS, C.np
COLS = ("C_tfidf", "R_max", "R_pistas", "X_r0_max", "X_r0_min", "S_tem_idf", "B_r0")
MODELO = "lineal"
PESOS = os.path.join(AQUI, "pesos_congelados_ciclo3.json")
RES = C.RES
CONTROL = os.path.join(RES, "control_seco_ciclo3.json")
GN = os.path.join(AQUI, "g_nueva")
GN_TMP = os.path.join(V.TMP, "g_nueva")                       # corpus con la verdad (se regenera, no se sube)
GN_MANIFIESTO = os.path.join(GN, "manifiesto_g_nueva.json")
GN_PAQUETE = os.path.join(GN, "paquete_ciego")
GN_CIEGO = os.path.join(GN, "declaraciones_ciegas")
TMP_FINAL = os.path.join(V.TMP, "final_ciclo3")
RES_FINAL = RES
SECO = bool(os.environ.get("CICLO3_SECO"))
if SECO:
    _S0 = os.path.join(V.TMP, "final_seco")
    GN_TMP, GN_CIEGO, GN_PAQUETE = os.path.join(_S0, "gn"), os.path.join(_S0, "ciego"), os.path.join(_S0, "paquete")
    GN_MANIFIESTO, TMP_FINAL, RES_FINAL = os.path.join(_S0, "manifiesto.json"), os.path.join(_S0, "bases"), \
        os.path.join(_S0, "resultados")
CORPUS_ORIGINAL, LEER_CIEGO_ORIGINAL, RUTA_CIEGO_ORIGINAL = V.corpus, V.leer_ciego, V.ruta_ciego
assert all(c in C.AGUJAS for c in COLS) and list(COLS) == [a for a in C.AGUJAS if a in COLS]


def sha(ruta):
    return V.sha256_archivo(ruta)


# ================================================================== listas, datos y modelo (camino sellado)
def nodos_lista(ruta, parte, raiz_parts, vecino_parts):
    """Como `ciclo3.nodos_particion`, generalizado: raíces con part ∈ raiz_parts, vecinos con part ∈ vecino_parts,
    primeros K_C del orden real del canal 2; evaluable = ≥ 1 positivo (mismo documento) y ≥ 1 negativo."""
    raices = {c for c, p in parte.items() if p["part"] in raiz_parts}
    li = C.candidatos_sql(ruta, raices)
    out, truncadas, listas = [], 0, 0
    for raiz in sorted(li):
        cand = [x for x in li[raiz] if parte[x[0]]["part"] in vecino_parts]
        listas += 1
        if len(cand) > C.K_C:
            truncadas += 1
        cand = cand[:C.K_C]
        y = [int(parte[v]["doc"] == parte[raiz]["doc"]) for v, _t, _p in cand]
        if any(y) and not all(y):
            out.append({"A": raiz, "doc": parte[raiz]["doc"], "idioma": parte[raiz]["idioma"], "cand": cand, "y": y})
    return out, {"truncadas": truncadas, "listas": listas}


def datos(bases, tab, raiz_parts, vecino_parts):
    """bases: {idioma: (ruta, rec, parte)}. Las 8 agujas y luego `ciclo3._seleccion` de las 7 columnas (mismas
    operaciones que lo publicado, para que el control en seco sea exacto)."""
    nodos, X, tr = [], [], {"truncadas": 0, "listas": 0}
    for idioma, (ruta, rec, parte) in bases.items():
        ras = C.Rasgos(rec, tab)
        ns, t = nodos_lista(ruta, parte, raiz_parts, vecino_parts)
        tr = {k: tr[k] + t[k] for k in tr}
        for n in ns:
            nodos.append(n)
            X.append(C.phi(n, ras, list(C.AGUJAS)))
    if not nodos:
        return None, tr
    return C._seleccion(C.Datos(nodos, X), list(COLS)), tr


def congelar_modelo(D):
    mod, sem, eps, rej = C.ajustar(MODELO, D)
    return {"columnas": ["onehot:" + t for t in C.TIPOS_AUTO] + ["peso"] + list(COLS), "tipo": MODELO,
            "w": mod["p"]["w"].tolist(), "mu": mod["mu"].tolist(), "sd": mod["sd"].tolist(), "sigma": mod["sigma"],
            "eps": eps, "semilla": sem, "rejilla_cv_interna": rej, "nodos_entrenamiento": len(D.nodos),
            "nodos_por_idioma": dict(Counter(n["idioma"] for n in D.nodos))}


def modelo_de(pz):
    return {"p": {"w": np.array(pz["w"], float)}, "mu": np.array(pz["mu"], float), "sd": np.array(pz["sd"], float),
            "sigma": float(pz["sigma"])}


def evaluar_listas(D, pz):
    """Piso real y modelo congelado, nodo por nodo: (A, idioma, doc, piso (rr, R@5, nDCG@5), modelo (…))."""
    if D is None:
        return []
    piso = C.evaluar(None, D, 0.0)
    mod = C.evaluar(modelo_de(pz), D, pz["eps"])
    return [{"A": n["A"], "idioma": n["idioma"], "doc": n["doc"], "piso": list(p), "modelo": list(m),
             "tipo_verdadero": next(t for (v, t, _p), y in zip(n["cand"], n["y"]) if y), "k": len(n["y"])}
            for n, p, m in zip(D.nodos, piso, mod)]


def criterio(filas):
    """Δ MRR@5 (modelo − piso) por idioma, IC95 bootstrap por documento (2000, semilla 2711), potencia."""
    nodos = [{"idioma": f["idioma"], "doc": f["doc"]} for f in filas]
    dif = [f["modelo"][0] - f["piso"][0] for f in filas]
    out = {"dif_MRR5": C.ic_por_idioma(dif, nodos), "MRR5": {}, "Recall5": {}, "nDCG5": {}}
    for idioma in V.IDIOMAS:
        sel = [f for f in filas if f["idioma"] == idioma]
        for k, nm in ((0, "MRR5"), (1, "Recall5"), (2, "nDCG5")):
            out[nm][idioma] = None if not sel else {
                "piso": round(sum(f["piso"][k] for f in sel) / len(sel), 6),
                "modelo": round(sum(f["modelo"][k] for f in sel) / len(sel), 6)}
    return out


# ================================================================== congelar (control en seco + modelo final)
def bases_control():
    out = {}
    for idioma in V.IDIOMAS:
        rec, _ar, parte, h = C.cargar(idioma)
        out[idioma] = (C.ruta_base(idioma), rec, parte, h)
    return out


def corpus_final(idioma, modo):
    """E ∪ V del corpus del Paso 3 (la Guardia vieja nunca) + la partición evaluada etiquetada «S».
    modo control: V hace de «S» (sin G_nueva). modo final: G_nueva es «S»."""
    c = [r for r in CORPUS_ORIGINAL(idioma) if r["part"] != "G"]
    if modo == "control":
        return [dict(r, part="S") if r["part"] == "V" else r for r in c]
    gn = json.load(open(os.path.join(GN_TMP, "corpus_%s.json" % idioma)))
    assert all(r["part"] == "GN" for r in gn)
    if SECO:   # los recuerdos de V que hacen de G_nueva salen de E ∪ V
        origen = {r["rid_origen"] for r in gn}
        c = [r for r in c if r["rid"] not in origen]
    else:
        assert not any("rid_origen" in r for r in gn)
    return c + [dict(r, part="S") for r in gn]


def leer_ciego_gn(idioma):
    """`leer_ciego` del laboratorio, tal cual, apuntado al corpus y a las declaraciones de G_nueva."""
    tmp, rc = V.TMP, V.ruta_ciego
    V.TMP, V.ruta_ciego = GN_TMP, (lambda l: os.path.join(GN_CIEGO, "ciego_gn_%s.jsonl" % l))
    try:
        return LEER_CIEGO_ORIGINAL(idioma)
    finally:
        V.TMP, V.ruta_ciego = tmp, rc


def leer_ciego_final(idioma, modo):
    viejo = LEER_CIEGO_ORIGINAL(idioma)
    if modo == "control":
        return viejo
    nuevo = leer_ciego_gn(idioma)
    assert not set(viejo) & set(nuevo), "ids de G_nueva repetidos con el corpus del Paso 3"
    return {**viejo, **nuevo}


def cmd_congelar():
    t0 = time.time()
    pub = json.load(open(os.path.join(RES, "e_v.json")))
    pz_pub = pub["pesos"]["E→V"]["lineal"]
    eps_pub = pub["direcciones"]["E→V"]["elegido"]["lineal"]["eps"]
    assert pub["agujas_en_el_modelo"] == list(COLS) and pub["modelo_elegido"] == MODELO
    B = bases_control()
    tabE, tabEV = C._tabla("E"), C._tabla("EV")
    ctl = {"huellas_bases": {l: B[l][3] for l in B}, "sha": {
        "prueba_final.py": sha(os.path.abspath(__file__)), "ciclo3.py": sha(os.path.join(AQUI, "ciclo3.py")),
        "unidades3.py": sha(os.path.join(AQUI, "unidades3.py")), "rareza_E.json": sha(os.path.join(AQUI, "rareza_E.json")),
        "rareza_EV.json": sha(os.path.join(AQUI, "rareza_EV.json")), "e_v.json": sha(os.path.join(RES, "e_v.json"))}}

    # --- control 1: referencia = camino publicado (ciclo3._una_direccion E → V), que debe dar lo publicado
    bases_c3 = {l: (B[l][1], None, B[l][2]) for l in B}
    ref = C._una_direccion(bases_c3, "E", "V", tabE, list(COLS), (MODELO,))
    rm = ref["modelos"][MODELO]
    # w se compara con tolerancia: entre máquinas distintas (BLAS/CPU) el ajuste difiere en el último bit
    # (≤ 4,4e-16 el 1-12, idéntico bit a bit dentro de una misma máquina). Lo que se exige exacto es lo medido:
    # nodos, σ, ε y las métricas publicadas completas (MRR@5 del modelo y del piso y `dif_vs_piso`, E→V + V→E).
    # La prueba final no reentrena: usa los pesos congelados en JSON, así que no depende de esto.
    ve = C._una_direccion(bases_c3, "V", "E", C._tabla("V"), list(COLS), (MODELO,))
    dw = max(abs(x - y) for x, y in zip(rm["params"]["w"], pz_pub["params"]["w"]))
    dw_ve = max(abs(x - y) for x, y in zip(ve["modelos"][MODELO]["params"]["w"], pub["pesos"]["V→E"][MODELO]["params"]["w"]))
    nodos2 = ref["nodos"] + ve["nodos"]
    met2, piso2 = rm["met"] + ve["modelos"][MODELO]["met"], ref["piso"] + ve["piso"]
    mrr, mrr_piso = {}, {}
    for l in V.IDIOMAS:
        sel = [i for i, n in enumerate(nodos2) if n["idioma"] == l]
        mrr[l] = round(sum(met2[i][0] for i in sel) / len(sel), 6) if sel else None
        mrr_piso[l] = round(sum(piso2[i][0] for i in sel) / len(sel), 6) if sel else None
    dif = C.ic_por_idioma([m[0] - p[0] for m, p in zip(met2, piso2)], nodos2)
    c1 = {"max_abs_dif_w_E→V": dw, "max_abs_dif_w_V→E": dw_ve, "w_igual_bit_a_bit": rm["params"]["w"] == pz_pub["params"]["w"],
          "sigma_igual_publicado": rm["sigma"] == pz_pub["sigma"], "eps_igual_publicado": rm["eps"] == eps_pub,
          "nodos": [ref["nodos_entrenamiento"], ref["nodos_evaluacion"]],
          "nodos_publicados": [pub["direcciones"]["E→V"]["nodos_entrenamiento"],
                               pub["direcciones"]["E→V"]["nodos_evaluacion"]],
          "MRR5_igual_publicado": mrr == {l: pub["MRR5"][l][MODELO] for l in V.IDIOMAS},
          "MRR5_piso_igual_publicado": mrr_piso == pub["MRR5_piso"],
          "dif_vs_piso_igual_publicado": json.dumps(dif, sort_keys=True) == json.dumps(pub["dif_vs_piso"][MODELO], sort_keys=True)}
    c1["ok"] = bool(dw <= 1e-12 and dw_ve <= 1e-12 and c1["sigma_igual_publicado"] and c1["eps_igual_publicado"]
                    and c1["nodos"] == c1["nodos_publicados"] and c1["MRR5_igual_publicado"]
                    and c1["MRR5_piso_igual_publicado"] and c1["dif_vs_piso_igual_publicado"])
    # --- control 2: camino sellado de este archivo (ajuste con E, JSON, V como «S») = referencia, nodo por nodo
    bases_E = {l: (B[l][0], B[l][1], B[l][2]) for l in B}
    DE, _ = datos(bases_E, tabE, {"E"}, {"E"})
    pz_E = json.loads(json.dumps(congelar_modelo(DE)))
    parte_S = {l: {k: dict(p, part="S" if p["part"] == "V" else p["part"]) for k, p in B[l][2].items()} for l in B}
    DS, _ = datos({l: (B[l][0], B[l][1], parte_S[l]) for l in B}, tabE, {"S"}, {"S"})
    filas = evaluar_listas(DS, pz_E)
    ref_filas = [{"A": n["A"], "piso": list(p), "modelo": list(m)}
                 for n, p, m in zip(ref["nodos"], ref["piso"], rm["met"])]
    c2 = {"w_igual": pz_E["w"] == rm["params"]["w"], "sigma_igual": pz_E["sigma"] == rm["sigma"],
          "eps_igual": pz_E["eps"] == rm["eps"], "nodos": len(filas), "nodos_referencia": len(ref_filas),
          "nodo_a_nodo_igual": [{k: f[k] for k in ("A", "piso", "modelo")} for f in filas] == ref_filas}
    c2["criterio_V_como_S"] = criterio(filas)
    c2["ok"] = bool(c2["w_igual"] and c2["sigma_igual"] and c2["eps_igual"] and c2["nodo_a_nodo_igual"]
                    and c2["nodos"] == c2["nodos_referencia"])
    # informativo: lista ampliada con V como «S» (vecinos de E ∪ V)
    DSa, tra = datos({l: (B[l][0], B[l][1], parte_S[l]) for l in B}, tabE, {"S"}, {"S", "E"})
    c2["informativo_ampliada_V_como_S"] = {"truncadas_K_C": tra, **criterio(evaluar_listas(DSa, pz_E))}
    # --- control 3: entradas de construcción de la base final en modo control = las de prueba_sellada
    c3 = {}
    for l in V.IDIOMAS:
        mio, suyo = corpus_final(l, "control"), PS.corpus_modo("control")(l)
        c3[l] = {"corpus_igual": mio == suyo, "declaraciones_iguales": leer_ciego_final(l, "control") == V.leer_ciego(l)}
    c3["ok"] = all(c3[l]["corpus_igual"] and c3[l]["declaraciones_iguales"] for l in V.IDIOMAS)
    ctl.update({"control_1_referencia_publicada": c1, "control_2_camino_sellado": c2, "control_3_construccion": c3})
    ctl["ok"] = bool(c1["ok"] and c2["ok"] and c3["ok"])
    if not ctl["ok"]:
        C._guardar("control_seco_ciclo3.json", ctl)
        raise SystemExit("CONTROL EN SECO FALLA: ver resultados/control_seco_ciclo3.json")
    # --- modelo final: E ∪ V como una sola partición, rareza_EV
    parte_EV = {l: {k: dict(p, part="EV") for k, p in B[l][2].items()} for l in B}
    DEV, trEV = datos({l: (B[l][0], B[l][1], parte_EV[l]) for l in B}, tabEV, {"EV"}, {"EV"})
    pz = congelar_modelo(DEV)
    pz.update({"truncadas_K_C": trEV, "K_C": C.K_C, "rareza": "rareza_EV.json",
               "entrenamiento": "E ∪ V como una sola partición (raíces y vecinos de E ∪ V), bases de control",
               "config": {"lr": C.LR, "l2": C.L2, "pasos": C.PASOS, "eps_rejilla": C.EPS, "semillas": C.SEMILLAS[:1],
                          "cv": "5 pliegues por sha256(idioma|doc) % 5", "top": C.TOP, "max_syn": C.MAX_SYN,
                          "peso_min": C.PESO_MIN}})
    ctl["t_s"] = round(time.time() - t0, 1)
    C._guardar("control_seco_ciclo3.json", ctl)
    todo = {"modelo": pz, "huellas": ctl["sha"], "huellas_bases_control": ctl["huellas_bases"],
            "control_seco": "resultados/control_seco_ciclo3.json", "sha_control_seco": sha(CONTROL)}
    json.dump(todo, open(PESOS, "w"), ensure_ascii=False, indent=1)
    print("CONTROLES OK; congelado:", json.dumps({k: pz[k] for k in ("eps", "nodos_entrenamiento", "nodos_por_idioma",
                                                                     "truncadas_K_C")}), flush=True)


# ================================================================== validar G_nueva
def manifiesto():
    return json.load(open(GN_MANIFIESTO))


def corpus_gn_verificado(idioma):
    """El corpus de G_nueva en /tmp debe ser exactamente el del manifiesto subido, y el paquete ciego del
    repositorio debe ser ese corpus (ids y contenido), sin nada más."""
    ruta = os.path.join(GN_TMP, "corpus_%s.json" % idioma)
    m = manifiesto()["idiomas"][idioma]
    assert sha(ruta) == m["sha_archivo_corpus"], "corpus de G_nueva ≠ manifiesto (regenerar con corpus_g_nueva.py)"
    gn = json.load(open(ruta))
    paquete = [json.loads(x) for x in open(os.path.join(GN_PAQUETE, "recuerdos_gn_%s.jsonl" % idioma), encoding="utf-8")]
    assert sorted((p["id"], p["contenido"]) for p in paquete) == sorted((r["rid"], r["contenido"]) for r in gn), \
        "paquete ciego ≠ corpus"
    return gn


def validar_gn(idioma):
    corpus_gn_verificado(idioma)
    tmp, rc = V.TMP, V.ruta_ciego
    V.TMP, V.ruta_ciego = GN_TMP, (lambda l: os.path.join(GN_CIEGO, "ciego_gn_%s.jsonl" % l))
    try:
        return V.validar(idioma)
    finally:
        V.TMP, V.ruta_ciego = tmp, rc


# ================================================================== base final (hijo con el motor real)
def huellas_final(idioma):
    h = V.huellas_actuales(idioma, "ciego")            # corpus y ciego del Paso 3 + configuración del laboratorio
    h["sha_corpus_gn"] = sha(os.path.join(GN_TMP, "corpus_%s.json" % idioma))
    h["sha_ciego_gn"] = sha(os.path.join(GN_CIEGO, "ciego_gn_%s.jsonl" % idioma))
    h["sha_prueba_final"] = sha(os.path.abspath(__file__))
    h["modo"] = "final"
    return h


def verificar_final(ruta, idioma, escritor, claves=None):
    crudo = json.load(open(os.path.join(V.TMP, "corpus_%s.json" % idioma)))
    rids_G = {r["rid"] for r in crudo if r["part"] == "G"}
    c = corpus_final(idioma, "final")
    dec = leer_ciego_final(idioma, "final")
    nombre = lambda rid: dec[rid]["concepto"].lower().replace(" ", "_")
    esperados = {nombre(r["rid"]) for r in c}
    con = sqlite3.connect("file:%s?mode=ro" % ruta, uri=True)
    lp = [x[0] for x in con.execute("SELECT concepto FROM largo_plazo")]
    cp = [x[0] for x in con.execute("SELECT concepto FROM corto_plazo")]
    con.close()
    v = {"esperados": len(esperados), "largo_plazo": len(lp), "distintas": len(set(lp)),
         "conjunto_exacto": set(lp) == esperados and len(lp) == len(esperados),
         "corto_plazo_ajenas": sum(1 for x in set(cp) if x not in esperados),
         "guardia_vieja_en_base": sum(1 for x in lp if x.rsplit("_", 1)[-1] in rids_G),
         "g_nueva_en_base": sum(1 for r in c if r["part"] == "S" and nombre(r["rid"]) in set(lp))}
    v["claves_info_coinciden"] = None if claves is None else (
        {claves.get(r["rid"]) for r in c} == esperados and set(claves) == {r["rid"] for r in c})
    v["ok"] = bool(v["conjunto_exacto"] and v["corto_plazo_ajenas"] == 0 and v["guardia_vieja_en_base"] == 0
                   and v["g_nueva_en_base"] == sum(1 for r in c if r["part"] == "S")
                   and v["claves_info_coinciden"] is not False)
    return v


def hijo(idioma, ruta, salida):
    V.corpus = lambda l: corpus_final(l, "final")
    V.leer_ciego = lambda l, c=None: leer_ciego_final(l, "final")
    V.verificar_base = verificar_final
    V.hijo_construir(idioma, "ciego", ruta, salida)


def _run(args, extra=None):
    e = dict(os.environ)
    e["HOME"] = os.path.join(V.TMP, "home", hashlib.sha256(repr(args).encode()).hexdigest()[:16])
    e.update(L.BASE_ENV)
    e.update(extra or {})
    shutil.rmtree(e["HOME"], ignore_errors=True)
    os.makedirs(e["HOME"])
    p = subprocess.run([V.PY, os.path.abspath(__file__)] + [str(a) for a in args], env=e, cwd=C.CAPA_V,
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("falló %s:\n%s" % (args, p.stderr[-4000:]))


def _git(*a):
    return subprocess.run(["git", "-C", AQUI] + list(a), capture_output=True, text=True)


def _subido(ruta):
    assert _git("ls-files", "--error-unmatch", ruta).returncode == 0, "%s sin commit" % ruta
    assert _git("diff", "--quiet", "HEAD", "--", ruta).returncode == 0, "%s con cambios sin commit" % ruta
    _git("fetch", "-q", "origin", V.RAMA)
    com = _git("log", "-1", "--format=%H", "--", ruta).stdout.strip()
    assert _git("merge-base", "--is-ancestor", com, "origin/" + V.RAMA).returncode == 0, "%s no está subido" % ruta
    return com


def cmd_final(idioma):
    dest = os.path.join(RES_FINAL, "final_g_nueva_%s.json" % idioma)
    if os.path.exists(dest):
        raise SystemExit("ya existe %s: un solo intento" % dest)
    com_pesos = _subido(PESOS)
    com_man = "seco" if SECO else _subido(GN_MANIFIESTO)
    todo = json.load(open(PESOS))
    ctl = json.load(open(CONTROL))
    assert ctl["ok"] and todo["sha_control_seco"] == sha(CONTROL), "control en seco no superado o cambiado"
    assert todo["huellas"]["prueba_final.py"] == sha(os.path.abspath(__file__)), "el script cambió tras congelar"
    for k in ("ciclo3.py", "unidades3.py", "rareza_EV.json"):
        assert todo["huellas"][k] == sha(os.path.join(AQUI, k)), "%s cambió tras congelar" % k
    pz = todo["modelo"]
    assert pz["columnas"][-len(COLS):] == list(COLS) and pz["tipo"] == MODELO
    gn = corpus_gn_verificado(idioma)
    ok, inf = validar_gn(idioma)
    if not ok:
        raise SystemExit("ciego_gn_%s no pasa validar: %s" % (idioma, json.dumps(inf, ensure_ascii=False)[:800]))
    t0 = time.time()
    h = huellas_final(idioma)
    for k in ("sha_corpus", "sha_ciego", "sha_config"):   # mismo corpus, ciego y motor que las bases del congelado
        assert h[k] == todo["huellas_bases_control"][idioma][k], "%s ≠ el de las bases de control congeladas" % k
    d = os.path.join(TMP_FINAL, idioma)
    ruta = os.path.join(d, "V.db")
    if os.path.exists(ruta + ".info.json") and \
            any(json.load(open(ruta + ".info.json")).get(k) != v for k, v in h.items()):
        shutil.rmtree(d)
    os.makedirs(d, exist_ok=True)
    if not os.path.exists(ruta + ".info.json"):
        _run(["hijo", idioma, ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(h)})
    info = json.load(open(ruta + ".info.json"))
    assert all(info.get(k) == v for k, v in h.items()), "huellas de la base ≠ actuales"
    vb = verificar_final(ruta, idioma, "ciego", info["claves"])
    assert vb["ok"], "verificación de la base final falló: %s" % json.dumps(vb)
    # partición por concepto: E ∪ V → "EV", G_nueva → "S"
    rec, _ar = C.leer3(ruta)
    docs = {r["rid"]: (r["doc"], "S" if r["part"] == "S" else "EV") for r in corpus_final(idioma, "final")}
    parte = {clave: {"part": docs[rid][1], "doc": docs[rid][0], "idioma": idioma} for rid, clave in info["claves"].items()}
    assert set(parte) == set(rec)
    tab = C._tabla("EV")
    base = {idioma: (ruta, rec, parte)}
    Dp, trp = datos(base, tab, {"S"}, {"S"})
    Da, tra = datos(base, tab, {"S"}, {"S", "EV"})
    fp, fa = evaluar_listas(Dp, pz), evaluar_listas(Da, pz)
    out = {"idioma": idioma, "pesos": {"commit": com_pesos, "sha256": sha(PESOS)}, "manifiesto_g_nueva": com_man,
           "huellas": h, "verificacion_base": vb, "recuerdos_g_nueva": len(gn),
           "documentos_g_nueva": len({r["doc"] for r in gn}),
           "primaria_G_nueva": {"truncadas_K_C": trp, **criterio(fp)},
           "ampliada_E_V_G_nueva": {"truncadas_K_C": tra, **criterio(fa)},
           "por_tipo_del_verdadero": {t: {"nodos": len(v), "dif": round(sum(v) / len(v), 6)} for t, v in sorted(
               {t: [f["modelo"][0] - f["piso"][0] for f in fp if f["tipo_verdadero"] == t]
                for t in {f["tipo_verdadero"] for f in fp}}.items())},
           "nodos_primaria": fp, "info_construccion": {k: v for k, v in info.items() if k != "claves"},
           "t_total_s": round(time.time() - t0, 1)}
    r = out["primaria_G_nueva"]["dif_MRR5"][idioma]
    out["pasa"] = bool(r.get("medible") and r.get("cumple"))
    out["seco"] = SECO
    os.makedirs(RES_FINAL, exist_ok=True)
    json.dump(out, open(dest, "w"), ensure_ascii=False, indent=1)
    print(idioma, "FINAL", json.dumps({"pasa": out["pasa"], **r}, ensure_ascii=False), flush=True)


def cmd_preparar_seco(idioma):
    assert SECO, "solo con CICLO3_SECO=1"
    viejo = [r for r in CORPUS_ORIGINAL(idioma) if r["part"] == "V"]
    gn = [{"doc": "seco/" + r["doc"], "k": r["k"], "part": "GN", "fuente": "seco", "contenido": r["contenido"],
           "rid": idioma + hashlib.sha256(("seco|" + r["rid"]).encode()).hexdigest()[:8], "rid_origen": r["rid"]}
          for r in viejo]
    for d in (GN_TMP, GN_CIEGO, GN_PAQUETE):
        os.makedirs(d, exist_ok=True)
    ruta = os.path.join(GN_TMP, "corpus_%s.json" % idioma)
    json.dump(gn, open(ruta, "w"), ensure_ascii=False)
    nuevo = {r["rid_origen"]: r["rid"] for r in gn}
    with open(os.path.join(GN_CIEGO, "ciego_gn_%s.jsonl" % idioma), "w", encoding="utf-8") as f:
        for linea in open(RUTA_CIEGO_ORIGINAL(idioma), encoding="utf-8"):
            if linea.strip():
                x = json.loads(linea)
                if x["id"] in nuevo:
                    f.write(json.dumps(dict(x, id=nuevo[x["id"]]), ensure_ascii=False) + "\n")
    with open(os.path.join(GN_PAQUETE, "recuerdos_gn_%s.jsonl" % idioma), "w", encoding="utf-8") as f:
        for r in gn:
            f.write(json.dumps({"id": r["rid"], "contenido": r["contenido"]}, ensure_ascii=False) + "\n")
    man = json.load(open(GN_MANIFIESTO)) if os.path.exists(GN_MANIFIESTO) else {"idiomas": {}}
    man["idiomas"][idioma] = {"sha_archivo_corpus": sha(ruta), "recuerdos": len(gn)}
    json.dump(man, open(GN_MANIFIESTO, "w"), ensure_ascii=False, indent=1)
    print(idioma, "seco preparado:", len(gn), "recuerdos de V como G_nueva", flush=True)


def cmd_resumen():
    r = {}
    for i in V.IDIOMAS:
        p = os.path.join(RES_FINAL, "final_g_nueva_%s.json" % i)
        if os.path.exists(p):
            x = json.load(open(p))
            r[i] = {"pasa": x["pasa"], "primaria": x["primaria_G_nueva"]["dif_MRR5"][i],
                    "MRR5": x["primaria_G_nueva"]["MRR5"][i],
                    "ampliada": x["ampliada_E_V_G_nueva"]["dif_MRR5"][i]}
        else:
            r[i] = None
    out = {"por_idioma": r, "pasa_en_los_4": all(v and v["pasa"] for v in r.values())}
    json.dump(out, open(os.path.join(RES_FINAL, "final_g_nueva_resumen.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "hijo":
        hijo(*sys.argv[2:])
    elif cmd == "congelar":
        cmd_congelar()
    elif cmd == "validar_gn":
        sys.exit(0 if all([validar_gn(i)[0] for i in sys.argv[2:]]) else 1)
    elif cmd == "final":
        for i in sys.argv[2:]:
            cmd_final(i)
    elif cmd == "resumen":
        cmd_resumen()
    elif cmd == "preparar_seco":
        for i in sys.argv[2:]:
            cmd_preparar_seco(i)
    else:
        raise SystemExit(__doc__)
