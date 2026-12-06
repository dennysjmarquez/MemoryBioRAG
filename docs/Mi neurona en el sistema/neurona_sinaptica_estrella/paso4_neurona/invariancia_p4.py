"""Paso 4, Fase 4A.1: C3.1 (I-func) y C3.2 (sin bucle) sobre las 25 entradas del retador (PROTOCOLO_PASO4.md §10.1–10.2).

Molde: `ciclo3.cmd_invariancia` (arnés de la capa L, semilla 7, |D| = 800), importado sin modificar.
  - Mundos: D, DI0, DI1 (el motor real construye D y D ∪ I con dos órdenes de llegada de I) y Dfa, Dfm (D con
    sinapsis falsas automáticas/manuales, dimensiones emergentes falsas `auto_generada = 1` y CSV `asociaciones`
    falso), con `L.inyectar` tal cual.
  - Pares: los del canal 2 de D entre recuerdos de D presentes en los 5 mundos + 3000 al azar (semilla 2711), como
    en el Ciclo 3.
  - Entradas por par (A, v): u = [z (17) ; f (8)], z = (x − mu)/sd con mu, sd sellados del ancla, x = one-hot del
    tipo + peso + 7 agujas con `rareza_EV`. El tipo y el peso de la arista son una ENTRADA (el canal 2 los entrega):
    para que la prueba aísle la función, cada par lleva el mismo (tipo, peso) en todos los mundos (el de D si el par
    es del canal 2; uno sintético fijo por semilla si es un par al azar).
  - Además, la versión con máscara (§3.4): por par, una máscara fija M = 3 unidades U3 del contenido de A (muestra
    sha256), para probar que la máscara tampoco lee el mundo.
  - Puntaje: 3 vectores θ al azar por cada H ∈ {0, 6, 12, 24} (semillas fijas); s = s_ancla + Δwᵀu + vᵀtanh(Wu + b).
Umbral: 100 % de igualdad exacta en float64, por entrada y por puntaje, en DI0, DI1 (C3.1) y Dfa, Dfm (C3.2).
Además: SHA-256 de las 5 bases igual antes y después (el código solo lee, `mode=ro`).
Salida: paso4_neurona/resultados/c31_c32_p4.json; código ≠ 0 si algo no llega al 100 %.

Complemento `python invariancia_p4.py real <idiomas>` → resultados/c32_real_p4.json: C3.2 sobre COPIAS de las bases W
reales (ver `c32_real`), porque en el arnés sintético 6 de los 8 indicadores son constantes.
"""
import hashlib
import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import mundos as M  # noqa: E402
import examen_j1 as X  # noqa: E402  (máscara e indicadores: el mismo código que el examen)

P, C, V = M.P, M.C, M.V
L, U3, np = V.L, C.U3, C.np
L.TMP = os.path.join(M.TMP4, "capa_L")       # §2.1: escribir solo en /tmp/paso4
SEM, N_D = 7, 800
HS = (0, 6, 12, 24)
ENTRADAS = ["onehot:" + t for t in C.TIPOS_AUTO] + ["peso"] + list(P.COLS) + [
    "A_sin_dims", "v_sin_dims", "A_sin_sk", "v_sin_sk", "A_sin_bridges", "v_sin_bridges", "A_sin_syn", "v_sin_syn"]


def thetas():
    out = []
    for H in HS:
        for k in range(3):
            r = np.random.default_rng(10_000 + 100 * H + k)
            th = {"H": H, "dw": r.normal(0, .1, 25)}
            if H:
                th.update({"W": r.normal(0, .1, (H, 25)), "b": r.normal(0, .1, H), "v": r.normal(0, .1, H)})
            out.append(th)
    return out


def puntaje(th, s_a, U):
    s = s_a + U @ th["dw"]
    if th["H"]:
        s = s + np.tanh(U @ th["W"].T + th["b"]) @ th["v"]
    return s


