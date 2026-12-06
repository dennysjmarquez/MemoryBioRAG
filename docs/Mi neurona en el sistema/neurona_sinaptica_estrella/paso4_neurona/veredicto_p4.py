"""Paso 4, Fase 4A.4 (PROTOCOLO_PASO4.md v1.3, §4, §10.3, §12): veredicto único. Se congela en 4A.2 y SOLO se ejecuta
con luz verde aparte del auditor.

Uso:
  python veredicto_p4.py examen_D <idioma>   examen J1 v1.2 generado en D.db con el generador congelado
                                             (`examen_j1.py`: df sobre todo D, solo B activos, 6 noches, búsqueda
                                             ciega del Paso 2b) → examen/examen_j1_D_<l>.json.gz +
                                             resultados/puertas_D_<l>.json (sin puerta propia; candado)
  python veredicto_p4.py veredicto           A1–A9 en los 4 idiomas, una sola vez → resultados/veredicto_4A4.json
                                             (candado: se niega si ya existe en disco o en git)
  python veredicto_p4.py seco <idioma>       4A.1b: todo el recorrido con el idioma recortado y VERDADES FALSAS
                                             (documentos y respuestas sorteados); escribe solo en /tmp; no imprime
                                             ninguna métrica

Criterios (§12, v1.3), con M_W = lo servido por el brazo elegido en §9 y su semilla servida:
  A1  Guardia J1 (todas sus preguntas): Δ MRR@5 (servido − ancla), IC95 inferior > 0 (bootstrap por documento de B).
  A2  Δ MRR@5 (servido − piso) IC95 inferior > 0 en Guardia J1 y en J2.
  A3  J2: Δ MRR@5 (servido − ancla) media ≥ 0 e IC95 inferior > −0,02; también J2-G si ≥ 30 nodos y ≥ 10 documentos.
  A4  memorias finales: (a) 0 pérdidas de R@1 y 0 salidas del top-5 en Guardia frente al ancla; (c) por categoría
      servido ≥ ancla en (Σ R@1, Σ RR@5, Σ R@5) sobre Estudio ∪ Guardia. Informativo: (a) en toda la Guardia J1.
  A5  lo servido con ε = 0 sobre las memorias finales: brecha − brecha0 ≤ 0,05.
  A6  I-func y C3.2 = 100 % (resultados sellados de 4A.1: c31_c32_p4.json y c32_real_p4.json).
  A7  J2(D) (nodos de D con documento de Guardia): Δ(M_W − ancla) media ≥ 0 e IC95 inf. > −0,02; Δ(M_W − M_D) IC95
      inf. > −0,02. Diagnósticos sobre todas las L_A(D) con ≥ 2 candidatos: % top-5 idéntico, % top-1, Spearman.
  A8  ≤ 3 s por ronda con memoria llena sintética (1200 + 300, semilla 2711).
  A9  ≥ 30 preguntas/nodos y ≥ 10 documentos en Guardia J1, J2 y J2(D).
"""
import gzip
import json
import os
import random
import shutil
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import simulacion_p4 as S  # noqa: E402

XJ, M, P, C, np = S.XJ, S.M, S.P, S.C, S.np
IDIOMAS = ("es", "en", "zh", "ja")
N_BOOT, SEMILLA_BOOT = 2000, 2711
TOL_A3 = TOL_A7 = -0.02
POT_NODOS, POT_DOCS = 30, 10
SALIDA = os.path.join(S.RES, "veredicto_4A4.json")
SELECCION = os.path.join(S.RES, "seleccion_validacion.json")


def ruta_examen_D(idioma, base=None):
    return os.path.join(base or os.path.join(AQUI, "examen"), "examen_j1_D_%s.json.gz" % idioma)


def ruta_puertas_D(idioma, base=None):
    return os.path.join(base or S.RES, "puertas_D_%s.json" % idioma)


