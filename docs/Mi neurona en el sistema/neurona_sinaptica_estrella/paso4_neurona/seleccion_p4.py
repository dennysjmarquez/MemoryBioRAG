"""Paso 4, Fase 4A.3 (PROTOCOLO_PASO4.md v1.3, §9): selección en Validación, una sola vez.

Uso:
  python seleccion_p4.py elegir        lee resultados/brazos/<l>/<brazo>_s<semilla>.json (8 × 3 × 4 = 96) y aplica la
                                       regla del §9 → resultados/seleccion_validacion.json (candado de intento único)
  python seleccion_p4.py seco          4A.1b: corre la misma regla sobre 96 corridas FALSAS (rangos sorteados) en
                                       /tmp; no lee nada real y no escribe en el repositorio

Regla (§9 y precisiones v1.3), con J1 de Validación (con máscara) y lo servido al final de cada corrida:
  δ_X(q, s) = RR@5(X, s, q) − RR@5(G0, s, q);  Δ_X(q) = media de las 3 semillas;
  estadístico conjunto = media sobre los 4 idiomas de la media de Δ_X(q) en el idioma;
  IC95: bootstrap por documento de B dentro de cada idioma (2000 remuestreos, semilla 2711), percentiles 2,5–97,5.
  X reemplaza a G0 si: (1) IC95 inferior conjunto > 0; (2) media de Δ_X ≥ 0 en cada idioma; (3) estadístico conjunto
  > 0 en cada semilla; (4) disparos de `memoriza` de X ≤ los de G0 (suma de idiomas y semillas).
  Varios: el de mayor Δ conjunto; empate dentro de 0,005 → menor H, y gradiente antes que ES.
  Semilla servida, por idioma: la del brazo elegido con MRR@5 de Validación más cercano a la mediana de sus 3
  semillas (empate: la menor). La Guardia no se mira.
"""
import json
import os
import random
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import simulacion_p4 as S  # noqa: E402

IDIOMAS = ("es", "en", "zh", "ja")
N_BOOT, SEMILLA_BOOT, EMPATE = 2000, 2711, 0.005
SALIDA = os.path.join(S.RES, "seleccion_validacion.json")


def rr(r):
    return [1.0 / x if x else 0.0 for x in r]


def cargar_corridas(base):
    C, huellas = {}, set()
    for l in IDIOMAS:
        for b in S.BRAZOS:
            for s in S.SEMILLAS:
                d = json.load(open(os.path.join(base, l, "%s_s%d.json" % (b, s))))
                assert (d["idioma"], d["brazo"], d["semilla"]) == (l, b, s)
                huellas.add(json.dumps(d["huellas_codigo"], sort_keys=True))
                C[(l, b, s)] = d
        ref = C[(l, "G0", S.SEMILLAS[0])]["validacion"]
        for b in S.BRAZOS:
            for s in S.SEMILLAS:
                v = C[(l, b, s)]["validacion"]
                assert v["preguntas"] == ref["preguntas"] and v["doc_B_huella"] == ref["doc_B_huella"]
                assert C[(l, b, s)]["sha_examen"] == C[(l, "G0", S.SEMILLAS[0])]["sha_examen"]
    assert len(huellas) == 1, "las 96 corridas no comparten el mismo código congelado"
    return C


def estadistico(por_idioma):
    return sum(sum(v) / len(v) for v in por_idioma.values()) / len(por_idioma)


def bootstrap(delta, docs):
    """delta, docs: {idioma: [por pregunta]}. Remuestreo de documentos de B dentro de cada idioma."""
    rng = random.Random(SEMILLA_BOOT)
    grupos = {}
    for l in delta:
        g = {}
        for x, d in zip(delta[l], docs[l]):
            g.setdefault(d, []).append(x)
        grupos[l] = [g[d] for d in sorted(g)]
    vals = []
    for _ in range(N_BOOT):
        medias = []
        for l in sorted(grupos):
            gs = grupos[l]
            m = [x for _ in gs for x in gs[rng.randrange(len(gs))]]
            medias.append(sum(m) / len(m))
        vals.append(sum(medias) / len(medias))
    vals.sort()
    return [vals[int(.025 * N_BOOT)], vals[int(.975 * N_BOOT) - 1]]