def main():
    t0 = time.time()
    pz = json.load(open(P.PESOS))["modelo"]
    mu, sd, w = (np.array(pz[k], float) for k in ("mu", "sd", "w"))
    tab = C._tabla("EV")
    d = os.path.join(L.TMP, "p4_s%d_n%d" % (SEM, N_D))
    os.makedirs(d, exist_ok=True)
    m = L.mundo_completo(SEM, N_D)
    en_D = sorted(r["concepto"].lower() for r in m["recuerdos"] if r["conj"] == "D")

    def construir(mundo):
        ruta = os.path.join(d, mundo + ".db")
        if not os.path.exists(ruta + ".info.json"):
            L._run(["construir", SEM, N_D, mundo, ruta, ruta + ".info.json"])
        return ruta
    with ThreadPoolExecutor(int(os.environ.get("P4_TRABAJOS", "2"))) as ex:
        rutas = dict(zip(L.MUNDOS, ex.map(construir, L.MUNDOS)))
    for modo, nombre in (("auto", "Dfa"), ("manual", "Dfm")):
        rutas[nombre] = os.path.join(d, nombre + ".db")
        if not os.path.exists(rutas[nombre]):
            L.inyectar(rutas["D"], rutas[nombre], en_D, SEM, modo)
    sha0 = {k: P.sha(r) for k, r in rutas.items()}
    mundos = {k: C.leer3(r) for k, r in rutas.items()}
    presentes = set(en_D)
    for rec, _a in mundos.values():
        presentes &= set(rec)
    recD, arD = mundos["D"]
    li = C.candidatos(recD, arD, presentes)
    arista = {(a, v): (t, p) for a, xs in li.items() for v, t, p in xs if v in presentes}
    pares = set(arista)
    g = random.Random(C.SEMILLA)
    pl = sorted(presentes)
    n0 = len(pares)
    while len(pares) < n0 + 3000:
        pares.add(tuple(g.sample(pl, 2)))
    pares = sorted(pares)
    tipos_sint = list(C.PRIORIDAD) + ["_raro"]
    for a, v in pares:
        if (a, v) not in arista:
            r = random.Random(int(hashlib.sha256(("p4|arista|%s|%s" % (a, v)).encode()).hexdigest(), 16))
            arista[(a, v)] = (r.choice(tipos_sint), round(r.uniform(0.5, 1.0), 3))
    mascara = {}
    for a, v in pares:
        us = sorted(U3.unidades(recD[a]["contenido"]))
        r = random.Random(int(hashlib.sha256(("p4|mascara|%s|%s" % (a, v)).encode()).hexdigest(), 16))
        mascara[(a, v)] = set(r.sample(us, min(3, len(us))))
    ths = thetas()

    def entradas(rec, con_mascara):
        ras = C.Rasgos(rec, tab)
        filas = []
        for a, v in pares:
            r = X.RasgosMascara(ras, mascara[(a, v)]) if con_mascara else ras
            t, p = arista[(a, v)]
            x = C.phi({"A": a, "cand": [(v, t, p)]}, r, list(P.COLS))[0]
            filas.append(np.r_[(x - mu) / sd, X.indicadores(rec, a, v)])
        U = np.array(filas, float)
        s_a = U[:, :17] @ w
        return U, [puntaje(th, s_a, U) for th in ths]

    out = {"pares": len(pares), "pares_canal2": n0, "recuerdos_D": len(en_D),
           "recuerdos_D_presentes_en_los_5_mundos": len(presentes), "entradas": ENTRADAS,
           "thetas": [{"H": th["H"], "semilla": 10_000 + 100 * th["H"] + k % 3} for k, th in enumerate(ths)]}
    for con_m, etiqueta in ((False, "sin_mascara"), (True, "con_mascara")):
        ref = entradas(recD, con_m)
        res = {}
        for nombre, mundos_cmp in (("C3.1", ("DI0", "DI1")), ("C3.2", ("Dfa", "Dfm"))):
            res[nombre] = {}
            for wn in mundos_cmp:
                U, ss = entradas(mundos[wn][0], con_m)
                igual = (U == ref[0])
                res[nombre][wn] = {
                    "por_entrada_pct": {e: round(100.0 * igual[:, j].mean(), 4) for j, e in enumerate(ENTRADAS)},
                    "pares_todas_iguales_pct": round(100.0 * igual.all(axis=1).mean(), 4),
                    "puntajes_iguales_pct": {"H%d_t%d" % (th["H"], k % 3): round(100.0 * (s == s0).mean(), 4)
                                             for k, (th, s, s0) in enumerate(zip(ths, ss, ref[1]))}}
        out[etiqueta] = res
        if not con_m:
            out["pct_no_cero_en_D"] = {e: round(100.0 * (ref[0][:, j] != (-mu[j] / sd[j] if j < 17 else 0)).mean(), 2)
                                       for j, e in enumerate(ENTRADAS)}
    out["sha_bases_sin_cambio"] = all(P.sha(r) == sha0[k] for k, r in rutas.items())
    todo100 = all(v == 100.0 for et in ("sin_mascara", "con_mascara") for n in ("C3.1", "C3.2")
                  for wm in out[et][n].values()
                  for v in list(wm["por_entrada_pct"].values()) + [wm["pares_todas_iguales_pct"]]
                  + list(wm["puntajes_iguales_pct"].values()))
    out["cumple"] = {"C3.1_100": all(v == 100.0 for et in ("sin_mascara", "con_mascara")
                                     for wm in out[et]["C3.1"].values() for v in wm["por_entrada_pct"].values()),
                     "C3.2_100": all(v == 100.0 for et in ("sin_mascara", "con_mascara")
                                     for wm in out[et]["C3.2"].values() for v in wm["por_entrada_pct"].values()),
                     "puntajes_100": todo100, "sha_bases_sin_cambio": out["sha_bases_sin_cambio"]}
    out["ok"] = all(out["cumple"].values())
    out["huellas_codigo"] = {f: P.sha(os.path.join(AQUI, f)) for f in ("invariancia_p4.py", "examen_j1.py", "mundos.py")}
    out["t_s"] = round(time.time() - t0, 1)
    os.makedirs(M.RES, exist_ok=True)
    json.dump(out, open(os.path.join(M.RES, "c31_c32_p4.json"), "w"), ensure_ascii=False, indent=1)
    print("C3.1/C3.2 p4", json.dumps(out["cumple"]), flush=True)
    if not out["ok"]:
        sys.exit(1)


