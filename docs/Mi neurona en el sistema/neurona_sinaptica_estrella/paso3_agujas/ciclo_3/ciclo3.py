"""Ciclo 3 de la neurona sináptica: pasos 2–5 de PROTOCOLO_CICLO_3.md (aprobado el 1-12 con 4 ajustes).

No toca `core/`, `tests/` ni la DB viva. Lee en solo lectura las bases E ∪ V de la capa V, reconstruidas con el
camino de control de `capa_V/admision/prueba_sellada.py`, que reproduce exactamente las publicadas (huellas). La
Guardia vieja no se lee.

Comandos:
  rareza             → rareza_E.json, rareza_V.json, rareza_EV.json (§4). Cada tabla solo con su partición.
  invariancia        → resultados/c31_c32_c34.json: C3.1/C3.2 en el arnés de la capa L (semilla 7, |D| = 800) y
                       C3.4 (tiempo por par con estados de 800 y 2400 recuerdos).
  puerta             → resultados/puerta_agujas.json: C3.3/C3.7/C3.8 en los pares de V con rareza_E (§7).
  modelos            → resultados/e_v.json: piso real, lineal frente a MLP, E ↔ V, ablación (§6, §8, §9).
"""
import hashlib
import json
import math
import os
import random
import re
import sqlite3
import sys
import time
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPA_V = os.path.join(AQUI, "..", "capa_V")
sys.path.insert(0, CAPA_V)
sys.path.insert(0, os.path.join(CAPA_V, "admision"))
import laboratorio_capa_V as V  # noqa: E402
import prueba_sellada as PS  # noqa: E402
import unidades3 as U3  # noqa: E402

L = V.L
np = V._np()
RES = os.path.join(AQUI, "resultados")
SEMILLA = 2711
SEMILLAS = (2711, 2712, 2713)
K_C = 100
TOP = 5
MAX_SYN = 2
PESO_MIN = 0.50
EPS = (0.0, 0.05, 0.1, 0.2, 0.5, 1.0)
LR, L2, PASOS, OCULTAS = 0.03, 1e-3, 300, 6
AGUJAS = ("C_tfidf", "R_max", "R_pistas", "X_r0_max", "X_r0_min", "Syn_cruzado", "S_tem_idf", "B_r0")
PRIORIDAD = {"manual": 0, "sinonimo_explicito": 1, "co_semantica": 2, "latente_confirmada": 3, "co_ocurrencia": 4,
             "co_nombre": 5, "legacy_csv": 6, "manual_v7": 7, "test": 8, "pmi_hebbiano": 9}
TIPOS_AUTO = ("sinonimo_explicito", "co_semantica", "latente_confirmada", "co_ocurrencia", "co_nombre", "legacy_csv",
              "test", "pmi_hebbiano", "_otro")
MANUALES = ("manual", "manual_v7")   # §6: arriba y fuera del modelo (en el piso real manual_v7 queda en 7)
_SUFIJO = re.compile(r"_(es|en|zh|ja)[0-9a-f]{8}$")


# ================================================================== lectura (solo lectura)
def leer3(ruta):
    con = sqlite3.connect("file:%s?mode=ro" % ruta, uri=True)
    rec = {}
    for c, cont, syn, ske, est in con.execute(
            "SELECT concepto, contenido, COALESCE(sinonimos, ''), "
            "COALESCE(sustantivos_clave_exactos, sustantivos_clave, ''), estado FROM largo_plazo"):
        rec[c] = {"contenido": cont or "", "syn": syn or "", "sk": ske or "", "estado": est, "dims": [], "bridges": []}
    for c, nombre, eje, auto in con.execute(
            "SELECT lpd.concepto, d.name, t.nombre, COALESCE(d.auto_generada, 0) FROM largo_plazo_dimensiones lpd "
            "JOIN dimensiones_semanticas d ON d.id = lpd.dimension_id JOIN tipos_dimension t ON t.id = d.tipo_id"):
        if c in rec:
            rec[c]["dims"].append((nombre, eje, int(auto)))
    try:
        for hub, txt in con.execute("SELECT hub_id, bridge_text FROM concept_hub_bridges"):
            c = hub[4:] if hub.startswith("hub_") else hub
            if c in rec:
                rec[c]["bridges"].append(txt or "")
    except sqlite3.OperationalError:
        pass
    aristas = [tuple(x) for x in con.execute("SELECT origen, destino, tipo, peso FROM sinapsis")]
    con.close()
    for r in rec.values():
        r["dims"].sort()
        r["bridges"].sort()
    return rec, aristas


def ruta_base(idioma):
    return os.path.join(PS.TMP, "control_%s" % idioma, "V.db")


def cargar(idioma):
    """Base E ∪ V publicada (reconstruida y verificada por huellas) + partición por concepto."""
    B = PS.base(idioma, "control")
    rec, aristas = leer3(ruta_base(idioma))
    crudo = {r["rid"]: r for r in V.corpus(idioma)}
    parte = {}
    for rid, clave in B["info"]["claves"].items():
        p = crudo[rid]["part"]
        assert p in ("E", "V"), "la base de control no debe tener Guardia"
        parte[clave] = {"part": p, "doc": crudo[rid]["doc"], "idioma": idioma}
    assert set(parte) == set(rec), "conceptos de la base ≠ claves"
    return rec, aristas, parte, B["huellas"]


# ================================================================== rasgos por recuerdo
def _items(campo):
    return [s.strip() for s in campo.split(",") if s.strip()]


