"""¿Son redundantes X_max y X_contenido? Correlación par a par en el canal 2 (decisión de Dennys, 30-11).

No modifica el laboratorio ni el motor. Para cada idioma:
  1. obtiene la base del escritor ciego con las MISMAS huellas que resultados/v_ciego_{idioma}.json (reutiliza una
     existente en /tmp si coincide; si no, la reconstruye en /tmp/capa_V/admision/{idioma});
  2. reproduce los pares del canal 2 como `analizar` (Guardia fuera) y comprueba que coinciden con lo publicado
     (nº de pares y positivos de E y V; Δ MRR cruzado de X_max y X_contenido idéntico);
  3. mide, sobre los pares E ∪ V (cada par no ordenado una vez) y sobre V:
       - Pearson y Spearman entre X_max y X_contenido, y % de pares con el mismo valor exacto;
       - dentro de cada lista evaluable del canal 2: % de listas en que ordenan igual y τ de Kendall medio;
       - aporte incremental, con el mismo ajuste cruzado E↔V e IC95 por documento: MRR([piso, X_max, X_contenido])
         − MRR([piso, X_max]) y al revés.
Uso:  python admision/correlacion_X.py es en zh ja   → admision/resultados/correlacion_X.json
"""
import json
import os
import random
import sys
import time
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPA_V = os.path.dirname(AQUI)
sys.path.insert(0, CAPA_V)
import laboratorio_capa_V as V  # noqa: E402

L = V.L
A1, A2 = "X_max", "X_contenido"


def base(idioma):
    """Devuelve (ruta, info, med) de una base cuyas huellas coinciden con el resultado publicado."""
    ref = json.load(open(os.path.join(V.RES, "v_ciego_%s.json" % idioma)))
    ok, _ = V.validar(idioma)
    assert ok
    h = V.huellas_actuales(idioma, "ciego")
    assert h == ref["huellas"], "huellas distintas del resultado publicado"
    for d in ("ciego_%s" % idioma, "ciclo_B/%s" % idioma, "admision/%s" % idioma):
        ruta = os.path.join(V.TMP, d, "V.db")
        if os.path.exists(ruta + ".info.json") and os.path.exists(ruta + ".med.json"):
            info = json.load(open(ruta + ".info.json"))
            if all(info.get(k) == h[k] for k in h):
                break
    else:
        d = os.path.join(V.TMP, "admision", idioma)
        os.makedirs(d, exist_ok=True)
        ruta = os.path.join(d, "V.db")
        V._run(["construir", idioma, "ciego", ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(h)})
        info = json.load(open(ruta + ".info.json"))
        c = V.corpus(idioma)
        cj = os.path.join(d, "conceptos.json")
        json.dump([info["claves"][r["rid"]] for r in c if r["part"] != "G" and r["rid"] in info["claves"]],
                  open(cj, "w"))
        V._run(["medir", ruta, cj, ruta + ".med.json"], L.ENV_MEDIR)
    info = json.load(open(ruta + ".info.json"))
    assert V.verificar_base(ruta, idioma, "ciego", info["claves"])["ok"]
    return ruta, info, json.load(open(ruta + ".med.json")), ref


def pares(idioma, info, med):
    """Réplica de la construcción de filas de `analizar` (solo lo necesario: y, p, X_max, X_contenido)."""
    c = V.corpus(idioma)
    clave = info["claves"]
    por_clave = {clave[r["rid"]]: r for r in c if r["rid"] in clave and r["part"] != "G"}
    rasgos = med["rasgos"]
    ag = L.Agujas(med, {}, {})
    mejor = {}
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
            vec.setdefault(a, []).append((b, pr, -mp, t))
            vec.setdefault(b, []).append((a, pr, -mp, t))
    filas, cache = [], {}
    for a in sorted(vec):
        ra = por_clave[a]
        for b, pr, p, t in vec[a]:
            rb = por_clave[b]
            if ra["part"] != rb["part"]:
                continue
            kk = (min(a, b), max(a, b))
            if kk not in cache:
                cache[kk] = ag.valores(kk[0], kk[1], "locales")
            v = cache[kk]
            filas.append({"part": ra["part"], "A": a, "b": b, "kk": kk, "doc": ra["doc"],
                          "y": int(ra["doc"] == rb["doc"]), "p": -100.0 * pr + p,
                          A1: v[A1] or 0.0, A2: v[A2] or 0.0})
    return filas


def listas(fs):
    li = {}
    for f in fs:
        li.setdefault(f["A"], []).append(f)
    no = sorted(a for a, x in li.items() if any(f["y"] for f in x) and not all(f["y"] for f in x))
    rng = random.Random(V.SEMILLA)
    rp = {a: V.rr_esperado([f["p"] for f in li[a]], [f["y"] for f in li[a]], rng) for a in no}
    return {"listas": li, "nodos": no, "rr_piso": rp, "doc": {a: li[a][0]["doc"] for a in no}}