def elegir(C):
    docs = {l: C[(l, "G0", S.SEMILLAS[0])]["validacion"]["doc_B_huella"] for l in IDIOMAS}
    RR = {k: rr(d["validacion"]["rangos_servido"]) for k, d in C.items()}
    mrr = {"%s|%s|%d" % k: round(sum(v) / len(v), 6) for k, v in RR.items()}
    memoriza = {b: sum(C[(l, b, s)]["stats"]["memoriza"] for l in IDIOMAS for s in S.SEMILLAS) for b in S.BRAZOS}
    filas = {}
    for b in S.BRAZOS:
        if b == "G0":
            continue
        dq = {l: [sum(RR[(l, b, s)][i] - RR[(l, "G0", s)][i] for s in S.SEMILLAS) / len(S.SEMILLAS)
                  for i in range(len(docs[l]))] for l in IDIOMAS}
        por_sem = {s: estadistico({l: [RR[(l, b, s)][i] - RR[(l, "G0", s)][i] for i in range(len(docs[l]))]
                                   for l in IDIOMAS}) for s in S.SEMILLAS}
        conj = estadistico(dq)
        ic = bootstrap(dq, docs)
        por_idioma = {l: sum(v) / len(v) for l, v in dq.items()}
        crit = {"1_IC95_inferior_conjunto_>_0": ic[0] > 0,
                "2_Delta_>=_0_en_cada_idioma": all(v >= 0 for v in por_idioma.values()),
                "3_Delta_>_0_en_cada_semilla": all(v > 0 for v in por_sem.values()),
                "4_memoriza_X_<=_G0": memoriza[b] <= memoriza["G0"]}
        filas[b] = {"Delta_conjunto": round(conj, 6), "IC95": [round(x, 6) for x in ic],
                    "Delta_por_idioma": {l: round(v, 6) for l, v in por_idioma.items()},
                    "Delta_por_semilla": {str(s): round(v, 6) for s, v in por_sem.items()},
                    "memoriza": memoriza[b], "criterios": crit, "reemplaza_a_G0": all(crit.values())}
    aptos = [b for b in filas if filas[b]["reemplaza_a_G0"]]
    elegido = "G0"
    if aptos:
        mejor = max(filas[b]["Delta_conjunto"] for b in aptos)
        cerca = [b for b in aptos if mejor - filas[b]["Delta_conjunto"] <= EMPATE]
        elegido = sorted(cerca, key=lambda b: (int(b[1:]), b[0] != "G"))[0]
    servida = {}
    for l in IDIOMAS:
        ms = {s: sum(RR[(l, elegido, s)]) / len(RR[(l, elegido, s)]) for s in S.SEMILLAS}
        med = sorted(ms.values())[1]
        servida[l] = min(S.SEMILLAS, key=lambda s: (abs(ms[s] - med), s))
    # informativo: E_H frente a G_H, con los mismos estadísticos
    es_vs_g = {}
    for h in S.HS:
        g, e = "G%d" % h, "E%d" % h
        dq = {l: [sum(RR[(l, e, s)][i] - RR[(l, g, s)][i] for s in S.SEMILLAS) / len(S.SEMILLAS)
                  for i in range(len(docs[l]))] for l in IDIOMAS}
        es_vs_g["%s_menos_%s" % (e, g)] = {"Delta_conjunto": round(estadistico(dq), 6),
                                           "IC95": [round(x, 6) for x in bootstrap(dq, docs)]}
    return {"brazos_frente_a_G0": filas, "aptos": aptos, "elegido": elegido, "semilla_servida": servida,
            "memoriza_por_brazo": memoriza, "MRR5_validacion_servido": mrr, "ES_frente_a_G_informativo": es_vs_g,
            "preguntas_validacion": {l: len(docs[l]) for l in IDIOMAS}}


def resumen_operativo(C):
    """Conteos del ciclo por brazo e idioma (suma de semillas): sin ninguna métrica de la Guardia."""
    out = {}
    for (l, b, s), d in sorted(C.items()):
        o = out.setdefault(b, {}).setdefault(l, {})
        for k in ("ascensos", "retiros", "reinicios", "memoriza", "divergencias", "veto_campeon", "evaluadas",
                  "vacias", "juntando", "tranquilas"):
            o[k] = o.get(k, 0) + d["stats"][k]
        o["con_campeon_al_final"] = o.get("con_campeon_al_final", 0) + int(d["campeon"] is not None)
        o["margenes_servidos"] = o.get("margenes_servidos", []) + [d["margen"]]
        o["t_ronda_max_s"] = max(o.get("t_ronda_max_s", 0), d["t_ronda_evaluada_max_s"])
        o["t_total_s"] = round(o.get("t_total_s", 0) + d["t_total_s"], 1)
    return out


def cmd_elegir():
    S.candado(SALIDA)
    C = cargar_corridas(S.BRAZOS_DIR)
    out = {"protocolo": "PROTOCOLO_PASO4.md " + S.VERSION, "huellas_codigo_corridas":
           C[("es", "G0", S.SEMILLAS[0])]["huellas_codigo"],
           "huella_seleccion_p4.py": S.sha_archivo(os.path.abspath(__file__)),
           **elegir(C), "operativo": resumen_operativo(C)}
    tmp = SALIDA + ".tmp"
    json.dump(out, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, SALIDA)
    print("elegido:", out["elegido"], "semilla servida:", out["semilla_servida"], flush=True)


def cmd_seco():
    base = "/tmp/paso4/seco_seleccion"
    shutil.rmtree(base, ignore_errors=True)
    rng = random.Random(5)
    for l in IDIOMAS:
        os.makedirs(os.path.join(base, l))
        n = 60
        docs = ["d%d" % rng.randrange(15) for _ in range(n)]
        for b in S.BRAZOS:
            for s in S.SEMILLAS:
                d = {"idioma": l, "brazo": b, "semilla": s, "sha_examen": "x", "huellas_codigo": {"x": 1},
                     "stats": {k: rng.randrange(3) for k in ("ascensos", "retiros", "reinicios", "memoriza",
                                                             "divergencias", "veto_campeon", "evaluadas", "vacias",
                                                             "juntando", "tranquilas")},
                     "campeon": None, "margen": None, "t_ronda_evaluada_max_s": 0.1, "t_total_s": 1.0,
                     "validacion": {"preguntas": list(range(n)), "doc_B_huella": docs,
                                    "rangos_servido": [rng.randrange(6) for _ in range(n)]}}
                json.dump(d, open(os.path.join(base, l, "%s_s%d.json" % (b, s)), "w"))
    C = cargar_corridas(base)
    out = elegir(C)
    resumen_operativo(C)
    assert out["elegido"] in S.BRAZOS and set(out["semilla_servida"]) == set(IDIOMAS)
    shutil.rmtree(base)
    print(json.dumps({"seco": "OK", "corridas_falsas": len(C)}), flush=True)


if __name__ == "__main__":
    {"elegir": cmd_elegir, "seco": cmd_seco}[sys.argv[1]]()