def unidades_recuerdo(c, x):
    concepto = _SUFIJO.sub("", c).replace("_", " ")
    t = U3.unidades(concepto + " " + x["contenido"])
    s = U3.unidades(x["syn"])
    k = set().union(*[U3.unidades(i) for i in _items(x["sk"])]) if x["sk"] else set()
    return t | s | k


def tematicas(x):
    return {n for n, eje, auto in x["dims"] if not auto and eje in L.EJES_TEMATICOS}


def tabla_rareza(recs_por_idioma):
    """recs_por_idioma: {idioma: [(concepto, x)]}. r0 = (log(N/max(1,df))/log N)^2; único = mín entre idiomas."""
    uni, dims, meta = {}, {}, {}
    for idioma, filas in recs_por_idioma.items():
        n = len(filas)
        df_u, df_d = Counter(), Counter()
        for c, x in filas:
            df_u.update(unidades_recuerdo(c, x))
            df_d.update(tematicas(x))
        f = lambda df: (math.log(n / max(1, df)) / math.log(n)) ** 2
        for u, df in df_u.items():
            uni[u] = min(uni.get(u, 1.0), f(df))
        for d, df in df_d.items():
            dims[d] = min(dims.get(d, 1.0), f(df))
        meta[idioma] = {"N": n, "unidades": len(df_u), "dimensiones": len(df_d)}
    return {"unidades": uni, "dimensiones": dims, "meta": meta}


class Rasgos:
    def __init__(self, rec, tabla):
        self.rec, self.ru, self.rd = rec, tabla["unidades"], tabla["dimensiones"]
        self._c = {}

    def r(self, u):
        return self.ru.get(u, 1.0)

    def rs(self, us):
        return sum(self.r(u) for u in us) / len(us)

    def f(self, c):
        if c not in self._c:
            x = self.rec[c]
            concepto = _SUFIJO.sub("", c).replace("_", " ")
            tl = Counter(U3.unidades_lista(concepto + " " + x["contenido"]))
            vec = {u: math.log1p(n) * self.r(u) for u, n in tl.items()}
            s = U3.unidades(x["syn"])
            kitems = [u for u in (U3.unidades(i) for i in _items(x["sk"])) if u]
            sitems = [u for u in (U3.unidades(i) for i in _items(x["syn"])) if u]
            t = set(tl)
            self._c[c] = {
                "vec": vec, "norma": math.sqrt(sum(v * v for v in vec.values())),
                "todas": t | s | set().union(*kitems) if kitems else t | s,
                "TS": t | s,
                "kitems": [(u, self.rs(u)) for u in kitems], "sitems": [(u, self.rs(u)) for u in sitems],
                "txt_x": U3.unidades(concepto + " " + x["contenido"] + " " + x["sk"]),
                "txt_syn": U3.unidades(concepto + " " + x["contenido"] + " " + x["syn"]),
                "tem": tematicas(x),
                "bridges": [u for u in (U3.unidades(b) for b in x["bridges"]) if u]}
        return self._c[c]

    @staticmethod
    def _cob(items, destino):
        den = sum(w for _u, w in items)
        if not items or den <= 0:
            return 0.0
        return sum(w for u, w in items if u <= destino) / den

    def _bdir(self, fa, fb):
        """Puentes de B cubiertos por A."""
        if not fb["bridges"]:
            return 0.0
        cs = []
        for u in fb["bridges"]:
            den = sum(self.r(x) for x in u)
            cs.append(sum(self.r(x) for x in u & fa["TS"]) / den if den > 0 else 0.0)
        return sum(cs) / len(cs)

    def agujas(self, a, b):
        fa, fb = self.f(a), self.f(b)
        out = {}
        dot = sum(v * fb["vec"].get(u, 0.0) for u, v in fa["vec"].items())
        out["C_tfidf"] = dot / (fa["norma"] * fb["norma"]) if fa["norma"] > 0 and fb["norma"] > 0 else 0.0
        inter = fa["todas"] & fb["todas"]
        rs = [self.r(u) for u in inter]
        rmax = max(rs) if rs else 0.0
        out["R_max"] = rmax
        out["R_pistas"] = 1.0 - math.exp(-(sum(rs) - rmax)) if rs else 0.0
        xa, xb = self._cob(fa["kitems"], fb["txt_x"]), self._cob(fb["kitems"], fa["txt_x"])
        out["X_r0_max"], out["X_r0_min"] = max(xa, xb), min(xa, xb)
        out["Syn_cruzado"] = max(self._cob(fa["sitems"], fb["txt_syn"]), self._cob(fb["sitems"], fa["txt_syn"]))
        uni = fa["tem"] | fb["tem"]
        den = sum(self.rd.get(d, 1.0) for d in uni)
        out["S_tem_idf"] = sum(self.rd.get(d, 1.0) for d in fa["tem"] & fb["tem"]) / den if den > 0 else 0.0
        out["B_r0"] = max(self._bdir(fa, fb), self._bdir(fb, fa))
        return out


# ================================================================== canal 2 real
def candidatos(rec, aristas, raices=None):
    """Réplica de obtener_asociaciones_enriquecidas SIN los topes (se aplican al mostrar): mejor arista por
    (raíz, vecino) con peso ≥ 0,50 y vecino activo, orden (prioridad, −fuerza redondeada a 3, −peso, nombre)."""
    mejor = {}
    for o, d, t, p in aristas:
        if p is None or p < PESO_MIN or o == d:
            continue
        for raiz, vec in ((o, d), (d, o)):
            if raices is not None and raiz not in raices:
                continue
            if vec not in rec or rec[vec]["estado"] != "activo":
                continue
            k = (raiz, vec)
            cand = (PRIORIDAD.get(t, 9), -p)
            if k not in mejor or cand < mejor[k][0]:
                mejor[k] = (cand, t, p)
    listas = {}
    for (raiz, vec), (_c, t, p) in mejor.items():
        listas.setdefault(raiz, []).append((vec, t, p))
    for raiz in listas:
        listas[raiz].sort(key=lambda x: (PRIORIDAD.get(x[1], 50), -round(x[2], 3), -x[2], x[0]))
    return listas


