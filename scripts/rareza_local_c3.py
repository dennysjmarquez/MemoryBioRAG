"""Rareza local para Estrella C3: brazo experimental A1 (DEV, en sombra).

Protocolo: docs/Mi neurona en el sistema/neurona_sinaptica_estrella/rareza_local/PROTOCOLO_RAREZA_LOCAL.md

Nada de este módulo se usa desde `core/`. Producción sigue con `core.memory.anchor_c2.rank`, que lee la tabla
congelada `rareza_EV.json`. Aquí solo cambia la tabla de rareza de unidades:

    r_loc(u) = (log(N / max(1, df(u))) / log N)²       sobre los recuerdos activos de la base
    λ        = N / (N + N0)                              N0 = 200
    r_A1(u)  = r_EV(u) − λ · max(0, r_EV(u) − r_loc(u))  solo baja, nunca sube

La tabla local se guarda en caché por conexión, con invalidación en dos pasos:
  1. clave rápida (PRAGMA data_version, conn.total_changes): detecta commits de otras conexiones y escrituras de
     la misma;
  2. si la clave cambió, firma SHA-256 exacta de (concepto, estado, contenido, sinónimos, sustantivos clave) de
     todas las filas. Si coincide, se reutiliza la tabla; si no, se reconstruye.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from time import perf_counter

from core.memory import anchor_c2
from core.memory import c3_inference as C
from core.memory import c3_units as U3

N0 = 200

_FILAS_SQL = ("SELECT concepto, estado, COALESCE(contenido,''), COALESCE(sinonimos,''), "
              "COALESCE(sustantivos_clave_exactos,sustantivos_clave,'') FROM largo_plazo ORDER BY rowid")


def unidades_recuerdo(concepto, contenido, syn, sk):
    """Las mismas unidades que usó el Ciclo 3 al construir `rareza_EV.json` (ciclo3.unidades_recuerdo)."""
    base = C._SUFIJO.sub("", concepto).replace("_", " ")
    t = U3.unidades(base + " " + contenido)
    s = U3.unidades(syn)
    k = set().union(*[U3.unidades(i) for i in C._items(sk)]) if sk else set()
    return t | s | k


def lam(n, n0=N0):
    if n0 is None:          # informativo: sin suavizado
        return 1.0
    return n / (n + n0) if n + n0 > 0 else 0.0


class MezclaRareza:
    """Interfaz `.get(u, default)` que espera `c3_inference.Rasgos` en lugar del dict congelado."""
    __slots__ = ("base", "df", "n", "lam", "_log_n")

    def __init__(self, base, df, n, lam_):
        self.base, self.df, self.n, self.lam = base, df, n, lam_
        self._log_n = math.log(n) if n >= 2 else 0.0

    def r_loc(self, u):
        if self.n < 2:
            return 1.0
        return (math.log(self.n / max(1, self.df.get(u, 0))) / self._log_n) ** 2

    def get(self, u, default=1.0):
        r_ev = self.base.get(u, default)
        if self.lam == 0.0 or self.n < 2:
            return r_ev
        exceso = r_ev - self.r_loc(u)
        return r_ev - self.lam * exceso if exceso > 0 else r_ev


class CacheRarezaLocal:
    def __init__(self, n0=N0):
        self.n0 = n0
        self._por_con = {}          # id(con) -> [con, clave, firma, df, n]
        self.eventos = Counter()    # acierto_clave | acierto_firma | reconstruccion
        self.tiempos = {"acierto_clave": [], "acierto_firma": [], "reconstruccion": []}

    @staticmethod
    def _clave(con):
        return con.execute("PRAGMA data_version").fetchone()[0], con.total_changes

    def tabla(self, con, base):
        t0 = perf_counter()
        clave = self._clave(con)
        e = self._por_con.get(id(con))
        if e is not None and e[0] is con and e[1] == clave:
            evento = "acierto_clave"
        else:
            filas = con.execute(_FILAS_SQL).fetchall()
            firma = hashlib.sha256(json.dumps(filas, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
            if e is not None and e[0] is con and e[2] == firma:
                e[1] = clave
                evento = "acierto_firma"
            else:
                df, n = Counter(), 0
                for concepto, estado, contenido, syn, sk in filas:
                    if estado == "activo":
                        n += 1
                        df.update(unidades_recuerdo(concepto, contenido, syn, sk))
                # La propia lectura no cambia total_changes; la clave sigue siendo válida.
                e = self._por_con[id(con)] = [con, clave, firma, df, n]
                evento = "reconstruccion"
        self.eventos[evento] += 1
        self.tiempos[evento].append((perf_counter() - t0) * 1000)
        return MezclaRareza(base["unidades"], e[3], e[4], lam(e[4], self.n0))


def rank_con_unidades(cursor, root, pool, unidades):
    """Copia literal de `anchor_c2.rank` en la que solo cambia la tabla de rareza de unidades."""
    c, model, rarity = anchor_c2._load()
    candidates = [(a["concepto"], a["tipo_sinapsis"], a["peso_crudo"]) for a in pool]
    records = anchor_c2._records(cursor, [root] + [v for v, _, _ in candidates])
    tabla = {"unidades": unidades, "dimensiones": rarity["dimensiones"]}
    x = c.phi({"A": root, "cand": candidates}, c.Rasgos(records, tabla), anchor_c2._FEATURES)
    if x.shape != (len(pool), 17) or not c.np.isfinite(x).all():
        raise ValueError("Invalid C3 features")
    manual = [i for i, (_, t, _) in enumerate(candidates) if t in c.MANUALES]
    return manual + [int(i) for i in c.ordenar(model, x, 0) if candidates[i][1] not in c.MANUALES]


def rank_local(cursor, root, pool, *, cache):
    _c, _model, rarity = anchor_c2._load()
    return rank_con_unidades(cursor, root, pool, cache.tabla(cursor.connection, rarity))
