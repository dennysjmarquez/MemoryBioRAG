"""Prueba sellada sobre la Guardia (protocolo: admision/PROTOCOLO_PRUEBA_SELLADA.md, aprobado por Dennys el 30-11
con la lista definitiva S_tem, X_min, X_contenido; X_max fuera por redundante).

No modifica el laboratorio ni el motor. Reutiliza `laboratorio_capa_V.hijo_construir` TAL CUAL; la única diferencia
de construcción es que no filtra la Guardia. Para eso, en el proceso hijo se sustituyen dos funciones del módulo
(no el archivo):
  - `corpus`: la partición que se quiere ingerir se etiqueta "S" (la de evaluación) para que el filtro `!= "G"` del
    laboratorio no la quite;
  - `verificar_base`: la del laboratorio exige que la Guardia NO esté; aquí se exige el conjunto exacto de la base
    sellada.

Dos modos de base (mismo código de construcción, misma semilla, mismo reloj, mismos sueños, mismo escritor ciego):
  control   E ∪ V; V hace de Guardia ("S"); la Guardia real no se lee ni se ingiere. Es la misma base publicada en
            resultados/v_ciego_{idioma}.json (mismo conjunto → mismo orden barajado).
  sellada   E ∪ V ∪ G (1690 recuerdos); G es "S".

Medición: `L.hijo_medir(..., buscar="0")`. Las agujas locales no usan el Top-K del buscador (solo R, que no entra en
esta prueba); rasgos y aristas son idénticos. El control 1 lo comprueba al reproducir lo publicado al decimal.

Comandos:
  preparar IDIOMA   base de control → control 2 (congelado ajustado en E, evaluado en V = publicado E→V) y control 1
                    (camino sellado completo con V como Guardia = publicado) → pesos congelados ajustados con E ∪ V.
                    Escribe admision/resultados/control_seco_{idioma}.json y admision/pesos_congelados.json.
                    No lee la Guardia.
  sellada IDIOMA    exige: pesos_congelados.json en git sin cambios y subido, control del idioma superado, y que no
                    exista ya un resultado sellado (un solo intento). Construye la base con los 1690, mide y evalúa
                    en G con los pesos congelados → admision/resultados/sellada_{idioma}.json.
  resumen           aplica el criterio (§7) a los cuatro idiomas → admision/resultados/sellada_resumen.json.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import hashlib
import sqlite3
import time
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPA_V = os.path.dirname(AQUI)
sys.path.insert(0, CAPA_V)
import laboratorio_capa_V as V  # noqa: E402

L = V.L
AGUJAS = ("S_tem", "X_min", "X_contenido")                 # lista definitiva (30-11)
MODELOS = {n: [n] for n in AGUJAS}
MODELOS["combinacion"] = list(AGUJAS)
RES = os.path.join(AQUI, "resultados")
PESOS = os.path.join(AQUI, "pesos_congelados.json")
TMP = os.path.join(V.TMP, "sellada")
AUC_MIN = 0.60
CORPUS_ORIGINAL = V.corpus


# ================================================================== base
def corpus_modo(modo):
    def f(idioma):
        c = CORPUS_ORIGINAL(idioma)
        if modo == "control":
            return [dict(r, part="S") if r["part"] == "V" else r for r in c if r["part"] != "G"]
        if modo == "sellada":
            return [dict(r, part="S") if r["part"] == "G" else r for r in c]
        raise ValueError(modo)
    return f


def verificar_modo(modo):
    def f(ruta, idioma, escritor, claves=None):
        crudo = json.load(open(os.path.join(V.TMP, "corpus_%s.json" % idioma)))
        rids_G = {r["rid"] for r in crudo if r["part"] == "G"}
        c = corpus_modo(modo)(idioma)
        dec = V.leer_ciego(idioma)
        nombre = lambda rid: dec[rid]["concepto"].lower().replace(" ", "_")
        esperados = {nombre(r["rid"]) for r in c}
        con = sqlite3.connect("file:%s?mode=ro" % ruta, uri=True)
        lp = [x[0] for x in con.execute("SELECT concepto FROM largo_plazo")]
        cp = [x[0] for x in con.execute("SELECT concepto FROM corto_plazo")]
        con.close()
        v = {"modo": modo, "esperados": len(esperados), "largo_plazo": len(lp), "distintas": len(set(lp)),
             "conjunto_exacto": set(lp) == esperados and len(lp) == len(esperados),
             "corto_plazo_ajenas": sum(1 for x in set(cp) if x not in esperados),
             "guardia_real_en_base": sum(1 for x in lp if x.rsplit("_", 1)[-1] in rids_G)}
        v["claves_info_coinciden"] = None if claves is None else (
            {claves.get(r["rid"]) for r in c} == esperados and set(claves) == {r["rid"] for r in c})
        g_ok = v["guardia_real_en_base"] == (len(rids_G) if modo == "sellada" else 0)
        v["ok"] = bool(v["conjunto_exacto"] and v["corto_plazo_ajenas"] == 0 and g_ok
                       and v["claves_info_coinciden"] is not False)
        return v
    return f


def huellas(idioma, modo):
    h = V.huellas_actuales(idioma, "ciego")
    h["sha_prueba_sellada"] = V.sha256_archivo(os.path.abspath(__file__))
    h["modo"] = modo
    return h


def _run(args, extra=None):
    """Como V._run, pero ejecutando este archivo (para que el hijo use las funciones sustituidas)."""
    e = dict(os.environ)
    e["HOME"] = os.path.join(V.TMP, "home", hashlib.sha256(repr(args).encode()).hexdigest()[:16])
    e.update(L.BASE_ENV)
    e.update(extra or {})
    shutil.rmtree(e["HOME"], ignore_errors=True)
    os.makedirs(e["HOME"])
    p = subprocess.run([V.PY, os.path.abspath(__file__)] + [str(a) for a in args], env=e, cwd=CAPA_V,
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("falló %s:\n%s" % (args, p.stderr[-4000:]))


def hijo(modo, idioma, ruta, salida):
    V.corpus = corpus_modo(modo)
    V.verificar_base = verificar_modo(modo)
    V.hijo_construir(idioma, "ciego", ruta, salida)


def base(idioma, modo):
    ok, _ = V.validar(idioma)
    if not ok:
        raise SystemExit("ciego_%s no pasa validar" % idioma)
    ref = json.load(open(os.path.join(V.RES, "v_ciego_%s.json" % idioma)))
    h = huellas(idioma, modo)
    assert all(h[k] == ref["huellas"][k] for k in ref["huellas"]), "huellas distintas de las publicadas"
    d = os.path.join(TMP, "%s_%s" % (modo, idioma))
    ruta = os.path.join(d, "V.db")
    if os.path.exists(ruta + ".info.json") and json.load(open(ruta + ".info.json")).get("sha_prueba_sellada") \
            != h["sha_prueba_sellada"]:
        shutil.rmtree(d)
    os.makedirs(d, exist_ok=True)
    t0 = time.time()
    if not os.path.exists(ruta + ".info.json"):
        _run(["hijo", modo, idioma, ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(h)})
    t_c = time.time() - t0
    info = json.load(open(ruta + ".info.json"))
    assert all(info.get(k) == h[k] for k in h), "huellas de la base ≠ actuales"
    vb = verificar_modo(modo)(ruta, idioma, "ciego", info["claves"])
    if not vb["ok"]:
        raise SystemExit("verificación de la base falló: %s" % json.dumps(vb))
    c = corpus_modo(modo)(idioma)
    cj = os.path.join(d, "conceptos.json")
    json.dump([info["claves"][r["rid"]] for r in c], open(cj, "w"))
    sal = ruta + ".med.json"
    if not os.path.exists(sal):
        V._run(["medir", ruta, cj, sal, "0"], L.ENV_MEDIR)
    med = json.load(open(sal))
    assert med["original_intacta"], "la medición modificó la base"
    return {"c": c, "info": info, "med": med, "vb": vb, "huellas": h, "t_construir_s": round(t_c, 1),
            "t_total_s": round(time.time() - t0, 1)}


# ================================================================== filas (réplica de `analizar`)
def filas_de(B):
    c, info, med = B["c"], B["info"], B["med"]
    clave = info["claves"]
    por_clave = {clave[r["rid"]]: r for r in c}
    rasgos = med["rasgos"]
    ag = L.Agujas(med, {}, {})
    mejor, grado = {}, Counter()
    for o, d, t, p in med["aristas"]:
        if o == d or o not in por_clave or d not in por_clave or p is None or p < V.PESO_MIN:
            continue
        k = frozenset((o, d))
        cand = (L.PRIORIDAD.get(t, 50), -p, t)
        if k not in mejor or cand < mejor[k]:
            mejor[k] = cand
    vec = {}
    for k, (pr, mp, t) in mejor.items():
        a, b = sorted(k)
        if rasgos[a]["estado"] == "activo" and rasgos[b]["estado"] == "activo":
            grado[a] += 1
            grado[b] += 1
            vec.setdefault(a, []).append((b, pr, -mp, t))
            vec.setdefault(b, []).append((a, pr, -mp, t))
    filas, cache = [], {}
    for a in sorted(vec):
        ra = por_clave[a]
        for b, pr, p, t in vec[a]:
            rb = por_clave[b]
            kk = (min(a, b), max(a, b))
            if kk not in cache:
                cache[kk] = ag.valores(kk[0], kk[1], "locales")
            v = cache[kk]
            filas.append({"part": ra["part"] if rb["part"] == ra["part"] else ra["part"] + "amp", "A": a, "b": b,
                          "doc": ra["doc"], "y": int(ra["doc"] == rb["doc"]), "p": -100.0 * pr + p, "tipo": t,
                          **{n: (v[n] if v[n] is not None else 0.0) for n in AGUJAS}})
    return filas, grado, por_clave, len(mejor)


# ================================================================== pesos congelados
def congelar(cols, fs):
    np = V._np()
    X = np.array([[f["p"]] + [float(f[c]) for c in cols] for f in fs])
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    w = V.logistica((X - mu) / sd, np.array([f["y"] for f in fs], float))
    return {"columnas": ["piso"] + list(cols), "mu": [float(x) for x in mu], "sd": [float(x) for x in sd],
            "w": [float(x) for x in w], "n_pares": len(fs), "positivos": int(sum(f["y"] for f in fs))}


def puntuador(pz):
    np = V._np()
    mu, sd, w = np.array(pz["mu"]), np.array(pz["sd"]), np.array(pz["w"])
    cols = pz["columnas"][1:]
    return lambda f: float(((np.array([f["p"]] + [float(f[c]) for c in cols]) - mu) / sd) @ w[:-1])


# ================================================================== evaluación en la partición S
def listas(fs):
    li = {}
    for f in fs:
        li.setdefault(f["A"], []).append(f)
    no = sorted(a for a, x in li.items() if any(f["y"] for f in x) and not all(f["y"] for f in x))
    rng = random.Random(V.SEMILLA)
    rp = {a: V.rr_esperado([f["p"] for f in li[a]], [f["y"] for f in li[a]], rng) for a in no}
    return {"listas": li, "nodos": no, "rr_piso": rp, "doc": {a: li[a][0]["doc"] for a in no}}


def c35(pz, lst, potencia=True):
    m = puntuador(pz)
    if not lst["nodos"]:
        return {"medible": False, "motivo": "sin nodos"}
    rng = random.Random(V.SEMILLA)
    rr = {a: V.rr_esperado([m(x) for x in lst["listas"][a]], [x["y"] for x in lst["listas"][a]], rng)
          for a in lst["nodos"]}
    d_ = {a: rr[a] - lst["rr_piso"][a] for a in lst["nodos"]}
    por_doc = {}
    for a in lst["nodos"]:
        por_doc.setdefault(lst["doc"][a], []).append(d_[a])
    lo, hi = V.bootstrap_docs(por_doc, lambda xs: sum(xs) / len(xs) if xs else None)
    r = {"medible": True, "nodos": len(d_), "documentos": len(por_doc), "MRR": round(sum(rr.values()) / len(rr), 6),
         "MRR_piso": round(sum(lst["rr_piso"][a] for a in lst["nodos"]) / len(d_), 6),
         "dif": round(sum(d_.values()) / len(d_), 6), "IC95": [round(lo, 6), round(hi, 6)]}
    if potencia and (len(d_) < V.MIN_NODOS or len(por_doc) < V.MIN_DOCS):
        r.update({"medible": False, "motivo": "no medible por potencia (%d nodos, %d documentos)"
                  % (len(d_), len(por_doc)), "cumple": False})
    else:
        r["cumple"] = bool(lo is not None and lo > 0)
    return r


def c33(n, fs):
    pos = [f[n] for f in fs if f["y"]]
    neg = [f[n] for f in fs if not f["y"]]
    if not pos or not neg:
        return {"medible": False}
    por_doc = {}
    for f in fs:
        por_doc.setdefault(f["doc"], []).append(f)

    def est(xs):
        p_ = [x[n] for x in xs if x["y"]]
        q_ = [x[n] for x in xs if not x["y"]]
        return V.auc(p_, q_) if p_ and q_ else None
    lo, hi = V.bootstrap_docs(por_doc, est, B=1000)
    return {"medible": True, "AUC": round(V.auc(pos, neg), 6), "IC95": [round(lo, 6), round(hi, 6)]}


def evaluar(filas, grado, por_clave, pesos):
    """Todo lo de §6 sobre la partición S con los pesos dados (no se ajusta nada aquí)."""
    S = [f for f in filas if f["part"] == "S"]
    S_amp = S + [f for f in filas if f["part"] == "Samp"]
    LP, LA = listas(S), listas(S_amp)
    out = {"n_pares_S": len(S), "positivos_S": sum(f["y"] for f in S), "n_pares_S_ampliada": len(S_amp),
           "tipos_S": dict(Counter(f["tipo"] for f in S)),
           "potencia": {"primaria": {"nodos": len(LP["nodos"]), "documentos": len(set(LP["doc"].values()))},
                        "ampliada": {"nodos": len(LA["nodos"]), "documentos": len(set(LA["doc"].values()))}},
           "MRR_piso": round(sum(LP["rr_piso"].values()) / len(LP["nodos"]), 6) if LP["nodos"] else None}

    def jac(f):
        ua, ub = L.U(por_clave[f["A"]]["contenido"]), L.U(por_clave[f["b"]]["contenido"])
        return len(ua & ub) / len(ua | ub) if (ua or ub) else 0.0
    for f in S:
        f["_jac"] = jac(f)
    jp = sorted(f["_jac"] for f in S if f["y"])
    umbral = jp[len(jp) // 2] if jp else 1.0
    duros = [f for f in S if f["y"] or f["_jac"] >= umbral]
    out["negativos_duros"] = sum(1 for f in duros if not f["y"])
    out["modelos"] = {}
    for nombre, pz in pesos.items():
        r = {"C3.5": c35(pz, LP), "C3.5_ampliada": c35(pz, LA)}
        if nombre in AGUJAS:
            vals = [f[nombre] for f in S]
            g = [grado[f["A"]] for f in S]
            r["C3.3"] = c33(nombre, S)
            r["C3.3_duros"] = c33(nombre, duros)
            rho = L.spearman(vals, g) if len(set(vals)) > 1 and len(set(g)) > 1 else None
            r["C3.7_rho"] = None if rho is None else round(rho, 6)
        out["modelos"][nombre] = r
    return out


def decide(ev):
    """Criterio §7 de un idioma (lo que pasa en ESE idioma; la admisión exige los cuatro)."""
    d = {}
    for nombre, r in ev["modelos"].items():
        c = r["C3.5"]
        ok35 = bool(c.get("medible") and c.get("cumple"))
        if nombre in AGUJAS:
            a = r["C3.3"]
            ok33 = bool(a.get("medible") and a["AUC"] >= AUC_MIN)
            d[nombre] = {"C3.5_IC_inf>0": ok35, "C3.3_AUC>=0.60": ok33, "pasa": ok35 and ok33}
        else:
            d[nombre] = {"C3.5_IC_inf>0": ok35, "pasa": ok35}
    return d


# ================================================================== comandos
def preparar(idioma):
    t0 = time.time()
    ref = json.load(open(os.path.join(V.RES, "v_ciego_%s.json" % idioma)))
    B = base(idioma, "control")
    filas, grado, por_clave, n_aristas = filas_de(B)
    E = [f for f in filas if f["part"] == "E"]
    S = [f for f in filas if f["part"] == "S"]
    ctl = {"idioma": idioma, "huellas": B["huellas"], "verificacion_base": B["vb"],
           "t_construir_s": B["t_construir_s"]}
    # --- conteos = publicados
    conteos = {"n_aristas_canal2": (n_aristas, ref["n_aristas_canal2"]), "n_pares_E": (len(E), ref["n_pares_E"]),
               "n_pares_V": (len(S), ref["n_pares_V"]), "positivos_E": (sum(f["y"] for f in E), ref["positivos_E"]),
               "positivos_V": (sum(f["y"] for f in S), ref["positivos_V"])}
    # --- control 2: congelado ajustado SOLO con E–E, evaluado en las listas de V = publicado E→V (cada aguja)
    pesos_E = {n: congelar(cols, E) for n, cols in MODELOS.items()}
    pesos_E_rt = json.loads(json.dumps(pesos_E))          # ida y vuelta por JSON, como se guardarán
    LV = listas(S)
    c2 = {}
    for n in AGUJAS:
        r = c35(pesos_E_rt[n], LV, potencia=False)
        pub = ref["agujas"][n]["C3.5"]["E→V"]
        c2[n] = {"medido": {k: r[k] for k in ("nodos", "MRR", "dif", "IC95")},
                 "publicado": {k: pub[k] for k in ("nodos", "MRR", "dif", "IC95")}}
        c2[n]["igual"] = c2[n]["medido"] == c2[n]["publicado"]
    ctl["control_2"] = {"conteos": {k: {"medido": a, "publicado": b, "igual": a == b} for k, (a, b) in conteos.items()},
                        "agujas": c2}
    ctl["control_2"]["ok"] = all(x["igual"] for x in ctl["control_2"]["conteos"].values()) and \
        all(x["igual"] for x in c2.values())
    # --- control 1: camino sellado completo (evaluar + decide) con V como Guardia y pesos de E
    ev = evaluar(filas, grado, por_clave, pesos_E_rt)
    c1 = {}
    for n in AGUJAS:
        m, pub = ev["modelos"][n], ref["agujas"][n]
        pares = {"C3.5": (m["C3.5"], pub["C3.5"]["E→V"], ("nodos", "MRR", "dif", "IC95")),
                 "C3.5_ampliada": (m["C3.5_ampliada"], pub["C3.5_ampliada"]["E→V"], ("nodos", "MRR", "dif", "IC95")),
                 "C3.3": (m["C3.3"], pub["C3.3"], ("AUC", "IC95")),
                 "C3.3_duros": (m["C3.3_duros"], pub["C3.3_duros"], ("AUC", "IC95"))}
        c1[n] = {k: {"igual": all(a.get(x) == b.get(x) for x in ks), "medido": {x: a.get(x) for x in ks},
                     "publicado": {x: b.get(x) for x in ks}} for k, (a, b, ks) in pares.items()}
        c1[n]["C3.7_rho"] = {"igual": m["C3.7_rho"] == pub["C3.7_rho"], "medido": m["C3.7_rho"],
                             "publicado": pub["C3.7_rho"]}
    otros = {"MRR_piso": (ev["MRR_piso"], ref["MRR_piso"]), "negativos_duros": (ev["negativos_duros"],
                                                                             ref["negativos_duros_V"])}
    ctl["control_1"] = {"evaluacion_V_como_G": ev, "decision_V_como_G": decide(ev), "comparacion": c1,
                        "otros": {k: {"medido": a, "publicado": b, "igual": a == b} for k, (a, b) in otros.items()}}
    ctl["control_1"]["ok"] = all(x["igual"] for n in c1 for x in c1[n].values()) and \
        all(x["igual"] for x in ctl["control_1"]["otros"].values()) and \
        set(ctl["control_1"]["decision_V_como_G"]) == set(MODELOS)
    # --- pesos congelados: TODOS los pares E–E y V–V (sin G)
    pesos = {n: congelar(cols, E + S) for n, cols in MODELOS.items()}
    ctl["ok"] = ctl["control_1"]["ok"] and ctl["control_2"]["ok"]
    ctl["t_s"] = round(time.time() - t0, 1)
    os.makedirs(RES, exist_ok=True)
    json.dump(ctl, open(os.path.join(RES, "control_seco_%s.json" % idioma), "w"), ensure_ascii=False, indent=1)
    if not ctl["ok"]:
        raise SystemExit("CONTROL FALLA en %s: ver control_seco_%s.json" % (idioma, idioma))
    todo = json.load(open(PESOS)) if os.path.exists(PESOS) else {"agujas": list(AGUJAS), "idiomas": {}}
    todo["idiomas"][idioma] = {"huellas_base": {k: v for k, v in B["huellas"].items() if k != "modo"},
                               "entrenamiento": "pares E–E y V–V de la base publicada (sin G)", "modelos": pesos}
    json.dump(todo, open(PESOS, "w"), ensure_ascii=False, indent=1)
    print(idioma, "CONTROLES OK", ctl["t_s"], "s", flush=True)


def _git(*a):
    return subprocess.run(["git", "-C", AQUI] + list(a), capture_output=True, text=True)


def sellada(idioma):
    dest = os.path.join(RES, "sellada_%s.json" % idioma)
    if os.path.exists(dest):
        raise SystemExit("ya existe %s: un solo intento" % dest)
    # pesos congelados en git, sin cambios locales, y subidos
    rel = os.path.relpath(PESOS, L.RAIZ)
    assert _git("ls-files", "--error-unmatch", PESOS).returncode == 0, "pesos sin commit"
    assert _git("diff", "--quiet", "HEAD", "--", PESOS).returncode == 0, "pesos con cambios sin commit"
    _git("fetch", "-q", "origin", V.RAMA)
    assert _git("merge-base", "--is-ancestor", _git("log", "-1", "--format=%H", "--", PESOS).stdout.strip(),
                "origin/" + V.RAMA).returncode == 0, "el commit de los pesos no está subido"
    ctl = json.load(open(os.path.join(RES, "control_seco_%s.json" % idioma)))
    assert ctl["ok"], "control en seco no superado"
    assert ctl["huellas"]["sha_prueba_sellada"] == V.sha256_archivo(os.path.abspath(__file__)), \
        "el script cambió después del control en seco"
    todo = json.load(open(PESOS))
    pesos = todo["idiomas"][idioma]["modelos"]
    assert list(todo["agujas"]) == list(AGUJAS)
    t0 = time.time()
    B = base(idioma, "sellada")
    filas, grado, por_clave, n_aristas = filas_de(B)
    ev = evaluar(filas, grado, por_clave, pesos)
    out = {"idioma": idioma, "pesos": {"archivo": rel, "commit": _git("log", "-1", "--format=%H", "--", PESOS).stdout.strip(),
                                       "sha256": V.sha256_archivo(PESOS)},
           "huellas": B["huellas"], "verificacion_base": B["vb"], "n_recuerdos_base": len(por_clave),
           "n_aristas_canal2": n_aristas, "n_pares_E": sum(f["part"] == "E" for f in filas),
           "n_pares_V": sum(f["part"] == "V" for f in filas), "evaluacion_G": ev, "decision": decide(ev),
           "info_construccion": {k: v for k, v in B["info"].items() if k != "claves"},
           "t_construir_s": B["t_construir_s"], "t_total_s": round(time.time() - t0, 1)}
    json.dump(out, open(dest, "w"), ensure_ascii=False, indent=1)
    print(idioma, "SELLADA", json.dumps(out["decision"], ensure_ascii=False), flush=True)


def resumen():
    r = {}
    for i in V.IDIOMAS:
        p = os.path.join(RES, "sellada_%s.json" % i)
        r[i] = json.load(open(p))["decision"] if os.path.exists(p) else None
    out = {"por_idioma": r, "admitidas": [], "combinacion_pasa_en_los_4": None}
    if all(r.values()):
        out["admitidas"] = [n for n in AGUJAS if all(r[i][n]["pasa"] for i in r)]
        out["combinacion_pasa_en_los_4"] = all(r[i]["combinacion"]["pasa"] for i in r)
    json.dump(out, open(os.path.join(RES, "sellada_resumen.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "hijo":
        hijo(*sys.argv[2:])
    elif cmd == "preparar":
        for i in sys.argv[2:]:
            preparar(i)
    elif cmd == "sellada":
        for i in sys.argv[2:]:
            sellada(i)
    elif cmd == "resumen":
        resumen()