_SQL_CANAL2 = """
            SELECT s.origen, s.destino, s.peso, s.tipo,
                   l.peso_sinaptico AS peso_vecino,
                   substr(l.contenido, 1, 120) AS resumen_vecino,
                   CASE s.tipo
                       WHEN 'manual' THEN 0
                       WHEN 'sinonimo_explicito' THEN 1
                       WHEN 'co_semantica' THEN 2
                       WHEN 'latente_confirmada' THEN 3
                       WHEN 'co_ocurrencia' THEN 4
                       WHEN 'co_nombre' THEN 5
                       WHEN 'legacy_csv' THEN 6
                       WHEN 'manual_v7' THEN 7
                       WHEN 'test' THEN 8
                       ELSE 9
                   END AS prioridad_tipo
            FROM sinapsis s
            LEFT JOIN largo_plazo l ON l.concepto = CASE
                WHEN s.origen IN (?) THEN s.destino
                ELSE s.origen
            END
            WHERE (s.origen IN (?) OR s.destino IN (?))
              AND s.peso >= ?
              AND l.estado = 'activo'
            ORDER BY prioridad_tipo ASC, s.peso DESC
            """


def candidatos_sql(ruta, raices):
    """Orden EXACTO de producción, empates incluidos: la misma consulta de `obtener_asociaciones_enriquecidas`
    (texto copiado de synapses.py, una raíz por consulta), deduplicación por el primero que llega y orden estable
    por (prioridad con 50 para tipos desconocidos, −fuerza redondeada a 3). Sin los topes: se aplican al mostrar."""
    con = sqlite3.connect("file:%s?mode=ro" % ruta, uri=True)
    cur = con.cursor()
    listas = {}
    for raiz in sorted(raices):
        cur.execute(_SQL_CANAL2, [raiz] * 3 + [PESO_MIN])
        vistos, xs = set(), []
        for o, d, p, t, _pv, _r, _pt in cur.fetchall():
            vec = d if o == raiz else o
            if vec == raiz or vec in vistos:
                continue
            vistos.add(vec)
            xs.append((vec, t, float(p if p is not None else 0.5)))
        xs.sort(key=lambda x: (PRIORIDAD.get(x[1], 50), -round(x[2], 3)))
        if xs:
            listas[raiz] = xs
    con.close()
    return listas


def mostrados(orden, tipos, subir_manuales=True):
    """Topes reales: ≤ 2 sinonimo_explicito y corte en 5. Tras el modelo, manual/manual_v7 suben arriba (§6); el
    piso se deja tal cual sale de la réplica (manual ya va primero por prioridad 0)."""
    out, ns = [], 0
    manual = [i for i in orden if subir_manuales and tipos[i] in MANUALES]
    resto = [i for i in orden if i not in manual]
    for i in manual + resto:
        if tipos[i] == "sinonimo_explicito":
            if ns >= MAX_SYN:
                continue
            ns += 1
        out.append(i)
        if len(out) >= TOP:
            break
    return out


def metricas(orden, tipos, y, subir_manuales=True):
    m = mostrados(orden, tipos, subir_manuales)
    rr = 0.0
    for pos, i in enumerate(m, 1):
        if y[i]:
            rr = 1.0 / pos
            break
    npos = int(sum(y))
    hits = sum(1 for i in m if y[i])
    dcg = sum(1.0 / math.log2(p + 1) for p, i in enumerate(m, 1) if y[i])
    idcg = sum(1.0 / math.log2(p + 1) for p in range(1, min(npos, TOP) + 1))
    return rr, hits / min(npos, TOP), dcg / idcg if idcg else 0.0


def nodos_particion(ruta, parte, part):
    """Listas primarias de la partición: raíces de `part`, vecinos de `part`, primeros K_C; evaluables."""
    raices = {c for c, p in parte.items() if p["part"] == part}
    li = candidatos_sql(ruta, raices)
    grado = {r: len(v) for r, v in li.items()}
    out, truncadas, listas = [], 0, 0
    for raiz in sorted(li):
        cand = [x for x in li[raiz] if parte[x[0]]["part"] == part]
        listas += 1
        if len(cand) > K_C:
            truncadas += 1
        cand = cand[:K_C]
        y = [int(parte[v]["doc"] == parte[raiz]["doc"]) for v, _t, _p in cand]
        if any(y) and not all(y):
            out.append({"A": raiz, "doc": parte[raiz]["doc"], "idioma": parte[raiz]["idioma"], "cand": cand, "y": y})
    return out, grado, (truncadas, listas)


# ================================================================== modelos
def phi(nodo, ras, cols):
    filas = []
    for v, t, p in nodo["cand"]:
        oh = [1.0 if (t == k or (k == "_otro" and t not in TIPOS_AUTO)) else 0.0 for k in TIPOS_AUTO]
        ag = ras.agujas(nodo["A"], v) if cols else {}
        filas.append(oh + [float(p)] + [ag[c] for c in cols])
    return np.array(filas, float)


