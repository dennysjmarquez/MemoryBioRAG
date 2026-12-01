"""Ciclo 3: verifica que el piso de ciclo3.py (candidatos_sql + mostrados) da EXACTAMENTE la salida de
core.memory.synapses.obtener_asociaciones_enriquecidas (solo lectura) en cada raíz de las 4 bases E∪V,
empates incluidos. Escribe resultados/verificacion_piso_vs_core.json."""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import sys, sqlite3, types, json
sys.path.insert(0, "."); sys.path.insert(0, os.path.abspath(os.path.join("..", "..", "..", "..", "..")))
import ciclo3 as C, inspect
from core.memory import synapses as S
f = getattr(S, "obtener_asociaciones_enriquecidas", None)
if f is None:
    for n, o in inspect.getmembers(S):
        if inspect.isclass(o) and hasattr(o, "obtener_asociaciones_enriquecidas"):
            f = o.obtener_asociaciones_enriquecidas; break
out = {}
for idioma in C.V.IDIOMAS:
    rec, ar, parte, h = C.cargar(idioma)
    ruta = C.ruta_base(idioma)
    con = sqlite3.connect("file:%s?mode=ro" % ruta, uri=True)
    yo = types.SimpleNamespace(cursor=con.cursor())
    li = C.candidatos_sql(ruta, set(rec))
    ig = dist = 0
    for raiz in sorted(rec):
        real = [(a["concepto"], a["tipo_sinapsis"]) for a in f(yo, [raiz])[raiz]]
        cand = li.get(raiz, [])
        mio = [(cand[i][0], cand[i][1]) for i in C.mostrados(list(range(len(cand))), [t for _v, t, _p in cand], False)]
        if real == mio: ig += 1
        else: dist += 1
    out[idioma] = {"raices": len(rec), "identicas_a_core": ig, "distintas": dist}
    print(idioma, out[idioma], flush=True)
json.dump(out, open("resultados/verificacion_piso_vs_core.json", "w"), indent=1)
