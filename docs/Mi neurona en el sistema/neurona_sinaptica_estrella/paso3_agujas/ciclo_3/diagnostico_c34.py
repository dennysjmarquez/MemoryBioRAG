"""Ciclo 3, diagnóstico de C3.4 (informativo): tiempo de las 8 agujas con rasgos precalculados, 11 repeticiones,
con y sin el recolector de basura de Python. Escribe resultados/diagnostico_c34.json."""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import sys, os, gc, time, random, json
sys.path.insert(0, ".")
import ciclo3 as C
tab = C._tabla("E")
L = C.L
arnes = {"800": C.leer3(os.path.join(L.TMP, "ciclo3_s7_n800", "D.db"))[0], "2400": C.leer3(os.path.join(L.TMP, "ciclo3_s7_n2400", "D.db"))[0]}
rec_ja = C.cargar("ja")[0]; rec_zh = C.cargar("zh")[0]
base = sorted(rec_ja)[:800]
pool = [(c, rec_ja[c]) for c in sorted(rec_ja)[800:]] + [(c, rec_zh[c]) for c in sorted(rec_zh)]
reales = {"800": {c: rec_ja[c] for c in base}}; reales["2400"] = {**reales["800"], **dict(pool[:1600])}
def medir(est, pt, gcoff, reps=11):
    ts = []
    for _ in range(reps):
        ras = C.Rasgos(est, tab)
        for a, b in pt: ras.f(a), ras.f(b)
        if gcoff: gc.collect(); gc.disable()
        t0 = time.perf_counter()
        for a, b in pt: ras.agujas(a, b)
        ts.append((time.perf_counter() - t0) / len(pt))
        gc.enable()
    return round(1e6 * sorted(ts)[reps // 2], 2)
out = {}
for nm, E, mismos in (("arnes", arnes, False), ("reales", reales, True)):
    for gcoff in (False, True):
        us = {}
        for k, est in E.items():
            g = random.Random(2711); cs = base if mismos else sorted(est)
            us[k] = medir(est, [tuple(g.sample(cs, 2)) for _ in range(3000)], gcoff)
        out["%s_gc_%s" % (nm, "off" if gcoff else "on")] = (us, round(us["2400"] / us["800"], 3))
json.dump(out, open("resultados/diagnostico_c34.json", "w"), indent=1)
print(json.dumps(out))