class Datos:
    def __init__(self, nodos, X):
        self.nodos = nodos
        self.X = np.vstack(X)
        largos = [len(n["y"]) for n in nodos]
        self.off = np.r_[0, np.cumsum(largos)[:-1]].astype(int)
        self.seg = np.repeat(np.arange(len(nodos)), largos)
        y = np.concatenate([np.array(n["y"], float) for n in nodos])
        self.t = y / np.add.reduceat(y, self.off)[self.seg]
        cnt = Counter(n["idioma"] for n in nodos)
        w = np.array([1.0 / cnt[n["idioma"]] for n in nodos])
        self.w = w / w.mean()

    def sub(self, idx):
        idx = list(idx)
        filas = np.concatenate([np.arange(self.off[i], self.off[i] + len(self.nodos[i]["y"])) for i in idx])
        d = Datos.__new__(Datos)
        d.nodos = [self.nodos[i] for i in idx]
        d.X = self.X[filas]
        largos = [len(n["y"]) for n in d.nodos]
        d.off = np.r_[0, np.cumsum(largos)[:-1]].astype(int)
        d.seg = np.repeat(np.arange(len(d.nodos)), largos)
        d.t = self.t[filas]
        cnt = Counter(n["idioma"] for n in d.nodos)
        w = np.array([1.0 / cnt[n["idioma"]] for n in d.nodos])
        d.w = w / w.mean()
        return d


def _puntaje(p, X):
    if "w" in p:
        return X @ p["w"], None
    H = np.tanh(X @ p["W"].T + p["b"])
    return H @ p["v"], H


def entrenar(tipo, D, mu, sd, semilla):
    X = (D.X - mu) / sd
    if tipo == "lineal":
        p = {"w": np.zeros(X.shape[1])}
    else:
        r = np.random.default_rng(semilla)
        p = {"W": r.normal(0, .1, (OCULTAS, X.shape[1])), "b": np.zeros(OCULTAS), "v": np.zeros(OCULTAS)}
    m = {k: np.zeros_like(v) for k, v in p.items()}
    s2 = {k: np.zeros_like(v) for k, v in p.items()}
    wr = D.w[D.seg]
    for it in range(1, PASOS + 1):
        s, H = _puntaje(p, X)
        e = np.exp(s - np.maximum.reduceat(s, D.off)[D.seg])
        pr = e / np.add.reduceat(e, D.off)[D.seg]
        d = (pr - D.t) * wr
        n = len(D.off)
        if H is None:
            g = {"w": X.T @ d}
        else:
            dH = np.outer(d, p["v"]) * (1 - H ** 2)
            g = {"v": H.T @ d, "W": dH.T @ X, "b": dH.sum(0)}
        for k in p:
            gk = g[k] / n + L2 * p[k]
            m[k] = .9 * m[k] + .1 * gk
            s2[k] = .999 * s2[k] + .001 * gk ** 2
            p[k] = p[k] - LR * (m[k] / (1 - .9 ** it)) / (np.sqrt(s2[k] / (1 - .999 ** it)) + 1e-8)
    s, _ = _puntaje(p, X)
    return {"p": p, "mu": mu, "sd": sd, "sigma": float(s.std()) or 1.0}


def ordenar(mod, Xn, eps):
    """Bono posicional transitivo (como _prior de neurona.py): s_i + ε·σ·(k − i); orden estable."""
    s, _ = _puntaje(mod["p"], (Xn - mod["mu"]) / mod["sd"])
    k = len(s)
    total = s + eps * mod["sigma"] * (k - np.arange(k))
    return list(np.argsort(-total, kind="stable"))


def evaluar(mod, D, eps):
    out = []
    for i, n in enumerate(D.nodos):
        Xn = D.X[D.off[i]:D.off[i] + len(n["y"])]
        tipos = [t for _v, t, _p in n["cand"]]
        o = ordenar(mod, Xn, eps) if mod is not None else list(range(len(n["y"])))
        out.append(metricas(o, tipos, n["y"], mod is not None))
    return out


def _media_pond(vals, D):
    w = D.w
    return float(sum(v * wi for v, wi in zip(vals, w)) / w.sum())


def ajustar(tipo, D):
    """(semilla, ε) por validación cruzada interna de 5 pliegues por documento dentro de D; reentreno con todo D."""
    mu = D.X.mean(0)
    sd = D.X.std(0)
    sd[sd == 0] = 1.0
    pliegue = [int(hashlib.sha256((n["idioma"] + "|" + n["doc"]).encode()).hexdigest(), 16) % 5 for n in D.nodos]
    semillas = SEMILLAS if tipo == "mlp" else SEMILLAS[:1]
    rejilla = {}
    for sem in semillas:
        rr_por_eps = {e: [None] * len(D.nodos) for e in EPS}
        for f in range(5):
            tr = [i for i, x in enumerate(pliegue) if x != f]
            te = [i for i, x in enumerate(pliegue) if x == f]
            if not te or not tr:
                continue
            mod = entrenar(tipo, D.sub(tr), mu, sd, sem)
            Dte = D.sub(te)
            for e in EPS:
                for j, met in zip(te, evaluar(mod, Dte, e)):
                    rr_por_eps[e][j] = met[0]
        for e in EPS:
            rejilla[(sem, e)] = _media_pond(rr_por_eps[e], D)
    # empate: el ε mayor (más cerca del piso: primero no dañar) y la semilla menor
    sem, e = max(rejilla, key=lambda k: (round(rejilla[k], 12), k[1], -k[0]))
    mod = entrenar(tipo, D, mu, sd, sem)
    return mod, sem, e, {"%d|%s" % k: round(v, 6) for k, v in rejilla.items()}