# ================================================================== C3.2 sobre las bases W reales (complemento)
def _pares_y_aristas(rec, li, semilla_txt):
    arista = {(a, v): (t, p) for a, xs in li.items() for v, t, p in xs[:C.K_C]}
    pares = set(arista)
    g = random.Random(C.SEMILLA)
    pl = sorted(rec)
    n0 = len(pares)
    while len(pares) < n0 + 3000:
        pares.add(tuple(g.sample(pl, 2)))
    pares = sorted(pares)
    tipos_sint = list(C.PRIORIDAD) + ["_raro"]
    mascara = {}
    for a, v in pares:
        r = random.Random(int(hashlib.sha256(("%s|arista|%s|%s" % (semilla_txt, a, v)).encode()).hexdigest(), 16))
        if (a, v) not in arista:
            arista[(a, v)] = (r.choice(tipos_sint), round(r.uniform(0.5, 1.0), 3))
        us = sorted(U3.unidades(rec[a]["contenido"]))
        mascara[(a, v)] = set(r.sample(us, min(3, len(us))))
    return pares, arista, mascara, n0


def _entradas(rec, pares, arista, mascara, con_mascara, mu, sd, tab):
    ras = C.Rasgos(rec, tab)
    filas = []
    for a, v in pares:
        r = X.RasgosMascara(ras, mascara[(a, v)]) if con_mascara else ras
        t, p = arista[(a, v)]
        x = C.phi({"A": a, "cand": [(v, t, p)]}, r, list(P.COLS))[0]
        filas.append(np.r_[(x - mu) / sd, X.indicadores(rec, a, v)])
    return np.array(filas, float)