def modelo(cols, fs):
    np = V._np()
    X = np.array([[f["p"]] + [float(f[c]) for c in cols] for f in fs])
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    w = V.logistica((X - mu) / sd, np.array([f["y"] for f in fs], float))
    return lambda f: float(((np.array([f["p"]] + [float(f[c]) for c in cols]) - mu) / sd) @ w[:-1])


def rr_cruzado(cols, P, LST):
    """RR por nodo (ajuste cruzado E→V y V→E), como c35 del laboratorio."""
    rr = {}
    for ent, ev in (("E", "V"), ("V", "E")):
        m, lst = modelo(cols, P[ent]), LST[ev]
        rng = random.Random(V.SEMILLA)
        for a in lst["nodos"]:
            rr[(ev, a)] = V.rr_esperado([m(x) for x in lst["listas"][a]], [x["y"] for x in lst["listas"][a]], rng)
    return rr


def dif_ic(r1, r0, LST):
    por_doc = {}
    for k in r1:
        por_doc.setdefault(LST[k[0]]["doc"][k[1]], []).append(r1[k] - r0[k])
    d = [x for xs in por_doc.values() for x in xs]
    lo, hi = V.bootstrap_docs(por_doc, lambda xs: sum(xs) / len(xs) if xs else None)
    return {"dif": round(sum(d) / len(d), 6), "IC95": [round(lo, 6), round(hi, 6)], "nodos": len(d),
            "documentos": len(por_doc), "cumple": bool(lo > 0)}


def kendall(x, y):
    n, s, tx, ty = len(x), 0, 0, 0
    for i in range(n):
        for j in range(i + 1, n):
            a, b = (x[i] > x[j]) - (x[i] < x[j]), (y[i] > y[j]) - (y[i] < y[j])
            s += a * b
            tx += a != 0
            ty += b != 0
    return s / (tx * ty) ** 0.5 if tx and ty else None


def pearson(x, y):
    np = V._np()
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.corrcoef(x, y)[0, 1]) if x.std() and y.std() else None


def un_idioma(idioma):
    t0 = time.time()
    ruta, info, med, ref = base(idioma)
    filas = pares(idioma, info, med)
    P = {k: [f for f in filas if f["part"] == k] for k in ("E", "V")}
    LST = {k: listas(P[k]) for k in ("E", "V")}
    piso = {(k, a): LST[k]["rr_piso"][a] for k in ("E", "V") for a in LST[k]["nodos"]}
    r1, r2, r12 = rr_cruzado([A1], P, LST), rr_cruzado([A2], P, LST), rr_cruzado([A1, A2], P, LST)
    rep = {A1: dif_ic(r1, piso, LST), A2: dif_ic(r2, piso, LST)}
    control = {"n_pares_E": len(P["E"]) == ref["n_pares_E"], "n_pares_V": len(P["V"]) == ref["n_pares_V"],
               "positivos_V": sum(f["y"] for f in P["V"]) == ref["positivos_V"]}
    for n in (A1, A2):
        pub = ref["agujas"][n]["C3.5"]["cruzado"]
        control["C3.5_" + n] = rep[n]["dif"] == pub["dif"] and rep[n]["IC95"] == pub["IC95"]
    assert all(control.values()), control
    out = {"idioma": idioma, "control_reproduce_publicado": control}
    for nombre, fs in (("E_y_V", filas), ("V", P["V"])):
        uni = {}
        for f in fs:
            uni[f["kk"]] = f
        x, y = [f[A1] for f in uni.values()], [f[A2] for f in uni.values()]
        out["pares_" + nombre] = {"n": len(x), "pearson": round(pearson(x, y), 4),
                                  "spearman": round(L.spearman(x, y), 4),
                                  "pct_valor_identico": round(100 * sum(a == b for a, b in zip(x, y)) / len(x), 2)}
    taus, iguales, n = [], 0, 0
    for k in ("E", "V"):
        for a in LST[k]["nodos"]:
            li = LST[k]["listas"][a]
            x, y = [f[A1] for f in li], [f[A2] for f in li]
            n += 1
            orden = lambda v: [sorted(set(v)).index(e) for e in v]
            iguales += orden(x) == orden(y)
            t = kendall(x, y)
            if t is not None:
                taus.append(t)
    out["listas_evaluables"] = {"n": n, "pct_mismo_orden": round(100 * iguales / n, 2),
                                "kendall_tau_medio": round(sum(taus) / len(taus), 4) if taus else None}
    out["incremental"] = {"X_contenido_sobre_X_max": dif_ic(r12, r1, LST),
                          "X_max_sobre_X_contenido": dif_ic(r12, r2, LST),
                          "X_max_y_X_contenido_sobre_piso": dif_ic(r12, piso, LST)}
    out["t_s"] = round(time.time() - t0, 1)
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


if __name__ == "__main__":
    idiomas = sys.argv[1:] or ["es", "en", "zh", "ja"]
    dest = os.path.join(AQUI, "resultados", "correlacion_X.json")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    todo = json.load(open(dest)) if os.path.exists(dest) else {}
    for idioma in idiomas:
        todo[idioma] = un_idioma(idioma)
        json.dump(todo, open(dest, "w"), ensure_ascii=False, indent=1)