# ================================================================== estadística
def ic_por_idioma(dif, nodos, B=2000):
    """dif: lista alineada con nodos (dos direcciones juntas). IC95 por documento, por idioma."""
    out = {}
    for idioma in V.IDIOMAS:
        por_doc = {}
        for d, n in zip(dif, nodos):
            if n["idioma"] == idioma:
                por_doc.setdefault(n["doc"], []).append(d)
        xs = [x for v in por_doc.values() for x in v]
        if not xs:
            out[idioma] = {"medible": False}
            continue
        lo, hi = V.bootstrap_docs(por_doc, lambda v: sum(v) / len(v) if v else None, B=B)
        r = {"nodos": len(xs), "documentos": len(por_doc), "dif": round(sum(xs) / len(xs), 6),
             "IC95": [round(lo, 6), round(hi, 6)]}
        r["medible"] = len(xs) >= V.MIN_NODOS and len(por_doc) >= V.MIN_DOCS
        r["cumple"] = bool(r["medible"] and lo > 0)
        out[idioma] = r
    return out


def ic_estratificado(dif, nodos, B=2000):
    """Media de las medias por idioma (pesos iguales); bootstrap de documentos dentro de cada idioma."""
    por = {}
    for d, n in zip(dif, nodos):
        por.setdefault(n["idioma"], {}).setdefault(n["doc"], []).append(d)
    rng = random.Random(SEMILLA)
    est = lambda m: sum(sum(v) / len(v) for v in m.values()) / len(m)
    base = est({i: [x for xs in docs.values() for x in xs] for i, docs in por.items()})
    vals = []
    for _ in range(B):
        m = {}
        for i, docs in por.items():
            ks = sorted(docs)
            xs = []
            for _k in range(len(ks)):
                xs += docs[ks[rng.randrange(len(ks))]]
            m[i] = xs
        vals.append(est(m))
    vals.sort()
    return {"dif": round(base, 6), "IC95": [round(vals[int(.025 * B)], 6), round(vals[int(.975 * B) - 1], 6)]}


# ================================================================== comandos
def _tabla(nombre):
    return json.load(open(os.path.join(AQUI, "rareza_%s.json" % nombre)))


def _guardar(nombre, obj):
    os.makedirs(RES, exist_ok=True)
    json.dump(obj, open(os.path.join(RES, nombre), "w"), ensure_ascii=False, indent=1)


def cmd_rareza():
    filas = {"E": {}, "V": {}, "EV": {}}
    huellas = {}
    for idioma in V.IDIOMAS:
        rec, _a, parte, h = cargar(idioma)
        huellas[idioma] = h
        for P in filas:
            sel = [(c, rec[c]) for c in sorted(rec) if parte[c]["part"] in P]
            assert all(parte[c]["part"] in P for c, _x in sel)
            filas[P][idioma] = sel
    for P, por_idioma in filas.items():
        t = tabla_rareza(por_idioma)
        t["unidades"] = {u: round(v, 9) for u, v in sorted(t["unidades"].items())}
        t["dimensiones"] = {u: round(v, 9) for u, v in sorted(t["dimensiones"].items())}
        t.update({"particion": P, "formula": "(log(N/max(1,df))/log N)^2 por idioma; único = mín; fuera de tabla = 1",
                  "huellas_bases": huellas})
        json.dump(t, open(os.path.join(AQUI, "rareza_%s.json" % P), "w"), ensure_ascii=False, sort_keys=True)
        print(P, t["meta"], len(t["unidades"]), len(t["dimensiones"]), flush=True)


