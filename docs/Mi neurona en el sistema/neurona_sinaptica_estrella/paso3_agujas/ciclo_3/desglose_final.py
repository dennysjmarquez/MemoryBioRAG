"""Ciclo 3, paso 6: desglose por tipo de arista de la prueba final (INFORMATIVO, posterior al intento único).

No mide nada nuevo ni reentrena: relee las bases finales ya construidas por `prueba_final.py final`
(/tmp/capa_V/final_ciclo3/<l>/V.db, en solo lectura), reconstruye las listas primaria y ampliada con las mismas
funciones de `prueba_final.py` y los pesos congelados, y ANTES de desglosar exige que el criterio reconstruido sea
idéntico (JSON exacto) al guardado en `resultados/final_g_nueva_<l>.json`. Si no coincide, aborta.
`final` solo guarda el desglose por tipo de la lista primaria; este script añade el de la ampliada y la composición
del top-5 por tipo de arista (piso frente a modelo).

Uso:  python desglose_final.py   →  resultados/desglose_final_g_nueva.json
"""
import json
import os
import sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import prueba_final as P  # noqa: E402

C, V = P.C, P.V


def por_tipo_del_verdadero(filas):
    g = defaultdict(list)
    for f in filas:
        g[f["tipo_verdadero"]].append(f)
    out = {}
    for t, fs in sorted(g.items()):
        n = len(fs)
        m = lambda lado, k: round(sum(f[lado][k] for f in fs) / n, 6)
        out[t] = {"nodos": n, "MRR5_piso": m("piso", 0), "MRR5_modelo": m("modelo", 0),
                  "dif_MRR5": round(m("modelo", 0) - m("piso", 0), 6),
                  "Recall5_piso": m("piso", 1), "Recall5_modelo": m("modelo", 1),
                  "nDCG5_piso": m("piso", 2), "nDCG5_modelo": m("modelo", 2)}
    return out


def composicion(D, pz):
    """Candidatos y positivos por tipo de arista, y lo que cada orden muestra en el top-5 (con manuales primero)."""
    mod = P.modelo_de(pz)
    cand, top = defaultdict(lambda: [0, 0]), {"piso": defaultdict(lambda: [0, 0]), "modelo": defaultdict(lambda: [0, 0])}
    for i, n in enumerate(D.nodos):
        tipos = [t for _v, t, _p in n["cand"]]
        for t, y in zip(tipos, n["y"]):
            cand[t][0] += 1
            cand[t][1] += y
        Xn = D.X[D.off[i]:D.off[i] + len(n["y"])]
        for lado, orden in (("piso", list(range(len(n["y"])))), ("modelo", C.ordenar(mod, Xn, pz["eps"]))):
            for j in C.mostrados(orden, tipos, lado == "modelo"):
                top[lado][tipos[j]][0] += 1
                top[lado][tipos[j]][1] += n["y"][j]
    fmt = lambda d: {t: {"n": a, "positivos": b, "precision": round(b / a, 4) if a else None}
                     for t, (a, b) in sorted(d.items())}
    return {"candidatos": fmt(cand), "top5_piso": fmt(top["piso"]), "top5_modelo": fmt(top["modelo"])}


def evaluables(ruta, parte, raiz_parts, vecino_parts):
    """Por qué una lista no es evaluable (mismo filtro que `prueba_final.nodos_lista`): raíces sin vecinos de la
    partición, solo negativos (ningún vecino del mismo documento) o solo positivos."""
    raices = {c for c, p in parte.items() if p["part"] in raiz_parts}
    li = C.candidatos_sql(ruta, raices)
    out = {"raices": len(raices), "listas_canal2": len(li), "sin_vecinos_de_la_particion": 0, "solo_negativos": 0,
           "solo_positivos": 0, "evaluables": 0}
    for raiz in li:
        cand = [x for x in li[raiz] if parte[x[0]]["part"] in vecino_parts][:C.K_C]
        y = [int(parte[v]["doc"] == parte[raiz]["doc"]) for v, _t, _p in cand]
        k = ("sin_vecinos_de_la_particion" if not y else "solo_negativos" if not any(y)
             else "solo_positivos" if all(y) else "evaluables")
        out[k] += 1
    out["raices_sin_lista"] = out["raices"] - out["listas_canal2"]
    return out


def main():
    pz = json.load(open(P.PESOS))["modelo"]
    tab = C._tabla("EV")
    out = {}
    for idioma in V.IDIOMAS:
        guardado = json.load(open(os.path.join(P.RES_FINAL, "final_g_nueva_%s.json" % idioma)))
        ruta = os.path.join(P.TMP_FINAL, idioma, "V.db")
        info = json.load(open(ruta + ".info.json"))
        assert all(info.get(k) == v for k, v in guardado["huellas"].items()), "base ≠ la del intento"
        rec, _ar = C.leer3(ruta)
        docs = {r["rid"]: (r["doc"], "S" if r["part"] == "S" else "EV") for r in P.corpus_final(idioma, "final")}
        parte = {cl: {"part": docs[rid][1], "doc": docs[rid][0], "idioma": idioma} for rid, cl in info["claves"].items()}
        base = {idioma: (ruta, rec, parte)}
        Dp, trp = P.datos(base, tab, {"S"}, {"S"})
        Da, tra = P.datos(base, tab, {"S"}, {"S", "EV"})
        fp, fa = P.evaluar_listas(Dp, pz), P.evaluar_listas(Da, pz)
        rp = {"truncadas_K_C": trp, **P.criterio(fp)}
        ra = {"truncadas_K_C": tra, **P.criterio(fa)}
        iguales = (json.dumps(rp, sort_keys=True) == json.dumps(guardado["primaria_G_nueva"], sort_keys=True)
                   and json.dumps(ra, sort_keys=True) == json.dumps(guardado["ampliada_E_V_G_nueva"], sort_keys=True)
                   and fp == guardado["nodos_primaria"])
        assert iguales, "%s: la reconstrucción no reproduce el intento guardado; no se desglosa" % idioma
        ev_p, ev_a = evaluables(ruta, parte, {"S"}, {"S"}), evaluables(ruta, parte, {"S"}, {"S", "EV"})
        assert ev_p["evaluables"] == len(fp) and ev_a["evaluables"] == len(fa)
        out[idioma] = {"reproduce_intento_guardado": True, "listas_primaria": ev_p, "listas_ampliada": ev_a,
                       "primaria": {"por_tipo_del_verdadero": por_tipo_del_verdadero(fp), **composicion(Dp, pz)},
                       "ampliada": {"por_tipo_del_verdadero": por_tipo_del_verdadero(fa), **composicion(Da, pz)}}
        print(idioma, "desglose OK", flush=True)
    json.dump(out, open(os.path.join(P.RES_FINAL, "desglose_final_g_nueva.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