# ================================================================== examen J1 en D (§10.3)
def generar_examen_D(idioma, base_examen=None, base_res=None, n_B=None):
    t0 = time.time()
    rep = json.load(open(os.path.join(S.RES, "mundo_D_%s.json" % idioma)))
    ruta = M.ruta_D(idioma)
    assert P.sha(ruta) == rep["sha_base"], "la base D no es la verificada por mundos.py"
    rec, _ar = C.leer3(ruta)
    _r, _a, parte, _h = C.cargar(idioma)
    assert set(parte) == set(rec)
    parte_de = {c: XJ.h_doc(idioma, p["doc"]) for c, p in parte.items()}
    df = XJ.df_W(rec)                                         # df sobre todo D (activos y dormidos)
    activos = sorted(c for c, x in rec.items() if x["estado"] == "activo")
    if n_B is not None:                                       # solo en seco
        activos = activos[:n_B]
    todas = []
    for B in activos:
        todas += XJ.pistas_de(B, rec[B]["contenido"], df)[0]
    d = os.path.join(M.TMP4, "examen_D" if n_B is None else "examen_D_seco", idioma)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    regs, limp = XJ.buscar(ruta, todas, d, "pistas", XJ.TRABAJOS)
    Qs, cuenta = XJ.preguntas(regs, ruta, parte_de, idioma)
    vol = {pt: {"preguntas": sum(q["parte"] == pt for q in Qs),
                "documentos": len({parte[q["B"]]["doc"] for q in Qs if q["parte"] == pt})}
           for pt in ("estudio", "validacion", "guardia")}
    ex = {"idioma": idioma, "mundo": "D", "protocolo": "PROTOCOLO_PASO4.md " + S.VERSION,
          "sha_base_D": rep["sha_base"], "constantes": {"DF_MAX": XJ.DF_MAX, "SUENOS": XJ.SUENOS,
                                                         "NIVELES": XJ.NIVELES, "TOP_CIEGO": XJ.TOP_CIEGO,
                                                         "K_C": XJ.K_C, "B": "solo activos"},
          "pistas": [{k: g[k] for k in ("x", "s", "nivel", "pista", "unidades", "top")} for g in regs],
          "preguntas": [{k: q[k] for k in ("A", "B", "parte", "pistas", "d", "rescate", "tipo_AB", "categoria",
                                          "A_otra_particion", "cand")} for q in Qs]}
    re = ruta_examen_D(idioma, base_examen)
    os.makedirs(os.path.dirname(re), exist_ok=True)
    with gzip.GzipFile(re, "wb", mtime=0) as fz:
        fz.write(json.dumps(ex, ensure_ascii=False, sort_keys=True).encode())
    out = {"idioma": idioma, "mundo": "D", "examen": os.path.basename(re), "sha_examen": P.sha(re),
           "sha_base_D": rep["sha_base"], "huella_veredicto_p4.py": S.sha_archivo(os.path.abspath(__file__)),
           "huella_examen_j1.py": S.sha_archivo(os.path.join(AQUI, "examen_j1.py")),
           "recuerdos_D": len(rec), "B_activos": len(activos), "pistas": len(todas), "conteos_preguntas": cuenta,
           "volumen": vol, "limpieza": {"copia_ciega_fin": [x["vista_fin"] for x in limp],
                                        "sha_D_sin_cambio": all(x["sha_antes"] == x["sha_despues"] == rep["sha_base"]
                                                                for x in limp) and P.sha(ruta) == rep["sha_base"]},
           "t_s": round(time.time() - t0, 1)}
    json.dump(out, open(ruta_puertas_D(idioma, base_res), "w"), ensure_ascii=False, indent=1)
    return out


def cmd_examen_D(idioma):
    for r in (ruta_examen_D(idioma), ruta_puertas_D(idioma)):
        S.candado(r)
    out = generar_examen_D(idioma)
    print("examen D", idioma, json.dumps(out["volumen"]), flush=True)


# ================================================================== utilidades
def boot_ic(vals, grupos, semilla=SEMILLA_BOOT):
    """IC95 de la media por bootstrap de grupos (documentos)."""
    g = {}
    for v, k in zip(vals, grupos):
        g.setdefault(k, []).append(v)
    gs = [g[k] for k in sorted(g)]
    rng = random.Random(semilla)
    out = []
    for _ in range(N_BOOT):
        m = [x for _ in gs for x in gs[rng.randrange(len(gs))]]
        out.append(sum(m) / len(m))
    out.sort()
    return [round(out[int(.025 * N_BOOT)], 6), round(out[int(.975 * N_BOOT) - 1], 6)]


def media(v):
    return round(sum(v) / len(v), 6) if v else None


def rr_de(r):
    return [1.0 / x if x else 0.0 for x in r]


