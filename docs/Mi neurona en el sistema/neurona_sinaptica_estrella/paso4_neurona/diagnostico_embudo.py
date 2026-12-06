"""Paso 4, Fase 4A.1, diagnóstico informativo (sin puerta): embudo del examen J1, de pistas a preguntas.

Lee solo el examen congelado (`examen/examen_j1_<l>.json.gz`: pistas con su top ciego) y la base W en solo lectura
(canal 2 y campo `estado`). No usa documentos ni ninguna verdad; la partición no se mira.
Uso: python diagnostico_embudo.py es en zh ja   → resultados/embudo_j1.json
"""
import gzip
import json
import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import mundos as M  # noqa: E402

C = M.C


def embudo(idioma):
    ex = json.loads(gzip.open(os.path.join(AQUI, "examen", "examen_j1_%s.json.gz" % idioma)).read())
    ruta = M.ruta_W(idioma)
    assert M.P.sha(ruta) == ex["sha_base_W"]
    rec, _ar = C.leer3(ruta)
    regs = ex["pistas"]
    pares = {(a, g["x"]) for g in regs for a in g["top"][:5] if a != g["x"]}
    li = C.candidatos_sql(ruta, {a for a, _b in pares})
    lt = C.candidatos_sql(ruta, set(rec))
    activos = {c for c, x in rec.items() if x["estado"] == "activo"}
    en_lista = {(a, b) for a, b in pares if b in {v for v, _t, _p in li.get(a, [])[:C.K_C]}}
    return {
        "recuerdos_W": len(rec), "activos": len(activos),
        "B_con_pistas": len({g["x"] for g in regs}), "B_activos_con_pistas": len({g["x"] for g in regs} & activos),
        "pistas": len(regs), "pistas_por_nivel": dict(sorted(Counter(g["nivel"] for g in regs).items())),
        "pistas_B_en_top5": sum(g["x"] in g["top"][:5] for g in regs), "protocolo": ex["protocolo"],
        "largo_top": dict(sorted(Counter(len(g["top"]) for g in regs).items())),
        "pares_A_B_unicos": len(pares), "pares_con_B_activo": sum(b in activos for _a, b in pares),
        "pares_con_B_en_L_A": len(en_lista), "preguntas_congeladas": len(ex["preguntas"]),
        "canal2_raices_con_lista": len(lt),
        "canal2_largo_medio": round(sum(len(v) for v in lt.values()) / max(1, len(lt)), 2),
        "canal2_aristas_dirigidas": sum(len(v) for v in lt.values()),
        "prob_B_en_L_A_dado_par": round(len(en_lista) / max(1, len(pares)), 4)}


if __name__ == "__main__":
    out = {l: embudo(l) for l in sys.argv[1:]}
    f = os.path.join(M.RES, "embudo_j1.json")
    viejo = json.load(open(f)) if os.path.exists(f) else {}
    viejo.update(out)
    json.dump(viejo, open(f, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
