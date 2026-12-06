"""Ciclo 3b: desglose por tipo de arista de `final_zh2` (INFORMATIVO, posterior al intento único).

No mide nada nuevo ni reentrena. Relee en solo lectura la base que construyó `prueba_zh2.py final_zh2`
(/tmp/capa_V/final_zh2/zh/V.db), reconstruye las listas primaria y ampliada con las mismas funciones y los pesos
congelados, y ANTES de desglosar exige que el criterio reconstruido sea idéntico (JSON exacto) al guardado en
`resultados/final_g_zh2_zh.json`; si no coincide, aborta. Reutiliza `desglose_final.py` (Ciclo 3) sin modificarlo.

Uso:  python desglose_zh2.py   →  resultados/desglose_final_g_zh2.json
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.abspath(os.path.join(AQUI, "..")))
import prueba_zh2 as Z  # noqa: E402
import desglose_final as DF  # noqa: E402

P, C = Z.P, Z.C


def main():
    assert not Z.SECO or os.environ.get("CICLO3_SECO"), "modo inconsistente"
    guardado = json.load(open(Z.DEST))
    ruta = os.path.join(Z.TMP_FINAL, Z.IDIOMA, "V.db")
    info = json.load(open(ruta + ".info.json"))
    assert all(info.get(k) == v for k, v in guardado["huellas"].items()), "base ≠ la del intento"
    pz = json.load(open(P.PESOS))["modelo"]
    assert P.sha(P.PESOS) == Z.SELLADOS["pesos_congelados_ciclo3.json"]
    gz = json.load(open(Z.CORPUS_ZH2))
    doc_S = {r["rid"]: r["doc"] for r in gz}
    doc_EV = {r["rid"]: r["doc"] for r in P.CORPUS_ORIGINAL(Z.IDIOMA)}
    parte = {cl: ({"part": "S", "doc": doc_S[rid]} if rid in doc_S else {"part": "EV", "doc": doc_EV[rid]})
             for rid, cl in info["claves"].items()}
    for p in parte.values():
        p["idioma"] = Z.IDIOMA
    rec, _ar = C.leer3(ruta)
    base = {Z.IDIOMA: (ruta, rec, parte)}
    tab = C._tabla("EV")
    Dp, trp = P.datos(base, tab, {"S"}, {"S"})
    Da, tra = P.datos(base, tab, {"S"}, {"S", "EV"})
    fp, fa = P.evaluar_listas(Dp, pz), P.evaluar_listas(Da, pz)
    rp = {"truncadas_K_C": trp, **P.criterio(fp)}
    ra = {"truncadas_K_C": tra, **P.criterio(fa)}
    iguales = (json.dumps(rp, sort_keys=True) == json.dumps(guardado["primaria_G_zh2"], sort_keys=True)
               and json.dumps(ra, sort_keys=True) == json.dumps(guardado["ampliada_E_V_G_zh2"], sort_keys=True)
               and fp == guardado["nodos_primaria"] and fa == guardado["nodos_ampliada"])
    assert iguales, "la reconstrucción no reproduce el intento guardado; no se desglosa"
    ev_p = DF.evaluables(ruta, parte, {"S"}, {"S"})
    ev_a = DF.evaluables(ruta, parte, {"S"}, {"S", "EV"})
    assert ev_p["evaluables"] == len(fp) and ev_a["evaluables"] == len(fa)
    out = {Z.IDIOMA: {"reproduce_intento_guardado": True, "listas_primaria": ev_p, "listas_ampliada": ev_a,
                      "primaria": {"por_tipo_del_verdadero": DF.por_tipo_del_verdadero(fp), **DF.composicion(Dp, pz)},
                      "ampliada": {"por_tipo_del_verdadero": DF.por_tipo_del_verdadero(fa), **DF.composicion(Da, pz)}}}
    dest = os.path.join(os.path.dirname(Z.DEST), "desglose_final_g_zh2.json")
    json.dump(out, open(dest, "w"), ensure_ascii=False, indent=1)
    print("zh2 desglose OK", json.dumps({"listas_primaria": ev_p}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