def rankdata(x):
    o = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    xs = np.asarray(x)[o]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        r[o[i:j + 1]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = rankdata(a), rankdata(b)
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


class Listas:
    """Listas L_A completas (réplica del canal 2, primeros K_c) con rasgos SIN máscara, en orden del ancla."""

    def __init__(self, D, raices):
        li = C.candidatos_sql(D.ruta, set(raices))
        self.nodos = []
        for A in sorted(li):
            cand = li[A][:XJ.K_C]
            if len(cand) < 2:
                continue
            X = C.phi({"A": A, "cand": cand}, D.ras, list(P.COLS))
            F = np.array([XJ.indicadores(D.rec, A, v) for v, _t, _p in cand], float)
            z = (X - D.mu) / D.sd
            sA = z @ D.w
            perm = np.argsort(-sA, kind="stable")
            k = len(cand)
            self.nodos.append({"A": A, "cand": [c[0] for c in cand], "tipos": [c[1] for c in cand], "perm": perm,
                               "U": np.hstack([z, F])[perm], "sA": sA[perm],
                               "bono": D.sigma * (k - np.arange(k)), "doc_A": D.doc[A],
                               "y": [int(D.doc[v] == D.doc[A]) for v, _t, _p in cand]})

    @staticmethod
    def orden(n, th, eps):
        """Orden servido en índices de la lista original (empates: orden del ancla)."""
        if th is None:
            return list(n["perm"])
        t = n["sA"] + S.correccion(th, n["U"]) + eps * n["bono"]
        return list(n["perm"][np.argsort(-t, kind="stable")])

    @staticmethod
    def total(n, th, eps):
        return n["sA"] + (S.correccion(th, n["U"]) + eps * n["bono"] if th is not None else 0.0)


def j2(L, th, eps, filtro):
    """MRR@5 de J2 (ciclo3.metricas) para lo servido, el ancla y el piso, en los nodos evaluables que pasan `filtro`."""
    fs = []
    for n in L.nodos:
        if not filtro(n) or not (any(n["y"]) and not all(n["y"])):
            continue
        fs.append({"A": n["A"], "doc": n["doc_A"],
                   "srv": C.metricas(Listas.orden(n, th, eps), n["tipos"], n["y"], True)[0],
                   "anc": C.metricas(list(n["perm"]), n["tipos"], n["y"], True)[0],
                   "piso": C.metricas(list(range(len(n["y"]))), n["tipos"], n["y"], False)[0]})
    return fs


# ================================================================== veredicto de un idioma
def veredicto_idioma(idioma, DW, corrida, corrida_G0, DD, seco=False):
    th_W, eps_W = S.de_lista(corrida["campeon"]), corrida["margen"] or 0.0
    out = {"idioma": idioma, "brazo": corrida["brazo"], "semilla": corrida["semilla"],
           "campeon_W": th_W is not None, "margen_W": corrida["margen"]}
    # --- Guardia J1 (todas sus preguntas): A1, A2-J1, A9-J1
    ids_g = [q["i"] for q in DW.Q if q["parte"] == "guardia"]
    docs_g = [DW.Q[i]["doc_B"] for i in ids_g]
    rr_s = rr_de(S.servido_rangos(DW, ids_g, th_W, eps_W))
    rr_a = rr_de([DW.Q[i]["r_ancla"] for i in ids_g])
    rr_p = rr_de([DW.Q[i]["r_piso"] for i in ids_g])
    th_G0 = S.de_lista(corrida_G0["campeon"])
    rr_g0 = rr_de(S.servido_rangos(DW, ids_g, th_G0, corrida_G0["margen"] or 0.0))
    d_sa = [a - b for a, b in zip(rr_s, rr_a)]
    d_sp = [a - b for a, b in zip(rr_s, rr_p)]
    out["guardia_J1"] = {"preguntas": len(ids_g), "documentos": len(set(docs_g)),
                         "MRR5": {"servido": media(rr_s), "ancla": media(rr_a), "piso": media(rr_p), "G0": media(rr_g0)},
                         "servido_menos_ancla": {"media": media(d_sa), "IC95": boot_ic(d_sa, docs_g)},
                         "servido_menos_piso": {"media": media(d_sp), "IC95": boot_ic(d_sp, docs_g)}}
    # --- A4 y A5 sobre las memorias finales (las de la última calibración)
    est, gua = corrida["memoria_final"]["estudio"], corrida["memoria_final"]["guardia"]
    pl = DW.plano(est + gua)
    n_est = len(est)
    r_mano = S.rangos(pl, None)
    r_srv = S.rangos(pl, th_W, eps_W) if th_W is not None else r_mano
    a_m, a_s = r_mano == 1, r_srv == 1
    pierde_g = int((a_m & ~a_s)[n_est:].sum())
    sale5_g = int(((r_mano >= 1) & ~(r_srv >= 1))[n_est:].sum())
    cat_ok = S.cumple_piso(S.por_cat(pl, r_srv), S.por_cat(pl, r_mano))
    r_g_all = S.servido_rangos(DW, ids_g, th_W, eps_W)
    ra_all = np.array([DW.Q[i]["r_ancla"] for i in ids_g])
    out["A4"] = {"memoria_guardia_perdidas_R1": pierde_g, "memoria_guardia_salidas_top5": sale5_g,
                 "categorias_servido_>=_ancla_estudio_y_guardia": cat_ok,
                 "info_toda_la_guardia": {"perdidas_R1": int(((ra_all == 1) & (r_g_all != 1)).sum()),
                                          "salidas_top5": int(((ra_all >= 1) & (r_g_all == 0)).sum())},
                 "cumple": pierde_g == 0 and sale5_g == 0 and cat_ok}
    if th_W is not None:
        a_r = S.rangos(pl, th_W) == 1
        dif = float((a_r[:n_est].mean() - a_r[n_est:].mean()) - (a_m[:n_est].mean() - a_m[n_est:].mean()))
    else:
        dif = 0.0
    out["A5"] = {"brecha_menos_brecha0": round(dif, 6), "reinicios": corrida["stats"]["reinicios"],
                 "memoriza": corrida["stats"]["memoriza"], "cumple": dif <= S.UMBRAL_MEMORIZA}
    # --- J2 en W (nodos con documento de Guardia): A2-J2, A3
    raices_g = [c for c in DW.rec if XJ.h_doc(idioma, DW.doc[c]) == 0]
    LW = Listas(DW, raices_g)
    f_todo = j2(LW, th_W, eps_W, lambda n: True)
    f_G = [f for f in f_todo if DW.origen[f["A"]] in ("GN", "GZH2")]

    def bloque(fs):
        if not fs:
            return {"nodos": 0}
        dsa = [f["srv"] - f["anc"] for f in fs]
        dsp = [f["srv"] - f["piso"] for f in fs]
        g = [f["doc"] for f in fs]
        return {"nodos": len(fs), "documentos": len(set(g)),
                "MRR5": {"servido": media([f["srv"] for f in fs]), "ancla": media([f["anc"] for f in fs]),
                         "piso": media([f["piso"] for f in fs])},
                "servido_menos_ancla": {"media": media(dsa), "IC95": boot_ic(dsa, g)},
                "servido_menos_piso": {"media": media(dsp), "IC95": boot_ic(dsp, g)}}
    out["J2"], out["J2_G"] = bloque(f_todo), bloque(f_G)
    # --- A7: M_D sobre el examen J1 de D, las mismas listas L_A(D)
    st_D, _log_D, t_D = S.simular(DD, corrida["brazo"], corrida["semilla"])
    th_D, eps_D = (st_D.campeon, st_D.margen) if st_D.campeon is not None else (None, 0.0)
    LD = Listas(DD, list(DD.rec))
    top5 = top1 = 0
    rhos, constantes = [], 0
    for n in LD.nodos:
        oW, oD = Listas.orden(n, th_W, eps_W), Listas.orden(n, th_D, eps_D)
        mW, mD = C.mostrados(oW, n["tipos"], True), C.mostrados(oD, n["tipos"], True)
        top5 += mW == mD
        top1 += mW[:1] == mD[:1]
        rho = spearman(Listas.total(n, th_W, eps_W), Listas.total(n, th_D, eps_D))
        if rho is None:
            constantes += 1
        else:
            rhos.append(rho)
    fD = []
    for n in LD.nodos:
        if XJ.h_doc(idioma, n["doc_A"]) != 0 or not (any(n["y"]) and not all(n["y"])):
            continue
        fD.append({"doc": n["doc_A"], "W": C.metricas(Listas.orden(n, th_W, eps_W), n["tipos"], n["y"], True)[0],
                   "D": C.metricas(Listas.orden(n, th_D, eps_D), n["tipos"], n["y"], True)[0],
                   "anc": C.metricas(list(n["perm"]), n["tipos"], n["y"], True)[0]})
    gD = [f["doc"] for f in fD]
    d_wa = [f["W"] - f["anc"] for f in fD]
    d_wd = [f["W"] - f["D"] for f in fD]
    nl = len(LD.nodos)
    a7 = {"M_D": {"campeon": th_D is not None, "margen": st_D.margen if th_D is not None else None,
                  "stats": st_D.stats, "t_s": round(t_D, 1)},
          "estabilidad_L_A_D": {"nodos": nl, "top5_identico_pct": round(100 * top5 / nl, 3) if nl else None,
                                "top1_identico_pct": round(100 * top1 / nl, 3) if nl else None,
                                "spearman_media": media(rhos), "nodos_con_puntaje_constante": constantes},
          "J2_D": {"nodos": len(fD), "documentos": len(set(gD)),
                   "MRR5": {"M_W": media([f["W"] for f in fD]), "M_D": media([f["D"] for f in fD]),
                            "ancla": media([f["anc"] for f in fD])},
                   "M_W_menos_ancla": {"media": media(d_wa), "IC95": boot_ic(d_wa, gD) if fD else None},
                   "M_W_menos_M_D": {"media": media(d_wd), "IC95": boot_ic(d_wd, gD) if fD else None}}}
    pot_D = len(fD) >= POT_NODOS and len(set(gD)) >= POT_DOCS
    a7["cumple"] = bool(pot_D and a7["J2_D"]["M_W_menos_ancla"]["media"] >= 0
                        and a7["J2_D"]["M_W_menos_ancla"]["IC95"][0] > TOL_A7
                        and a7["J2_D"]["M_W_menos_M_D"]["IC95"][0] > TOL_A7)
    a7["potencia"] = pot_D
    out["A7"] = a7
    # --- A8: memoria llena sintética, una ronda completa del brazo elegido
    rng = random.Random(SEMILLA_BOOT)
    ids_e = [q["i"] for q in DW.Q if q["parte"] == "estudio"]
    st = S.Estado(int(corrida["brazo"][1:]), corrida["brazo"][0], idioma, corrida["semilla"])
    st.estudio = [rng.choice(ids_e) for _ in range(S.CFG["max_estudio"])]
    st.guardia = [rng.choice(ids_g) for _ in range(S.CFG["max_guardia"])]
    if th_W is not None:
        st.campeon, st.margen, st.retador = S.copiar(th_W), eps_W, S.copiar(th_W)
        st.reiniciar_optimizador()
    t0 = time.time()
    S.evaluar_y_decidir(st, DW, 1)
    t8 = time.time() - t0
    out["A8"] = {"t_ronda_memoria_llena_s": round(t8, 3), "cumple": t8 <= S.CFG["presupuesto"]}
    # --- criterios
    g1, j2b, j2g = out["guardia_J1"], out["J2"], out["J2_G"]
    pot = g1["preguntas"] >= POT_NODOS and g1["documentos"] >= POT_DOCS and j2b.get("nodos", 0) >= POT_NODOS \
        and j2b.get("documentos", 0) >= POT_DOCS and pot_D
    g_medible = j2g.get("nodos", 0) >= POT_NODOS and j2g.get("documentos", 0) >= POT_DOCS
    a3 = j2b.get("nodos", 0) > 0 and j2b["servido_menos_ancla"]["media"] >= 0 \
        and j2b["servido_menos_ancla"]["IC95"][0] > TOL_A3
    if g_medible:
        a3 = a3 and j2g["servido_menos_ancla"]["media"] >= 0 and j2g["servido_menos_ancla"]["IC95"][0] > TOL_A3
    out["J2_G_medible"] = g_medible
    out["criterios"] = {"A1": g1["servido_menos_ancla"]["IC95"][0] > 0,
                        "A2": g1["servido_menos_piso"]["IC95"][0] > 0 and j2b.get("nodos", 0) > 0
                        and j2b["servido_menos_piso"]["IC95"][0] > 0,
                        "A3": bool(a3), "A4": out["A4"]["cumple"], "A5": out["A5"]["cumple"],
                        "A7": out["A7"]["cumple"], "A8": out["A8"]["cumple"], "A9": bool(pot)}
    return out


def a6():
    d1 = json.load(open(os.path.join(S.RES, "c31_c32_p4.json")))
    d2 = json.load(open(os.path.join(S.RES, "c32_real_p4.json")))
    return {"c31_c32_p4_ok": bool(d1["ok"]), "c32_real_por_idioma": {l: bool(all(d2[l]["cumple"].values()))
                                                                     if isinstance(d2[l]["cumple"], dict)
                                                                     else bool(d2[l]["cumple"]) for l in IDIOMAS}}


def lectura(por_idioma, a6_ok):
    """Lectura fijada antes (§12)."""
    crit = {l: dict(v["criterios"], A6=a6_ok) for l, v in por_idioma.items()}
    todos = all(all(c.values()) for c in crit.values())
    obligatoria_R2 = [l for l, c in crit.items() if not (c["A3"] and c["A5"] and c["A6"] and c["A7"])]
    if todos:
        return "R1", crit, []
    return "R2", crit, obligatoria_R2


def cmd_veredicto():
    S.candado(SALIDA)
    sel = json.load(open(SELECCION))
    X, servida = sel["elegido"], sel["semilla_servida"]
    t0 = time.time()
    por_idioma = {}
    for l in IDIOMAS:
        DW = S.Datos(l)
        pd = json.load(open(ruta_puertas_D(l)))
        DD = S.Datos(l, "D", ruta_examen_D(l), pd["sha_examen"])
        corrida = json.load(open(S.ruta_brazo(l, X, servida[l])))
        corrida_G0 = json.load(open(S.ruta_brazo(l, "G0", servida[l])))
        por_idioma[l] = veredicto_idioma(l, DW, corrida, corrida_G0, DD)
        print("veredicto", l, "hecho", flush=True)
    a6d = a6()
    a6_ok = a6d["c31_c32_p4_ok"] and all(a6d["c32_real_por_idioma"].values())
    res, crit, r2_oblig = lectura(por_idioma, a6_ok)
    out = {"protocolo": "PROTOCOLO_PASO4.md " + S.VERSION, "elegido": X, "semilla_servida": servida,
           "huellas_codigo": dict(S.huellas_codigo(), **{"veredicto_p4.py": S.sha_archivo(os.path.abspath(__file__)),
                                                       "seleccion_p4.py": S.sha_archivo(
                                                           os.path.join(AQUI, "seleccion_p4.py"))}),
           "A6": a6d, "por_idioma": por_idioma, "criterios": crit, "resultado": res,
           "R2_obligatoria_por": r2_oblig, "t_s": round(time.time() - t0, 1)}
    tmp = SALIDA + ".tmp"
    json.dump(out, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, SALIDA)
    print("resultado:", res, flush=True)


# ================================================================== 4A.1b: en seco
def cmd_seco(idioma, n_B=40, rondas=30):
    base = os.path.join(M.TMP4, "seco_veredicto")
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base)
    pd = generar_examen_D(idioma, base, base, n_B=int(n_B))
    DW = S.Datos(idioma, verdad_falsa=True)
    DD = S.Datos(idioma, "D", ruta_examen_D(idioma, base), pd["sha_examen"], verdad_falsa=True)
    corridas = {}
    for b in ("G0", "E6"):
        st, log, t = S.simular(DW, b, S.SEMILLAS[0], int(rondas))
        corridas[b] = {"brazo": b, "semilla": S.SEMILLAS[0], "campeon": S.a_lista(st.campeon),
                       "margen": st.margen if st.campeon is not None else None, "stats": st.stats,
                       "memoria_final": {"estudio": st.estudio, "guardia": st.guardia}}
    t0 = time.time()
    v = veredicto_idioma(idioma, DW, corridas["E6"], corridas["G0"], DD, seco=True)
    a6()
    lectura({idioma: v}, True)
    assert set(v["criterios"]) == {"A1", "A2", "A3", "A4", "A5", "A7", "A8", "A9"}
    shutil.rmtree(base)
    print(json.dumps({"seco": "OK", "idioma": idioma, "examen_D_preguntas": sum(x["preguntas"]
                                                                               for x in pd["volumen"].values()),
                      "t_veredicto_s": round(time.time() - t0, 1)}), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "examen_D":
        cmd_examen_D(sys.argv[2])
    elif sys.argv[1] == "veredicto":
        cmd_veredicto()
    elif sys.argv[1] == "seco":
        cmd_seco(*sys.argv[2:])
    else:
        raise SystemExit(__doc__)
