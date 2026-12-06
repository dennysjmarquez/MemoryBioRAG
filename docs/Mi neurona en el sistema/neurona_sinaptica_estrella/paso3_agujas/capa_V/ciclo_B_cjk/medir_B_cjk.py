"""Ciclo B en CJK (PROTOCOLO_B_CJK.md, fijado en e341830 antes de medir).

Reconstruye la base del escritor ciego en un directorio aparte (mismas huellas que resultados/v_ciego_{idioma}.json),
comprueba los controles y mide las agujas B con el criterio nuevo para bridges CJK. No modifica laboratorio_capa_V.py
ni laboratorio_capa_L.py: sustituye `Agujas._b` solo dentro de este proceso.

Uso:  python ciclo_B_cjk/medir_B_cjk.py zh      → ciclo_B_cjk/resultados/b_cjk_zh.json
"""
import json
import os
import re
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPA_V = os.path.dirname(AQUI)
sys.path.insert(0, CAPA_V)
import laboratorio_capa_V as V  # noqa: E402

L = V.L
CJK = re.compile(r"^[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+$")
MIN_BIGRAMAS, MIN_FRACCION = 3, 0.25          # fijados en PROTOCOLO_B_CJK.md §3
B = ("B_flag", "B_weight", "B_angulos")
_b_original = L.Agujas._b


def es_bridge_cjk(ub):
    return bool(ub) and sum(1 for u in ub if CJK.match(u)) >= len(ub) / 2


def _b_cjk(self, fa, fb):
    hits = []
    for ub, ang, w in fb["bridges"]:
        if not ub:
            continue
        comp = len(ub & (fa["u_todo"] | fa["u_bridges"]))
        if es_bridge_cjk(ub):
            toca = comp >= MIN_BIGRAMAS and comp / len(ub) >= MIN_FRACCION
        else:
            toca = comp / len(ub) >= 0.5            # criterio original, sin cambios
        if toca:
            hits.append((ang, w))
    return hits


def resumen(an):
    out = {}
    for k, v in an["combinaciones"].items():
        c = v.get("cruzado", {})
        out["comb:" + k] = {"dif": c.get("dif"), "IC95": c.get("IC95"), "cumple": c.get("cumple")}
    for k, v in an["agujas"].items():
        c = v.get("C3.5", {}).get("cruzado", {})
        out[k] = {"dif": c.get("dif"), "IC95": c.get("IC95"), "cumple": c.get("cumple"),
                  "AUC": v.get("C3.3", {}).get("AUC"), "AUC_duros": v.get("C3.3_duros", {}).get("AUC")}
    return out


def tasa_flag(med, info, c):
    """Fracción de pares V (los del canal 2 en V) con B_flag = 1: se recalcula con el criterio vigente."""
    clave = info["claves"]
    v = {clave[r["rid"]] for r in c if r["rid"] in clave and r["part"] == "V"}
    ag = L.Agujas(med, {}, {})
    pares = {frozenset((o, d)) for o, d, _t, _p in med["aristas"] if o != d and o in v and d in v}
    pares = [tuple(sorted(p)) for p in pares]
    if not pares:
        return None
    return round(sum(ag.valores(a, b, "locales")["B_flag"] for a, b in pares) / len(pares), 4)


def main(idioma):
    t0 = time.time()
    ref = json.load(open(os.path.join(V.RES, "v_ciego_%s.json" % idioma)))
    d = os.path.join(V.TMP, "ciclo_B", idioma)
    os.makedirs(d, exist_ok=True)
    ruta = os.path.join(d, "V.db")
    ok, _inf = V.validar(idioma)
    assert ok, "el archivo ciego no pasa validar"
    huellas = V.huellas_actuales(idioma, "ciego")
    assert huellas == ref["huellas"], "huellas distintas de v_ciego_%s.json: %s vs %s" % (idioma, huellas,
                                                                                         ref["huellas"])
    if not os.path.exists(ruta + ".info.json"):
        V._run(["construir", idioma, "ciego", ruta, ruta + ".info.json"], {"CAPA_V_HUELLAS": json.dumps(huellas)})
    info = json.load(open(ruta + ".info.json"))
    assert all(info.get(k) == huellas[k] for k in huellas)
    vb = V.verificar_base(ruta, idioma, "ciego", info["claves"])
    assert vb["ok"], vb
    c = V.corpus(idioma)
    cj = os.path.join(d, "conceptos.json")
    json.dump([info["claves"][r["rid"]] for r in c if r["part"] != "G" and r["rid"] in info["claves"]], open(cj, "w"))
    sal = ruta + ".med.json"
    if not os.path.exists(sal):
        V._run(["medir", ruta, cj, sal], L.ENV_MEDIR)
    med = json.load(open(sal))

    # control 1: reproducción con el criterio original
    L.Agujas._b = _b_original
    an0 = V.analizar(idioma, "ciego", c, med, info)
    r0, rref = resumen(an0), resumen(ref)
    reproduce = {k: r0[k] == rref[k] for k in rref}
    tasa0 = tasa_flag(med, info, c)
    # criterio nuevo
    L.Agujas._b = _b_cjk
    an1 = V.analizar(idioma, "ciego", c, med, info)
    r1 = resumen(an1)
    tasa1 = tasa_flag(med, info, c)
    L.Agujas._b = _b_original
    aislado = {k: r1[k] == r0[k] for k in r0 if k not in B and k != "comb:12_limpias" and k != "comb:12_limpias+R"}
    # control 3: ningún bridge de es es CJK
    es = [json.loads(x) for x in open(V.ruta_ciego("es"), encoding="utf-8")]
    cjk_es = sum(1 for x in es for b in x["bridges"] if es_bridge_cjk(L.U(L._nk(b["text"]))))
    exito = {k: bool(r1[k]["cumple"]) and (r1[k]["AUC"] or 0) >= 0.60 for k in B}
    rho = {k: an1["agujas"][k].get("C3.7_rho") for k in B}
    out = {"idioma": idioma, "protocolo": "PROTOCOLO_B_CJK.md (e341830)",
           "criterio": {"min_bigramas": MIN_BIGRAMAS, "min_fraccion": MIN_FRACCION},
           "huellas": huellas, "verificacion_base": vb,
           "control_1_reproduce_v_ciego": {"todas": all(reproduce.values()), "por_aguja": reproduce},
           "control_2_aislamiento": {"todas": all(aislado.values()), "por_aguja": aislado},
           "control_3_bridges_cjk_en_es": cjk_es,
           "original": {k: r0[k] for k in B}, "nuevo": {k: r1[k] for k in B},
           "combinaciones": {k: {"original": r0[k], "nuevo": r1[k]} for k in r0 if k.startswith("comb:")},
           "C3.7_nuevo": rho, "tasa_B_flag_pares_V": {"original": tasa0, "nuevo": tasa1},
           "exito_por_aguja": exito, "potencia": an1.get("potencia"), "t_s": round(time.time() - t0, 1)}
    os.makedirs(os.path.join(AQUI, "resultados"), exist_ok=True)
    final = os.path.join(AQUI, "resultados", "b_cjk_%s.json" % idioma)
    json.dump(out, open(final, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("control_1_reproduce_v_ciego", "control_2_aislamiento",
                                          "control_3_bridges_cjk_en_es", "original", "nuevo",
                                          "tasa_B_flag_pares_V", "exito_por_aguja")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "zh")
