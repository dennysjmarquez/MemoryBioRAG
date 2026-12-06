"""Frozen C3 inference extracted from the Cycle 3 reference implementation."""
import math
import re
from collections import Counter

import numpy as np

from . import c3_units as U3

EJES_TEMATICOS = ("dominio", "entidad", "intencion", "cualia")

TIPOS_AUTO = ("sinonimo_explicito", "co_semantica", "latente_confirmada", "co_ocurrencia", "co_nombre", "legacy_csv",
              "test", "pmi_hebbiano", "_otro")


MANUALES = ("manual", "manual_v7")   # §6: arriba y fuera del modelo (en el piso real manual_v7 queda en 7)


_SUFIJO = re.compile(r"_(es|en|zh|ja)[0-9a-f]{8}$")


def _items(campo):
    return [s.strip() for s in campo.split(",") if s.strip()]


def tematicas(x):
    return {n for n, eje, auto in x["dims"] if not auto and eje in EJES_TEMATICOS}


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


def phi(nodo, ras, cols):
    filas = []
    for v, t, p in nodo["cand"]:
        oh = [1.0 if (t == k or (k == "_otro" and t not in TIPOS_AUTO)) else 0.0 for k in TIPOS_AUTO]
        ag = ras.agujas(nodo["A"], v) if cols else {}
        filas.append(oh + [float(p)] + [ag[c] for c in cols])
    return np.array(filas, float)


def _puntaje(p, X):
    if "w" in p:
        return X @ p["w"], None
    H = np.tanh(X @ p["W"].T + p["b"])
    return H @ p["v"], H


def ordenar(mod, Xn, eps):
    """Bono posicional transitivo (como _prior de neurona.py): s_i + ε·σ·(k − i); orden estable."""
    s, _ = _puntaje(mod["p"], (Xn - mod["mu"]) / mod["sd"])
    k = len(s)
    total = s + eps * mod["sigma"] * (k - np.arange(k))
    return list(np.argsort(-total, kind="stable"))