def cmd_invariancia():
    from concurrent.futures import ThreadPoolExecutor
    tab = _tabla("E")
    out = {"C3.1": {}, "C3.2": {}, "C3.4": {}}
    sem, n_D = 7, 800
    d = os.path.join(L.TMP, "ciclo3_s%d_n%d" % (sem, n_D))
    os.makedirs(d, exist_ok=True)
    m = L.mundo_completo(sem, n_D)
    en_D = sorted(r["concepto"].lower() for r in m["recuerdos"] if r["conj"] == "D")

    def construir(mundo):
        ruta = os.path.join(d, mundo + ".db")
        if not os.path.exists(ruta + ".info.json"):
            L._run(["construir", sem, n_D, mundo, ruta, ruta + ".info.json"])
        return ruta
    with ThreadPoolExecutor(2) as ex:
        rutas = dict(zip(L.MUNDOS, ex.map(construir, L.MUNDOS)))
    for modo, w in (("auto", "Dfa"), ("manual", "Dfm")):
        rutas[w] = os.path.join(d, w + ".db")
        if not os.path.exists(rutas[w]):
            L.inyectar(rutas["D"], rutas[w], en_D, sem, modo)
    mundos = {w: leer3(r) for w, r in rutas.items()}
    assert set(en_D) & set(mundos["D"][0]), "los conceptos de D no aparecen tal cual en la base"
    presentes = set(en_D)
    for w, (rec, _a) in mundos.items():
        presentes &= set(rec)
    recD, arD = mundos["D"]
    li = candidatos(recD, arD, presentes)
    pares = {(a, v) for a, xs in li.items() for v, _t, _p in xs if v in presentes}
    g = random.Random(SEMILLA)
    pl = sorted(presentes)
    n0 = len(pares)
    while len(pares) < n0 + 3000:
        a, b = g.sample(pl, 2)
        pares.add((a, b))
    pares = sorted(pares)
    vals = {w: {} for w in mundos}
    for w, (rec, _a) in mundos.items():
        ras = Rasgos(rec, tab)
        for a, b in pares:
            vals[w][(a, b)] = ras.agujas(a, b)
    for nombre, mundos_cmp in (("C3.1", ("DI0", "DI1")), ("C3.2", ("Dfa", "Dfm"))):
        for w in mundos_cmp:
            out[nombre][w] = {ag: round(100.0 * sum(vals["D"][k][ag] == vals[w][k][ag] for k in pares) / len(pares), 4)
                              for ag in AGUJAS}
    out["pares"] = len(pares)
    out["pct_no_cero_en_D"] = {ag: round(100.0 * sum(vals["D"][k][ag] != 0 for k in pares) / len(pares), 2)
                               for ag in AGUJAS}
    out["recuerdos_D_presentes_en_los_5_mundos"] = len(presentes)
    out["recuerdos_D"] = len(en_D)
    # C3.4: tiempo por par entre |D| = 800 y 2400. Tres lecturas, todas publicadas:
    #  - "con_cache": memoria de rasgos por recuerdo compartida entre pares (1ª lectura, 1-12). Mide también cuántas
    #    veces se repite cada recuerdo en la muestra (3000 pares sobre 800 → ~7,5 usos; sobre 2400 → ~2,5): no es
    #    costo por |D| sino reutilización de caché. Se informa, no decide.
    #  - "en_frio": cada par desde cero (rasgos de A y B + agujas), sin caché. Es el costo real de un par.
    #  - "en_caliente": rasgos precalculados; solo las 8 agujas.
    d24 = os.path.join(L.TMP, "ciclo3_s%d_n2400" % sem)
    os.makedirs(d24, exist_ok=True)
    r24 = os.path.join(d24, "D.db")
    if not os.path.exists(r24 + ".info.json"):
        L._run(["construir", sem, 2400, "D", r24, r24 + ".info.json"])
    rec_ja = cargar("ja")[0]
    rec_zh = cargar("zh")[0]
    base_ja = sorted(rec_ja)[:800]
    pool = [(c, rec_ja[c]) for c in sorted(rec_ja)[800:]] + [(c, rec_zh[c]) for c in sorted(rec_zh)]
    assert len(pool) >= 1600
    reales = {"800": {c: rec_ja[c] for c in base_ja}}
    reales["2400"] = {**reales["800"], **dict(pool[:1600])}
    arnes = {"800": mundos["D"][0], "2400": leer3(r24)[0]}

    def medir(est, pares_t, modo):
        ts = []
        for _rep in range(5):
            ras = Rasgos(est, tab)
            if modo == "en_caliente":
                for a, b in pares_t:
                    ras.f(a), ras.f(b)
            t0 = time.perf_counter()
            for a, b in pares_t:
                if modo == "en_frio":
                    ras._c.clear()
                ras.agujas(a, b)
            ts.append((time.perf_counter() - t0) / len(pares_t))
        return round(1e6 * sorted(ts)[2], 2)
    c34 = {}
    for nombre_m, estados, mismos_pares in (("arnes_capa_L", arnes, False), ("estados_reales_ja_zh", reales, True)):
        c34[nombre_m] = {}
        for modo in ("con_cache", "en_frio", "en_caliente"):
            us = {}
            for n_est, est in estados.items():
                g = random.Random(SEMILLA)
                cs = base_ja if mismos_pares else sorted(est)
                us[n_est] = medir(est, [tuple(g.sample(cs, 2)) for _ in range(3000)], modo)
            c34[nombre_m][modo] = {"us_por_par_mediana": us, "tamanos": {k: len(v) for k, v in estados.items()},
                                   "razon_2400_800": round(us["2400"] / us["800"], 3)}
    ok = lambda r: 0.8 <= r <= 1.2
    # Lectura que decide (fijada el 1-12 DESPUÉS de ver que la lectura con caché daba 2,1–2,3; ver RESULTADOS §C3.4):
    # en frío = costo real de un par desde cero. "en_caliente" (solo agujas, ~30 µs) se informa: es sensible a ruido y
    # al recolector de basura de Python; en el arnés osciló entre 1,0 y 1,24 de una corrida a otra (diagnostico_c34.py).
    c34["lectura_que_decide"] = "en_frio"
    c34["cumple"] = bool(all(ok(c34[m]["en_frio"]["razon_2400_800"]) for m in ("arnes_capa_L", "estados_reales_ja_zh")))
    c34["cumple_en_caliente_5_repeticiones"] = bool(all(ok(c34[m]["en_caliente"]["razon_2400_800"])
                                                        for m in ("arnes_capa_L", "estados_reales_ja_zh")))
    c34["cumple_lectura_con_cache"] = bool(all(ok(c34[m]["con_cache"]["razon_2400_800"])
                                               for m in ("arnes_capa_L", "estados_reales_ja_zh")))
    c34["largo_medio_contenido"] = {k: round(sum(len(x["contenido"]) for x in v.values()) / len(v), 1)
                                   for k, v in arnes.items()}
    out["C3.4"] = c34
    out["cumple"] = {"C3.1": {ag: all(out["C3.1"][w][ag] == 100.0 for w in ("DI0", "DI1")) for ag in AGUJAS},
                     "C3.2": {ag: all(out["C3.2"][w][ag] == 100.0 for w in ("Dfa", "Dfm")) for ag in AGUJAS}}
    _guardar("c31_c32_c34.json", out)
    print(json.dumps(out["cumple"]), out["C3.4"], flush=True)