def c32_real(idioma):
    """Por qué: en el arnés sintético todos los recuerdos tienen dimensiones, sustantivos clave y bridges, así que 6 de
    los 8 indicadores valen siempre 0 allí y C3.2 no muerde. En W real (sobre todo zh: 282 recuerdos de G_zh2 sin
    dimensiones) se inyectan, en COPIAS de W y con `L.inyectar` tal cual, sinapsis falsas automáticas/manuales,
    dimensiones emergentes falsas (`auto_generada = 1`) y CSV falso, y se comparan las 25 entradas (con y sin máscara)
    de todos los pares del canal 2 de W (primeros K_c) + 3000 al azar."""
    t0 = time.time()
    rep = json.load(open(os.path.join(M.RES, "mundo_W_%s.json" % idioma)))
    ruta = M.ruta_W(idioma)
    assert P.sha(ruta) == rep["sha_base"]
    pz = json.load(open(P.PESOS))["modelo"]
    mu, sd = (np.array(pz[k], float) for k in ("mu", "sd"))
    tab = C._tabla("EV")
    recW, _ = C.leer3(ruta)
    d = os.path.join(M.TMP4, "c32_real", idioma)
    os.makedirs(d, exist_ok=True)
    rutas = {}
    for modo, nombre in (("auto", "Dfa"), ("manual", "Dfm")):
        rutas[nombre] = os.path.join(d, nombre + ".db")
        for ext in ("", "-wal", "-shm"):
            if os.path.exists(rutas[nombre] + ext):
                os.remove(rutas[nombre] + ext)
        L.inyectar(ruta, rutas[nombre], sorted(recW), SEM, modo)
    assert P.sha(ruta) == rep["sha_base"], "la inyección tocó W"
    pares, arista, mascara, n0 = _pares_y_aristas(recW, C.candidatos_sql(ruta, set(recW)), "p4real|" + idioma)
    out = {"idioma": idioma, "pares": len(pares), "pares_canal2": n0}
    recs = {k: C.leer3(r)[0] for k, r in rutas.items()}
    dims_auto = lambda r: {c: sorted(x["dims"]) for c, x in r.items() if any(a for _n, _e, a in x["dims"])}
    autoW = dims_auto(recW)
    out["recuerdos_sin_dims_tematicas_en_W"] = sum(not C.tematicas(x) for x in recW.values())
    out["recuerdos_W_con_emergentes_del_motor"] = len(autoW)
    out["recuerdos_sin_dims_tematicas_que_reciben_emergente_falsa"] = {
        k: sum(1 for c, ds in dims_auto(r).items() if not C.tematicas(recW[c]) and ds != autoW.get(c))
        for k, r in recs.items()}
    for con_m, et in ((False, "sin_mascara"), (True, "con_mascara")):
        ref = _entradas(recW, pares, arista, mascara, con_m, mu, sd, tab)
        out[et] = {}
        for k, r in recs.items():
            U = _entradas(r, pares, arista, mascara, con_m, mu, sd, tab)
            ig = U == ref
            out[et][k] = {"por_entrada_pct": {e: round(100.0 * ig[:, j].mean(), 4) for j, e in enumerate(ENTRADAS)},
                          "pares_todas_iguales_pct": round(100.0 * ig.all(axis=1).mean(), 4)}
        if not con_m:
            out["pct_no_cero_indicadores_en_W"] = {e: round(100.0 * (ref[:, 17 + j] != 0).mean(), 2)
                                                   for j, e in enumerate(ENTRADAS[17:])}
    out["cumple"] = all(v == 100.0 for et in ("sin_mascara", "con_mascara") for wm in out[et].values()
                        for v in list(wm["por_entrada_pct"].values()) + [wm["pares_todas_iguales_pct"]])
    out["sha_W_sin_cambio"] = P.sha(ruta) == rep["sha_base"]
    out["t_s"] = round(time.time() - t0, 1)
    return out


def main_real(idiomas):
    f = os.path.join(M.RES, "c32_real_p4.json")
    todo = json.load(open(f)) if os.path.exists(f) else {}
    for l in idiomas:
        todo[l] = c32_real(l)
        print("C3.2 real", l, todo[l]["cumple"], todo[l]["recuerdos_sin_dims_tematicas_que_reciben_emergente_falsa"], flush=True)
    todo["huellas_codigo"] = {g: P.sha(os.path.join(AQUI, g)) for g in ("invariancia_p4.py", "examen_j1.py", "mundos.py")}
    json.dump(todo, open(f, "w"), ensure_ascii=False, indent=1)
    if not all(todo[l]["cumple"] and todo[l]["sha_W_sin_cambio"] for l in idiomas):
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "real":
        main_real(sys.argv[2:])
    else:
        main()
