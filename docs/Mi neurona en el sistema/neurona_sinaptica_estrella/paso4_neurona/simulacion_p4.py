"""Paso 4, Fases 4A.1b y 4A.3 (PROTOCOLO_PASO4.md v1.3, §6–§8 y §13): simulación fiel del molde `neurona.py` con la
«fórmula» = ancla congelada, y los dos entrenadores del retador residual (gradiente ListNet y (5,20)-ES).

Uso:
  python simulacion_p4.py correr <idioma> [brazo ...]   8 brazos × 3 semillas (o los brazos pedidos), una sola vez:
                                                        → resultados/brazos/<idioma>/<brazo>_s<semilla>.json
  python simulacion_p4.py seco <idioma> [rondas]        Fase 4A.1b: comprueba que todo corre con el idioma recortado a
                                                        las primeras `rondas` rondas (por defecto 30). No escribe nada
                                                        en el repositorio y no imprime ninguna métrica.

Qué es fiel al molde (`core/memory/neurona.py`, solo se importa y se lee):
  - constantes: `neurona._cfg()` (se exige que coincidan con las del protocolo) y `neurona._sano`;
  - `_meter` (misma pregunta → reemplazo; `tope_nodo` = 4 por B; llena → al azar) + 4 por A (hubs, §8);
  - `_evaluar_y_decidir`: juntando → recalibración del campeón (sigue GANANDO: t_mano + 1) → techo → estudio solo con
    Estudio (todas las preguntas en memoria, sin currículo: v1.3, `P = _plano(est.estudio)`) → divergencia → detector
    `memoriza` (brecha − brecha0 > 0,05 con ε = 0) → `_calibrar` (triple piso: (a) 0 pérdidas puntuales de R@1 y de
    top-5 en Guardia frente al ancla; (b) pérdidas/ganancias < 5 % en R@1 y R@5; (c) por categoría ≥ ancla en
    (Σ R@1, Σ RR@5, Σ R@5); (d) `_cumple_campeon` con tol = 1; (e) g_ref y t_ref + 1) → ascenso o `sin_mejora`;
    `PACIENCIA` → tranquila; `despertar` = 150 preguntas nuevas;
  - `_paso` (Adam, L2 como λ·θ en el gradiente) con el residual s = s_ancla + Δwᵀu + vᵀtanh(Wu + b).
Diferencias declaradas en el protocolo: margen ε·σ·(k − pos_ancla) con ℰ = {0; 0,05; …; 2,0} (§6.3); métrica sobre
`mostrados` (≤ 2 sinonimo_explicito, manual arriba, corte en 5) (§3.5); llegada fija de 8 B activos por ronda, sin rondas
vacías (v1.3, §8).

Partición de los datos: Estudio (L_A^E, con máscara) entrena y juzga; Guardia J1 (L_A completa, con máscara) solo juzga
dentro del ciclo (como la guardia del molde); Validación nunca entra en el ciclo: al final se evalúa lo servido sobre
todas sus preguntas (§9). Este script no calcula ni guarda ninguna métrica de la Guardia: solo el estado final.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import gzip  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import random  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import examen_j1 as XJ  # noqa: E402  (congelado en 4A.1: rasgos con máscara, indicadores, mostrados, particiones)

M, P, C = XJ.M, XJ.P, XJ.C
np = C.np
RAIZ = os.path.abspath(os.path.join(AQUI, *[".."] * 4))
sys.path.insert(0, RAIZ)
from core.memory import neurona as N  # noqa: E402  (solo lectura: el molde)

VERSION = "v1.3"
RES = M.RES
BRAZOS_DIR = os.path.join(RES, "brazos")
HS = (0, 6, 12, 24)
BRAZOS = tuple("G%d" % h for h in HS) + tuple("E%d" % h for h in HS)
SEMILLAS = (2711, 2712, 2713)
EPS = (0.0, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0)                       # ℰ (§6.3)
CFG = dict(nodos=8, preguntas=7, max_estudio=1200, max_guardia=300, min_estudio=150, min_guardia=40, pasos=30,
           lr=0.03, l2=1e-3, paciencia=12, despertar=150, tope_nodo=4, tol_campeon=1, presupuesto=3.0)
TOPE_A = 4                                                        # hubs (§8)
UMBRAL_MEMORIZA, RAZON_PERDIDAS = 0.05, 0.05
ES = dict(mu=5, lam=20, sigma0=0.02, sig_min=1e-4, sig_max=0.5, generaciones=30)
N_IND = 8
HUELLAS_0 = {"pesos_congelados_ciclo3.json": "92a5caf9b4f35bd2", "rareza_EV.json": "d903258848822eb1",
             "ciclo3.py": "c8346fd20bf5305e", "unidades3.py": "a448dc98dbffe855"}   # §0 del protocolo
CICLO3 = M.CICLO3

_cfg_molde = N._cfg()
assert all(_cfg_molde[k] == v for k, v in CFG.items()), "las constantes no coinciden con neurona._cfg()"


def h_int(texto):
    return int(hashlib.sha256(texto.encode("utf-8")).hexdigest(), 16)


def sha_archivo(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


def huellas_heredadas():
    rutas = {"pesos_congelados_ciclo3.json": P.PESOS, "rareza_EV.json": os.path.join(CICLO3, "rareza_EV.json"),
             "ciclo3.py": os.path.join(CICLO3, "ciclo3.py"), "unidades3.py": os.path.join(CICLO3, "unidades3.py")}
    out = {k: sha_archivo(r) for k, r in rutas.items()}
    for k, pref in HUELLAS_0.items():
        assert out[k].startswith(pref), "huella heredada distinta: %s" % k
    return out


def huellas_codigo():
    fs = ("simulacion_p4.py", "examen_j1.py", "mundos.py")
    out = {f: sha_archivo(os.path.join(AQUI, f)) for f in fs}
    out["core/memory/neurona.py"] = sha_archivo(os.path.join(RAIZ, "core", "memory", "neurona.py"))
    return out


# ================================================================== datos: preguntas con rasgos (§3.4, §6.1–6.2)
class Datos:
    """Todas las preguntas del examen de un mundo, con las 25 entradas en ORDEN DEL ANCLA (pos_ancla = índice)."""

    def __init__(self, idioma, mundo="W", ruta_examen=None, sha_examen=None, verdad_falsa=False):
        t0 = time.time()
        self.idioma, self.mundo = idioma, mundo
        self.huellas = huellas_heredadas()
        if mundo == "W":
            rep = json.load(open(os.path.join(RES, "mundo_W_%s.json" % idioma)))
            ruta = M.ruta_W(idioma)
            ruta_examen = ruta_examen or os.path.join(AQUI, "examen", "examen_j1_%s.json.gz" % idioma)
            sha_examen = sha_examen or json.load(open(os.path.join(RES, "puertas_%s.json" % idioma)))["sha_examen"]
            info = json.load(open(ruta + ".info.json"))
            parte = M.parte_mundo(idioma, "W", info["claves"])
        else:
            rep = json.load(open(os.path.join(RES, "mundo_D_%s.json" % idioma)))
            ruta = M.ruta_D(idioma)
            _rec, _ar, parte, _h = C.cargar(idioma)
        assert P.sha(ruta) == rep["sha_base"], "la base %s no es la verificada por mundos.py" % mundo
        assert sha_examen is not None and P.sha(ruta_examen) == sha_examen, "el examen no es el congelado"
        self.ruta, self.sha_base, self.ruta_examen, self.sha_examen = ruta, rep["sha_base"], ruta_examen, sha_examen
        ex = json.load(gzip.open(ruta_examen))
        assert ex["idioma"] == idioma
        rec, _ar = C.leer3(ruta)
        self.doc = {c: p["doc"] for c, p in parte.items()}
        self.origen = {c: p.get("origen", p["part"]) for c, p in parte.items()}
        assert set(self.doc) == set(rec), "partición y base no coinciden"
        if verdad_falsa:   # 4A.1b: documentos sorteados (no se calcula ninguna métrica real)
            self.doc = {c: "falso%d" % (h_int("p4falso|" + c) % 40) for c in self.doc}
        pz = json.load(open(P.PESOS))["modelo"]
        assert pz["columnas"] == ["onehot:" + t for t in C.TIPOS_AUTO] + ["peso"] + list(P.COLS) and pz["eps"] == 0
        self.w, self.mu, self.sd = (np.array(pz[k], float) for k in ("w", "mu", "sd"))
        self.sigma = float(pz["sigma"])
        ras = C.Rasgos(rec, C._tabla("EV"))
        self.rec, self.ras = rec, ras
        self.activos = sorted(c for c, x in rec.items() if x["estado"] == "activo")
        self.Q = []
        bloques = {"U": [], "sA": [], "man": [], "syn": []}
        off = 0
        for i, q in enumerate(ex["preguntas"]):
            tipos0 = [t for _v, t, _p in q["cand"]]
            j0 = [v for v, _t, _p in q["cand"]].index(q["B"])
            Xm = XJ.rasgos_pregunta(q, ras, ex["pistas"], True)
            F = np.array([XJ.indicadores(rec, q["A"], v) for v, _t, _p in q["cand"]], float)
            z = (Xm - self.mu) / self.sd
            sA = z @ self.w
            perm = np.argsort(-sA, kind="stable")          # = ciclo3.ordenar(mod, Xm, 0)
            k = len(tipos0)
            assert k >= 2 and Xm.shape == (k, 17) and F.shape == (k, N_IND)
            tipos = [tipos0[j] for j in perm]
            jB = int(np.nonzero(perm == j0)[0][0])
            r_ancla = XJ.puesto_servido(list(perm), tipos0, j0, True)
            r_piso = XJ.puesto_servido(list(range(k)), tipos0, j0, False)
            if verdad_falsa:   # 4A.1b: respuesta sorteada entre los candidatos
                jB = h_int("p4falsoB|%d" % i) % k
                r_ancla = XJ.puesto_servido(list(range(k)), tipos, jB, True)
                r_piso = 0
            bloques["U"].append(np.hstack([z[perm], F[perm]]))
            bloques["sA"].append(sA[perm])
            bloques["man"].append(np.array([t in C.MANUALES for t in tipos]))
            bloques["syn"].append(np.array([t == "sinonimo_explicito" for t in tipos]))
            self.Q.append({"i": i, "A": q["A"], "B": q["B"], "parte": q["parte"], "cat": q["categoria"], "k": k,
                           "off": off, "jB": jB, "r_ancla": r_ancla, "r_piso": r_piso,
                           "doc_B": self.doc[q["B"]], "cand": [q["cand"][j][0] for j in perm]})
            off += k
        self.U = np.vstack(bloques["U"])
        self.sA = np.concatenate(bloques["sA"])
        self.man = np.concatenate(bloques["man"])
        self.syn = np.concatenate(bloques["syn"])
        self.cats = sorted({q["cat"] for q in self.Q})
        self.por_B = {}
        for q in self.Q:
            self.por_B.setdefault(q["B"], []).append(q["i"])
        for B in self.por_B:
            self.por_B[B].sort(key=lambda i: h_int("p4preg|%s|%s|%s" % (idioma, B, self.Q[i]["A"])))
        self.orden_B = sorted(self.activos, key=lambda B: h_int("p4orden|%s|%s" % (idioma, B)))
        assert set(self.por_B) <= set(self.activos), "hay preguntas con B no activo"
        self.validacion = [q["i"] for q in self.Q if q["parte"] == "validacion"]
        self.t_carga = time.time() - t0
        # el rango vectorizado reproduce exactamente C.mostrados para el ancla en todas las preguntas
        pl = self.plano(range(len(self.Q)))
        assert (rangos(pl, None) == np.array([q["r_ancla"] for q in self.Q])).all()

    def plano(self, ids):
        return Plano(self, list(ids))


class Plano:
    """Preguntas concatenadas (como `_plano`), con lo necesario para puntuar y rankear de forma vectorizada."""

    def __init__(self, D, ids):
        self.ids = ids
        ks = np.array([D.Q[i]["k"] for i in ids], int)
        self.nq = len(ids)
        filas = np.concatenate([np.arange(D.Q[i]["off"], D.Q[i]["off"] + D.Q[i]["k"]) for i in ids]) \
            if ids else np.zeros(0, int)
        self.U, self.sA = D.U[filas], D.sA[filas]
        self.man, self.syn = D.man[filas], D.syn[filas]
        self.off = np.r_[0, np.cumsum(ks)[:-1]].astype(int) if ids else np.zeros(0, int)
        self.seg = np.repeat(np.arange(self.nq), ks)
        self.idx = np.arange(len(filas)) - self.off[self.seg] if ids else np.zeros(0, int)
        self.k = ks
        self.bono = D.sigma * (ks[self.seg] - self.idx)                 # σ·(k − pos_ancla)
        self.y = self.off + np.array([D.Q[i]["jB"] for i in ids], int) if ids else np.zeros(0, int)
        self.cat_i = np.array([D.cats.index(D.Q[i]["cat"]) for i in ids], int)
        self.ncat = len(D.cats)
        self.Cm = np.zeros((self.nq, self.ncat))
        self.Cm[np.arange(self.nq), self.cat_i] = 1.0
        self.n_man = np.add.reduceat(self.man.astype(int), self.off) if ids else np.zeros(0, int)
        self.man_B, self.syn_B = self.man[self.y], self.syn[self.y]


# ================================================================== modelo (§6.1)
def nacer(H, idioma, semilla, k):
    r = np.random.default_rng(h_int("p4nace|%s|%d|%d" % (idioma, semilla, k)) % (2 ** 63))
    th = {"dw": np.zeros(17 + N_IND)}
    if H:
        th.update(W=r.normal(0, .1, (H, 17 + N_IND)), b=np.zeros(H), v=np.zeros(H))
    return th


def copiar(th):
    return {k: v.copy() for k, v in th.items()} if th is not None else None


def correccion(th, U):
    c = U @ th["dw"]
    if "W" in th:
        c = c + np.tanh(U @ th["W"].T + th["b"]) @ th["v"]
    return c


def correccion_lote(TH, U):
    """TH con primera dimensión K (hijos). Devuelve (K, N)."""
    c = TH["dw"] @ U.T
    if "W" in TH:
        Hh = np.tanh(np.einsum("nd,khd->knh", U, TH["W"], optimize=True) + TH["b"][:, None, :])
        c = c + np.einsum("knh,kh->kn", Hh, TH["v"], optimize=True)
    return c


def aplanar(th):
    return np.concatenate([th[k].ravel() for k in ("dw", "W", "b", "v") if k in th])


def desaplanar(x, H):
    """x: (..., n) → dict con la forma de θ (primeras dimensiones conservadas)."""
    d = 17 + N_IND
    pre = x.shape[:-1]
    th = {"dw": x[..., :d]}
    if H:
        o = d
        th["W"] = x[..., o:o + H * d].reshape(pre + (H, d))
        o += H * d
        th["b"] = x[..., o:o + H]
        th["v"] = x[..., o + H:o + 2 * H]
    return th


# ================================================================== rangos sobre `mostrados` (§3.5), vectorizados
def rangos_T(pl, T):
    """T: (K, N) puntajes totales. Puesto (1..5, 0 = fuera) de B en mostrados(argsort(−T, estable)) para cada fila."""
    T = np.atleast_2d(T)
    K = T.shape[0]
    if pl.nq == 0:
        return np.zeros((K, 0), int)
    tB = T[:, pl.y][:, pl.seg]
    jB = (pl.y - pl.off)[pl.seg]
    arriba = (T > tB) | ((T == tB) & (pl.idx < jB)[None, :])
    m_ar = np.add.reduceat((arriba & pl.man).astype(int), pl.off, axis=1)
    s_ar = np.add.reduceat((arriba & pl.syn & ~pl.man).astype(int), pl.off, axis=1)
    o_ar = np.add.reduceat((arriba & ~pl.syn & ~pl.man).astype(int), pl.off, axis=1)
    pos_resto = pl.n_man[None, :] + o_ar + np.minimum(s_ar, 2) + 1
    pos_syn = np.where(s_ar >= 2, 0, pl.n_man[None, :] + o_ar + s_ar + 1)
    pos = np.where(pl.man_B[None, :], m_ar + 1, np.where(pl.syn_B[None, :], pos_syn, pos_resto))
    return np.where((pos >= 1) & (pos <= 5), pos, 0)


def puntaje(pl, th):
    return pl.sA if th is None else pl.sA + correccion(th, pl.U)


def rangos(pl, th, eps=0.0):
    return rangos_T(pl, puntaje(pl, th) + eps * pl.bono)[0]


def rangos_eps(pl, th):
    s = puntaje(pl, th)
    return rangos_T(pl, s[None, :] + np.array(EPS)[:, None] * pl.bono[None, :])


def metricas_r(r):
    r = np.asarray(r)
    return (r == 1).astype(float), np.where(r >= 1, 1.0 / np.maximum(r, 1), 0.0), (r >= 1).astype(float)


def por_cat(pl, r):
    """Como `neurona._por_cat`: por categoría (Σ R@1, Σ RR@5, Σ R@5). Devuelve (3, ncat)."""
    a1, rr, a5 = metricas_r(r)
    return np.vstack([a1 @ pl.Cm, rr @ pl.Cm, a5 @ pl.Cm])


def cumple_piso(pc, piso):
    return bool((pc >= piso - 1e-9).all())


def cumple_campeon(pc, campeon, tol):
    return bool((pc >= campeon - tol - 1e-9).all())


def calibrar(th, pl, n_est, r_mano, piso, g_min, t_min, piso_campeon=None, tol=1, motivo=None):
    """`neurona._calibrar` con ℰ y la métrica de `mostrados`: el menor ε que cumple (a)–(e) del §8.5."""
    a_mano = r_mano == 1
    t5_mano = r_mano >= 1
    R = rangos_eps(pl, th)
    for e, r in zip(EPS, R):
        a = r == 1
        pierde, gana = a_mano & ~a, ~a_mano & a
        if pierde[n_est:].any() or pierde.sum() > RAZON_PERDIDAS * gana.sum():
            continue
        t5 = r >= 1
        sale5, entra5 = t5_mano & ~t5, ~t5_mano & t5
        if sale5[n_est:].any() or sale5.sum() > RAZON_PERDIDAS * entra5.sum():
            continue
        pc = por_cat(pl, r)
        if not cumple_piso(pc, piso):
            continue
        if int(a[n_est:].sum()) < g_min or int(a.sum()) < t_min:
            continue
        if piso_campeon is not None and not cumple_campeon(pc, piso_campeon, tol):
            if motivo is not None:
                motivo["campeon"] = True
            continue
        return e, r
    return None, None


# ================================================================== entrenadores (§7)
def paso_listnet(st, pl):
    """`neurona._paso` con el residual completo (Δw, W, b, v); el ancla es constante."""
    th = st.retador
    U = pl.U
    if "W" in th:
        Hh = np.tanh(U @ th["W"].T + th["b"])
        s = pl.sA + U @ th["dw"] + Hh @ th["v"]
    else:
        s = pl.sA + U @ th["dw"]
    e = np.exp(s - np.maximum.reduceat(s, pl.off)[pl.seg])
    pr = e / np.add.reduceat(e, pl.off)[pl.seg]
    d = pr.copy()
    d[pl.y] -= 1.0
    n = pl.nq
    g = {"dw": U.T @ d}
    if "W" in th:
        dH = np.outer(d, th["v"]) * (1 - Hh ** 2)
        g.update(v=Hh.T @ d, W=dH.T @ U, b=dH.sum(0))
    if st.adam is None:
        st.adam = {"t": 0, "m": {k: np.zeros_like(v) for k, v in th.items()},
                   "s": {k: np.zeros_like(v) for k, v in th.items()}}
    a = st.adam
    a["t"] += 1
    lr, l2 = CFG["lr"], CFG["l2"]
    for k in th:
        gk = g[k] / n + l2 * th[k]
        a["m"][k] = .9 * a["m"][k] + .1 * gk
        a["s"][k] = .999 * a["s"][k] + .001 * gk ** 2
        th[k] = th[k] - lr * (a["m"][k] / (1 - .9 ** a["t"])) / (np.sqrt(a["s"][k] / (1 - .999 ** a["t"])) + 1e-8)


def perdida_listnet(th, pl):
    """J(θ) con el término (λ/2)‖θ‖² (su gradiente es λθ, como `_paso`). Solo para la comprobación en seco."""
    s = puntaje(pl, th)
    mx = np.maximum.reduceat(s, pl.off)
    lse = mx + np.log(np.add.reduceat(np.exp(s - mx[pl.seg]), pl.off))
    return float(np.mean(lse - s[pl.y]) + CFG["l2"] / 2 * sum(float((v ** 2).sum()) for v in th.values()))


def ronda_es(st, pl_est, ancla_pc, idioma, semilla, ronda):
    """30 generaciones de (5,20)-ES (§7.2, precisiones v1.3). Devuelve el mejor hijo de la última generación."""
    rng = np.random.default_rng(h_int("p4es|%s|%d|%d" % (idioma, semilla, ronda)) % (2 ** 63))
    media, sig = st.pob
    n = media.size
    tau = 1.0 / math.sqrt(2 * n)
    lam, mu, lam2 = ES["lam"], ES["mu"], CFG["l2"]
    for _g in range(ES["generaciones"]):
        sigs = np.clip(sig * np.exp(tau * rng.standard_normal(lam)), ES["sig_min"], ES["sig_max"])
        hijos = media[None, :] + sigs[:, None] * rng.standard_normal((lam, n))
        TH = desaplanar(hijos, st.H)
        R = rangos_T(pl_est, pl_est.sA[None, :] + correccion_lote(TH, pl_est.U))
        a1, rr, a5 = metricas_r(R)
        F = rr.mean(1) - lam2 * (hijos ** 2).sum(1)
        pcs = np.stack([a1 @ pl_est.Cm, rr @ pl_est.Cm, a5 @ pl_est.Cm], 1)     # (λ, 3, ncat)
        vivo = (pcs >= ancla_pc[None] - 1e-9).all(axis=(1, 2))
        orden = np.lexsort((np.arange(lam), -F, ~vivo))
        mejores = orden[:mu]
        media = hijos[mejores].mean(0)
        sig = float(np.exp(np.log(sigs[mejores]).mean()))
        mejor = hijos[orden[0]].copy()
    st.pob = (media, sig)
    st.es_vivos_ultima = int(vivo.sum())
    return desaplanar(mejor, st.H)


# ================================================================== ciclo de vida (§8)
class Estado:
    def __init__(self, H, entrenador, idioma, semilla):
        self.H, self.entrenador, self.idioma, self.semilla = H, entrenador, idioma, semilla
        self.campeon, self.margen = None, 0.0
        self.retador = nacer(H, idioma, semilla, 0)
        self.adam = None
        self.pob = (aplanar(self.retador), ES["sigma0"])
        self.estudio, self.guardia = [], []
        self.stats = dict(rondas=0, evaluadas=0, vacias=0, juntando=0, tranquilas=0, ascensos=0, retiros=0,
                          reinicios=0, memoriza=0, divergencias=0, veto_campeon=0, sin_mejora=0, tranquila=False,
                          nuevas_desde_tranquila=0, preguntas_metidas=0)

    def reiniciar_optimizador(self):
        self.adam = None
        self.pob = (aplanar(self.retador), ES["sigma0"])


def meter(D, lista, qi, maximo, rng):
    """`neurona._meter` (por B = nodo examinado) + tope por A (§8)."""
    B, A = D.Q[qi]["B"], D.Q[qi]["A"]
    mios = [i for i, c in enumerate(lista) if D.Q[c]["B"] == B]
    for i in mios:
        if lista[i] == qi:
            lista[i] = qi
            return
    if len(mios) >= CFG["tope_nodo"]:
        lista[rng.choice(mios)] = qi
        return
    de_A = [i for i, c in enumerate(lista) if D.Q[c]["A"] == A]
    if len(de_A) >= TOPE_A:
        lista[rng.choice(de_A)] = qi
    elif len(lista) < maximo:
        lista.append(qi)
    else:
        lista[rng.randrange(maximo)] = qi


def evaluar_y_decidir(st, D, ronda):
    """`neurona._evaluar_y_decidir` con la fórmula = ancla. Devuelve el resumen de la ronda (sin métricas de Guardia)."""
    res = {"estudio": len(st.estudio), "guardia": len(st.guardia)}
    if len(st.estudio) < CFG["min_estudio"] or len(st.guardia) < CFG["min_guardia"]:
        res["fase"] = "juntando examen"
        st.stats["juntando"] += 1
        return res
    st.stats["evaluadas"] += 1
    n_est = len(st.estudio)
    pl = D.plano(st.estudio + st.guardia)
    r_mano = rangos(pl, None)
    a_mano = r_mano == 1
    piso = por_cat(pl, r_mano)
    g_mano, t_mano = int(a_mano[n_est:].sum()), int(a_mano.sum())

    campeon_ref, piso_campeon = a_mano, None
    if st.campeon is not None:
        m, r_c = calibrar(st.campeon, pl, n_est, r_mano, piso, g_mano, t_mano + 1)
        if m is None:
            st.campeon, st.margen = None, 0.0
            st.stats["retiros"] += 1
            st.stats["tranquila"] = False
            st.stats["sin_mejora"] = 0
            res["retiro"] = True
        else:
            st.margen = m
            campeon_ref = r_c == 1
            piso_campeon = por_cat(pl, r_c)
    g_ref, t_ref = int(campeon_ref[n_est:].sum()), int(campeon_ref.sum())
    res["margen"] = st.margen

    if st.stats["tranquila"]:
        if st.stats["nuevas_desde_tranquila"] < CFG["despertar"]:
            res["fase"] = "tranquila"
            st.stats["tranquilas"] += 1
            return res
        st.stats["tranquila"] = False
        st.stats["sin_mejora"] = 0

    pl_est = D.plano(st.estudio)            # v1.3: todas las preguntas de Estudio en memoria, sin currículo
    respaldo = copiar(st.retador)
    if st.entrenador == "G":
        for _ in range(CFG["pasos"]):
            paso_listnet(st, pl_est)
    else:
        ancla_pc = por_cat(pl_est, rangos(pl_est, None))
        st.retador = ronda_es(st, pl_est, ancla_pc, D.idioma, st.semilla, ronda)
    if not N._sano(st.retador):
        st.retador = respaldo if N._sano(respaldo) else nacer(st.H, D.idioma, st.semilla, st.stats["reinicios"] + 1)
        st.reiniciar_optimizador()
        st.stats["reinicios"] += 1
        st.stats["divergencias"] += 1
        res.update(fase="estudiando", divergio=True)
        return res
    a_r = rangos(pl, st.retador) == 1
    brecha = a_r[:n_est].mean() - a_r[n_est:].mean()
    brecha0 = a_mano[:n_est].mean() - a_mano[n_est:].mean()
    memoriza = bool(brecha - brecha0 > UMBRAL_MEMORIZA)
    m, r_r = None, None
    if not memoriza:
        motivo = {}
        m, r_r = calibrar(st.retador, pl, n_est, r_mano, piso, g_ref, t_ref + 1, piso_campeon, CFG["tol_campeon"],
                          motivo)
        if m is None and motivo.get("campeon"):
            res["veto_campeon"] = True
            st.stats["veto_campeon"] += 1
    if m is not None:
        st.campeon, st.margen = copiar(st.retador), m
        st.stats["ascensos"] += 1
        st.stats["sin_mejora"] = 0
        res.update(fase="ascenso", margen=m)
    else:
        st.stats["sin_mejora"] += 1
        res["fase"] = "estudiando"
        if memoriza:
            st.stats["memoriza"] += 1
            st.retador = copiar(st.campeon) if st.campeon is not None else \
                nacer(st.H, D.idioma, st.semilla, st.stats["reinicios"] + 1)
            st.reiniciar_optimizador()
            st.stats["reinicios"] += 1
            res["reinicio"] = True
        if st.stats["sin_mejora"] >= CFG["paciencia"]:
            st.stats["tranquila"] = True
            st.stats["nuevas_desde_tranquila"] = 0
            res["fase"] = "tranquila (techo)"
    return res


def simular(D, brazo, semilla, rondas_max=None):
    H, entrenador = int(brazo[1:]), brazo[0]
    st = Estado(H, entrenador, D.idioma, semilla)
    assert (rangos(D.plano(range(len(D.Q))), st.retador) == np.array([q["r_ancla"] for q in D.Q])).all(), \
        "el retador recién nacido no ordena igual que el ancla"
    log, t_ini = [], time.time()
    grupos = [D.orden_B[i:i + CFG["nodos"]] for i in range(0, len(D.orden_B), CFG["nodos"])]
    for ronda, nodos in enumerate(grupos, 1):
        if rondas_max is not None and ronda > rondas_max:
            break
        t0 = time.time()
        st.stats["rondas"] += 1
        rng = random.Random(h_int("p4meter|%s|%d" % (D.idioma, ronda)))
        listas = [[qi for qi in D.por_B.get(B, []) if D.Q[qi]["parte"] != "validacion"][:CFG["preguntas"]]
                  for B in nodos]
        orden = [qs[r] for r in range(CFG["preguntas"]) for qs in listas if r < len(qs)]
        nE = nG = 0
        for qi in orden:
            if D.Q[qi]["parte"] == "guardia":
                meter(D, st.guardia, qi, CFG["max_guardia"], rng)
                nG += 1
            else:
                meter(D, st.estudio, qi, CFG["max_estudio"], rng)
                nE += 1
        st.stats["preguntas_metidas"] += nE + nG
        st.stats["nuevas_desde_tranquila"] += nE + nG
        if nE + nG == 0:                               # v1.3: ronda vacía, no se llama a _evaluar_y_decidir
            st.stats["vacias"] += 1
            log.append({"ronda": ronda, "fase": "vacía"})
            continue
        res = evaluar_y_decidir(st, D, ronda)
        res.update(ronda=ronda, nuevas_E=nE, nuevas_G=nG, t_s=round(time.time() - t0, 4))
        log.append(res)
    return st, log, time.time() - t_ini


def servido_rangos(D, ids, campeon, margen):
    pl = D.plano(ids)
    return rangos(pl, campeon, margen) if campeon is not None else rangos(pl, None)


def a_lista(th):
    return {k: v.tolist() for k, v in th.items()} if th is not None else None


def de_lista(d):
    return {k: np.array(v, float) for k, v in d.items()} if d is not None else None


# ================================================================== candado de intento único (§12–§13)
def en_git(ruta):
    rel = os.path.relpath(ruta, RAIZ)
    p = subprocess.run(["git", "-C", RAIZ, "log", "--all", "--format=%H", "--", rel], capture_output=True, text=True)
    return bool(p.stdout.strip())


def candado(ruta):
    if os.path.exists(ruta) or en_git(ruta):
        raise SystemExit("CANDADO: %s ya existe (en disco o en git). Un solo intento: no se repite." % ruta)


def ruta_brazo(idioma, brazo, semilla):
    return os.path.join(BRAZOS_DIR, idioma, "%s_s%d.json" % (brazo, semilla))


def cmd_correr(idioma, brazos=()):
    brazos = list(brazos) or list(BRAZOS)
    assert all(b in BRAZOS for b in brazos)
    destinos = [(b, s, ruta_brazo(idioma, b, s)) for b in brazos for s in SEMILLAS]
    for _b, _s, r in destinos:
        candado(r)
    D = Datos(idioma)
    hc = huellas_codigo()
    os.makedirs(os.path.join(BRAZOS_DIR, idioma), exist_ok=True)
    val = D.validacion
    for b, s, r in destinos:
        st, log, t = simular(D, b, s)
        r_val = servido_rangos(D, val, st.campeon, st.margen)
        ev = [x for x in log if "t_s" in x and x.get("fase") not in ("juntando examen", "vacía")]
        out = {"protocolo": "PROTOCOLO_PASO4.md " + VERSION, "idioma": idioma, "brazo": b, "H": int(b[1:]),
               "entrenador": "gradiente ListNet" if b[0] == "G" else "(5,20)-ES", "semilla": s,
               "sha_examen": D.sha_examen, "sha_base_W": D.sha_base, "huellas_codigo": hc,
               "huellas_heredadas": D.huellas, "stats": st.stats, "campeon": a_lista(st.campeon),
               "margen": st.margen if st.campeon is not None else None,
               "memoria_final": {"estudio": st.estudio, "guardia": st.guardia},
               "validacion": {"preguntas": val, "rangos_servido": r_val.tolist(),
                              "doc_B_huella": [hashlib.sha256(D.Q[i]["doc_B"].encode()).hexdigest()[:16]
                                               for i in val]},
               "rondas": log, "t_total_s": round(t, 2),
               "t_ronda_evaluada_max_s": max([x["t_s"] for x in ev], default=0.0)}
        tmp = r + ".tmp"
        json.dump(out, open(tmp, "w"), ensure_ascii=False)
        os.replace(tmp, r)
        print(idioma, b, s, "hecho en %.1f s" % t, flush=True)


# ================================================================== 4A.1b: en seco
def cmd_seco(idioma, rondas=30):
    """Comprueba que corre, sin mirar cifras: asserts de exactitud y tiempos. No escribe en el repositorio."""
    rondas = int(rondas)
    D = Datos(idioma)
    pl = D.plano(range(len(D.Q)))
    rng = np.random.default_rng(1)
    # 1. rango vectorizado == C.mostrados con θ al azar, para cada H (con ε)
    for H in HS:
        th = nacer(H, idioma, 1, 0)
        for k in th:
            th[k] = th[k] + rng.normal(0, .5, th[k].shape)
        for e in (0.0, 0.5):
            T = puntaje(pl, th) + e * pl.bono
            rv = rangos_T(pl, T)[0]
            for qn, q in enumerate(D.Q[:400]):
                t = T[pl.off[qn]:pl.off[qn] + q["k"]]
                tipos = ["manual" if D.man[q["off"] + j] else ("sinonimo_explicito" if D.syn[q["off"] + j] else "x")
                         for j in range(q["k"])]
                ref = XJ.puesto_servido(list(np.argsort(-t, kind="stable")), tipos, q["jB"], True)
                assert ref == rv[qn], (H, e, qn)
    # 2. gradiente analítico == diferencias finitas (H = 6, 40 preguntas de Estudio)
    est = [q["i"] for q in D.Q if q["parte"] == "estudio"][:40]
    p40 = D.plano(est)
    th = nacer(6, idioma, 1, 0)
    th["v"] = rng.normal(0, .3, 6)
    th["dw"] = rng.normal(0, .1, th["dw"].shape)

    class _S:
        pass
    s0 = _S()
    s0.retador, s0.adam = copiar(th), None
    U, d = p40.U, None
    Hh = np.tanh(U @ th["W"].T + th["b"])
    s = p40.sA + U @ th["dw"] + Hh @ th["v"]
    e = np.exp(s - np.maximum.reduceat(s, p40.off)[p40.seg])
    pr = e / np.add.reduceat(e, p40.off)[p40.seg]
    d = pr.copy()
    d[p40.y] -= 1
    dH = np.outer(d, th["v"]) * (1 - Hh ** 2)
    g = {"dw": U.T @ d, "v": Hh.T @ d, "W": dH.T @ U, "b": dH.sum(0)}
    for k in g:
        g[k] = g[k] / p40.nq + CFG["l2"] * th[k]
    for k in ("dw", "W", "b", "v"):
        flat = th[k].ravel()
        for j in (0, flat.size // 2, flat.size - 1):
            a, b_ = copiar(th), copiar(th)
            a[k].ravel()[j] += 1e-6
            b_[k].ravel()[j] -= 1e-6
            num = (perdida_listnet(a, p40) - perdida_listnet(b_, p40)) / 2e-6
            assert abs(num - g[k].ravel()[j]) < 1e-5 * max(1, abs(num)), (k, j, num, g[k].ravel()[j])
    # 3. cada brazo corre las primeras `rondas` rondas (semilla 2711); solo tiempos y que el estado sea sano
    tiempos = {}
    for b in BRAZOS:
        st, log, t = simular(D, b, SEMILLAS[0], rondas)
        assert st.campeon is None or N._sano(st.campeon)
        # el entrenamiento llegó a ejecutarse y movió al retador (no se mira ninguna cifra de examen)
        assert any(x.get("fase") in ("estudiando", "ascenso", "tranquila (techo)") for x in log), b
        assert float(np.abs(aplanar(st.retador) - aplanar(nacer(st.H, idioma, SEMILLAS[0], 0))).max()) > 0 \
            or st.stats["reinicios"] > 0, b
        ev = [x["t_s"] for x in log if "t_s" in x and x.get("fase") not in ("juntando examen", "vacía")]
        tiempos[b] = {"t_total_s": round(t, 1), "rondas_con_decision": len(ev),
                      "t_ronda_max_s": round(max(ev, default=0), 3)}
        servido_rangos(D, D.validacion, st.campeon, st.margen)   # corre; no se mira
    print(json.dumps({"seco": "OK", "idioma": idioma, "rondas": rondas, "preguntas": len(D.Q),
                      "t_carga_s": round(D.t_carga, 1), "tiempos": tiempos}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "correr":
        cmd_correr(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "seco":
        cmd_seco(sys.argv[2], *(sys.argv[3:4]))
    else:
        raise SystemExit(__doc__)