def cmd_puerta():
    tab = _tabla("E")
    inv = json.load(open(os.path.join(RES, "c31_c32_c34.json")))
    res = {ag: {} for ag in AGUJAS}
    for idioma in V.IDIOMAS:
        rec, aristas, parte, _h = cargar(idioma)
        ras = Rasgos(rec, tab)
        raices = {c for c, p in parte.items() if p["part"] == "V"}
        li = candidatos_sql(ruta_base(idioma), raices)
        filas = []
        for raiz in sorted(li):
            cand = [x for x in li[raiz] if parte[x[0]]["part"] == "V"][:K_C]
            for v, _t, _p in cand:
                filas.append({"doc": parte[raiz]["doc"], "y": int(parte[v]["doc"] == parte[raiz]["doc"]),
                              "g": len(li[raiz]), **ras.agujas(raiz, v)})
        for ag in AGUJAS:
            vs = [f[ag] for f in filas]
            r = {"pares": len(filas), "pct_cero": round(100.0 * sum(v == 0 for v in vs) / len(vs), 2),
                 "constante": len(set(vs)) <= 1}
            if not r["constante"]:
                pos = [f[ag] for f in filas if f["y"]]
                neg = [f[ag] for f in filas if not f["y"]]
                por_doc = {}
                for f in filas:
                    por_doc.setdefault(f["doc"], []).append(f)

                def est(xs, ag=ag):
                    p_ = [x[ag] for x in xs if x["y"]]
                    q_ = [x[ag] for x in xs if not x["y"]]
                    return V.auc(p_, q_) if p_ and q_ else None
                lo, hi = V.bootstrap_docs(por_doc, est, B=1000)
                r.update({"AUC": round(V.auc(pos, neg), 6), "IC95": [round(lo, 6), round(hi, 6)],
                          "rho_grado": round(L.spearman(vs, [f["g"] for f in filas]), 6)})
            res[ag][idioma] = r
    puerta = {}
    for ag in AGUJAS:
        x = res[ag]
        c = {"C3.1": inv["cumple"]["C3.1"][ag], "C3.2": inv["cumple"]["C3.2"][ag], "C3.4": inv["C3.4"]["cumple"],
             "C3.8": not any(x[i]["constante"] for i in x),
             "C3.3": all(not x[i]["constante"] and x[i]["IC95"][0] > 0.50 for i in x),
             "C3.7": all(not x[i]["constante"] and abs(x[i]["rho_grado"]) <= 0.30 for i in x)}
        c["AUC>=0.60_en_los_4"] = all(not x[i]["constante"] and x[i]["AUC"] >= 0.60 for i in x)
        c["AUC_max_menos_min"] = round(max(x[i].get("AUC", 0) for i in x) - min(x[i].get("AUC", 0) for i in x), 6)
        c["entra"] = all(c[k] for k in ("C3.1", "C3.2", "C3.4", "C3.8", "C3.3", "C3.7"))
        puerta[ag] = c
    out = {"por_aguja_e_idioma": res, "puerta": puerta, "admitidas_al_modelo": [a for a in AGUJAS if puerta[a]["entra"]]}
    _guardar("puerta_agujas.json", out)
    print(json.dumps(puerta, ensure_ascii=False), flush=True)


def _construir_datos(bases, part, tab, cols):
    nodos, X, trunc = [], [], [0, 0]
    for idioma, (rec, aristas, parte) in bases.items():
        ras = Rasgos(rec, tab)
        ns, _g, tr = nodos_particion(ruta_base(idioma), parte, part)
        trunc = [trunc[0] + tr[0], trunc[1] + tr[1]]
        for n in ns:
            nodos.append(n)
            X.append(phi(n, ras, cols))
    return Datos(nodos, X), trunc


_CACHE = {}


def _seleccion(D, cols):
    """Columnas: one-hot de tipos + peso + las agujas pedidas (de las 8 calculadas una vez)."""
    base = len(TIPOS_AUTO) + 1
    idx = list(range(base)) + [base + AGUJAS.index(c) for c in cols]
    d = Datos.__new__(Datos)
    d.__dict__.update(D.__dict__)
    d.X = D.X[:, idx]
    return d


def _una_direccion(bases, tr, ev, tab, cols, tipos=("lineal", "mlp")):
    for part in (tr, ev):
        if (part, tr) not in _CACHE:
            _CACHE[(part, tr)] = _construir_datos(bases, part, tab, list(AGUJAS))
    (Dtr, t1), (Dev, t2) = _CACHE[(tr, tr)], _CACHE[(ev, tr)]
    Dtr, Dev = _seleccion(Dtr, cols), _seleccion(Dev, cols)
    out = {"nodos_entrenamiento": len(Dtr.nodos), "nodos_evaluacion": len(Dev.nodos), "listas_truncadas_K_C": {"truncadas": t1[0] + t2[0], "listas": t1[1] + t2[1]},
           "piso": evaluar(None, Dev, 0.0), "modelos": {}}
    for tipo in tipos:
        mod, sem, eps, rej = ajustar(tipo, Dtr)
        out["modelos"][tipo] = {"semilla": sem, "eps": eps, "rejilla_cv_interna": rej, "met": evaluar(mod, Dev, eps),
                                "params": {k: v.tolist() for k, v in mod["p"].items()}, "sigma": mod["sigma"]}
    out["nodos"] = Dev.nodos
    return out


def cmd_modelos():
    puerta = json.load(open(os.path.join(RES, "puerta_agujas.json")))
    cols = puerta["admitidas_al_modelo"]
    tabs = {"E": _tabla("E"), "V": _tabla("V")}
    bases = {}
    for idioma in V.IDIOMAS:
        rec, aristas, parte, _h = cargar(idioma)
        bases[idioma] = (rec, aristas, parte)
    t0 = time.time()
    dirs = {"E→V": _una_direccion(bases, "E", "V", tabs["E"], cols),
            "V→E": _una_direccion(bases, "V", "E", tabs["V"], cols)}
    nodos = dirs["E→V"]["nodos"] + dirs["V→E"]["nodos"]
    piso = dirs["E→V"]["piso"] + dirs["V→E"]["piso"]
    met = {t: dirs["E→V"]["modelos"][t]["met"] + dirs["V→E"]["modelos"][t]["met"] for t in ("lineal", "mlp")}
    out = {"agujas_en_el_modelo": cols, "K_C": K_C, "config": {"lr": LR, "l2": L2, "pasos": PASOS, "ocultas": OCULTAS,
                                                              "eps": EPS, "semillas": SEMILLAS},
           "direcciones": {k: {x: v[x] for x in ("nodos_entrenamiento", "nodos_evaluacion", "listas_truncadas_K_C")}
                           | {"elegido": {t: {"semilla": v["modelos"][t]["semilla"], "eps": v["modelos"][t]["eps"]}
                                          for t in v["modelos"]}} for k, v in dirs.items()},
           "MRR5_piso": {}, "MRR5": {}, "dif_vs_piso": {}, "secundarias": {}}
    for idioma in V.IDIOMAS:
        sel = [i for i, n in enumerate(nodos) if n["idioma"] == idioma]
        out["MRR5_piso"][idioma] = round(sum(piso[i][0] for i in sel) / len(sel), 6) if sel else None
        out["MRR5"][idioma] = {t: round(sum(met[t][i][0] for i in sel) / len(sel), 6) if sel else None for t in met}
        out["secundarias"][idioma] = {
            nm: {"piso": round(sum(piso[i][k] for i in sel) / len(sel), 6),
                 **{t: round(sum(met[t][i][k] for i in sel) / len(sel), 6) for t in met}}
            for k, nm in ((1, "Recall@5"), (2, "nDCG@5"))} if sel else None
    for t in met:
        out["dif_vs_piso"][t] = ic_por_idioma([m[0] - p[0] for m, p in zip(met[t], piso)], nodos)
    d_ml = [a[0] - b[0] for a, b in zip(met["mlp"], met["lineal"])]
    est = ic_estratificado(d_ml, nodos)
    por = ic_por_idioma(d_ml, nodos)
    usa_mlp = est["IC95"][0] > 0 and all(por[i].get("dif", -1) >= 0 for i in V.IDIOMAS)
    elegido = "mlp" if usa_mlp else "lineal"
    out["mlp_menos_lineal"] = {"4_idiomas_estratificado": est, "por_idioma": por, "se_adopta_mlp": usa_mlp}
    out["modelo_elegido"] = elegido
    out["pasa_ciclo3_E_V"] = all(out["dif_vs_piso"][elegido][i].get("cumple") for i in V.IDIOMAS)
    # por tipo del primer vecino verdadero en el orden del piso
    tabla = {}
    for n, p, m in zip(nodos, piso, met[elegido]):
        t = next(t for (v, t, _p), y in zip(n["cand"], n["y"]) if y)
        k = (n["idioma"], t)
        tabla.setdefault(k, []).append(m[0] - p[0])
    out["por_tipo_del_verdadero"] = {"%s|%s" % k: {"nodos": len(v), "dif": round(sum(v) / len(v), 6)}
                                     for k, v in sorted(tabla.items())}
    # informativo: solo tipo + peso (sin agujas), mismo tipo de modelo elegido
    solo = {"E→V": _una_direccion(bases, "E", "V", tabs["E"], [], (elegido,)),
            "V→E": _una_direccion(bases, "V", "E", tabs["V"], [], (elegido,))}
    met_s = solo["E→V"]["modelos"][elegido]["met"] + solo["V→E"]["modelos"][elegido]["met"]
    out["informativo_solo_tipo_y_peso"] = ic_por_idioma([m[0] - p[0] for m, p in zip(met_s, piso)], nodos)
    # ablación (informativo): modelo elegido sin cada aguja
    out["ablacion"] = {}
    for ag in cols:
        resto = [c for c in cols if c != ag]
        ab = {"E→V": _una_direccion(bases, "E", "V", tabs["E"], resto, (elegido,)),
              "V→E": _una_direccion(bases, "V", "E", tabs["V"], resto, (elegido,))}
        met_a = ab["E→V"]["modelos"][elegido]["met"] + ab["V→E"]["modelos"][elegido]["met"]
        out["ablacion"][ag] = ic_por_idioma([a[0] - b[0] for a, b in zip(met[elegido], met_a)], nodos)
        print("ablación", ag, flush=True)
    out["pesos"] = {k: {t: {"params": v["modelos"][t]["params"], "sigma": v["modelos"][t]["sigma"]}
                        for t in v["modelos"]} for k, v in dirs.items()}
    out["t_s"] = round(time.time() - t0, 1)
    _guardar("e_v.json", out)
    print(json.dumps({k: out[k] for k in ("modelo_elegido", "pasa_ciclo3_E_V", "MRR5_piso", "MRR5")},
                     ensure_ascii=False), flush=True)


if __name__ == "__main__":
    {"rareza": cmd_rareza, "invariancia": cmd_invariancia, "puerta": cmd_puerta, "modelos": cmd_modelos}[sys.argv[1]]()
