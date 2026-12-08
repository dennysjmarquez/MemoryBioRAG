#!/usr/bin/env python3
"""ppmi_hybrid_search.py — Motor de Búsqueda Híbrida PPMI+SVD + IDF-Synonym para MemoryBioRAG

Motor listo para integrar en MemoryBioRAG/core/ppmi_hybrid_search.py.
Combina:
  1. IDF-Synonym Specificity Scoring (para queries de 1 token único / modo sinónimo)
  2. PPMI+SVD cosine similarity con IDF-weighted query vector (para queries de 2+ tokens / modo por_tema)
  3. Multi-hop synapse propagation (decay=0.4) para rescatar nodos conectados hebbianamente.
"""
import math
import re
import sqlite3
import numpy as np

from core.database_access import connect_readonly
from pathlib import Path
from collections import defaultdict

from core.pmi_semantico import _TOKEN_PATTERN, _TOKENS_CORTOS
from core.stopwords import STOPWORDS
from core.stemmer_es import stem as _stem

EXCEPCIONES_STOPWORD = {'memoria', 'buscar', 'memory'}
STOPWORDS_SUAVE = STOPWORDS - EXCEPCIONES_STOPWORD

ALPHA = 5.0
BETA = 1.0
GAMMA = 1.0
DECAY = 0.4
MAX_Q = 1
TIPOS_HOP = {'sinonimo_explicito', 'pmi_hebbiano', 'manual', 'co_semantica'}


def _tokenizar(texto: str) -> list[str]:
    if not texto:
        return []
    texto = texto.replace('_', ' ').replace('-', ' ')
    tokens = _TOKEN_PATTERN.findall(texto.lower())
    cortos = [t for t in texto.lower().split() if t in _TOKENS_CORTOS]
    todos = [t for t in (tokens + cortos) if t not in STOPWORDS_SUAVE]
    return [_stem(t) for t in todos]


def _coseno(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(np.dot(a, b) / (na * nb)) if na > 1e-10 and nb > 1e-10 else 0.0


class IndicesBioRAG:
    """Carga y gestiona los índices vectoriales y de sinónimos desde la DB de MemoryBioRAG."""

    def __init__(self, con_or_db):
        if isinstance(con_or_db, (str, Path)):
            con = connect_readonly(con_or_db)
            auto_close = True
        else:
            con = con_or_db
            auto_close = False

        try:
            self.idx_sin: dict[str, list[tuple[str, int]]] = defaultdict(list)
            for concepto, sinonimos in con.execute("SELECT concepto, sinonimos FROM largo_plazo"):
                if not sinonimos:
                    continue
                toks = _tokenizar(sinonimos)
                n_sin = max(len(toks), 1)
                for tok in set(toks):
                    self.idx_sin[tok].append((concepto, n_sin))

            self.token_vecs: dict[str, np.ndarray] = {}
            self.token_freq: dict[str, int] = {}
            for token, freq, blob in con.execute("SELECT token, freq, vector FROM tokens"):
                self.token_vecs[token] = np.frombuffer(blob, dtype='float32').astype('float64')
                self.token_freq[token] = freq

            self.vecs: dict[str, np.ndarray] = {}
            for concepto, blob in con.execute("SELECT concepto, vector FROM nodos"):
                self.vecs[concepto] = np.frombuffer(blob, dtype='float32').astype('float64')

            self.grafo_sin: dict[str, list[tuple[str, float]]] = defaultdict(list)
            for origen, destino, peso, tipo in con.execute("SELECT origen, destino, peso, tipo FROM sinapsis"):
                if tipo in TIPOS_HOP:
                    p = float(peso or 0.5)
                    self.grafo_sin[origen].append((destino, p))
                    self.grafo_sin[destino].append((origen, p))

            self.contenidos: dict[str, set[str]] = {}
            for concepto, contenido in con.execute("SELECT concepto, contenido FROM largo_plazo"):
                self.contenidos[concepto] = set(_tokenizar(contenido or ''))

            self.todos_los_conceptos = [r[0] for r in con.execute("SELECT concepto FROM nodos")]
            self.n_docs = len(self.todos_los_conceptos)
            dimensions = {v.size for v in self.token_vecs.values()}
            dimensions.update(v.size for v in self.vecs.values())
            if len(dimensions) > 1 or 0 in dimensions:
                raise ValueError("PPMI index has inconsistent vector dimensions; reindex required")
            self.vector_dim = next(iter(dimensions), 100)
        finally:
            if auto_close:
                con.close()

    def vector_query(self, q_toks: list[str]) -> np.ndarray:
        vsum = None
        wsum = 0.0
        for tok in set(q_toks):
            if tok not in self.token_vecs:
                continue
            freq = self.token_freq.get(tok, 1)
            idf_w = math.log((self.n_docs + 1) / (freq + 1)) + 1.0
            v = self.token_vecs[tok] * idf_w
            vsum = v if vsum is None else vsum + v
            wsum += idf_w
        if vsum is None or wsum < 1e-10:
            return np.zeros(self.vector_dim)
        return vsum / wsum

    def idf_sin(self, q_toks_unique: set, c_name: str, pool_set: set) -> float:
        score = 0.0
        for tok in q_toks_unique:
            matches_pool = [(c, n) for c, n in self.idx_sin.get(tok, []) if c in pool_set]
            k_pool = len(matches_pool)
            if k_pool == 0:
                continue
            n_sin = next((n for c, n in self.idx_sin.get(tok, []) if c == c_name), None)
            if n_sin is None:
                continue
            score += (1.0 / math.log(1 + n_sin)) * (1.0 / math.log(1 + k_pool))
        return score

    def hop_sin(self, q_toks_unique: set, c_name: str, pool_set: set) -> float:
        matched_direct: dict[str, float] = {}
        for tok in q_toks_unique:
            for concepto, n_sin in self.idx_sin.get(tok, []):
                if concepto not in pool_set:
                    continue
                k_pool = len([c for c, n in self.idx_sin[tok] if c in pool_set])
                idf_val = (1.0 / math.log(1 + n_sin)) * (1.0 / math.log(1 + k_pool))
                if concepto not in matched_direct or idf_val > matched_direct[concepto]:
                    matched_direct[concepto] = idf_val

        if c_name in matched_direct:
            return 0.0

        best = 0.0
        for vecino, peso_s in self.grafo_sin.get(c_name, []):
            if vecino in matched_direct:
                best = max(best, DECAY * peso_s * matched_direct[vecino])
        return best


def score_candidato(idx: IndicesBioRAG, vq: np.ndarray, q_toks_unique: set,
                    es_corta: bool, c_name: str, pool_set: set) -> tuple[float, dict]:
    vn = idx.vecs.get(c_name)
    s_ppmi = _coseno(vq, vn) if vn is not None else 0.0

    if es_corta:
        s_idf = idx.idf_sin(q_toks_unique, c_name, pool_set)
        s_hop = idx.hop_sin(q_toks_unique, c_name, pool_set)
        total = ALPHA * s_idf + BETA * s_ppmi + GAMMA * s_hop
    else:
        s_idf, s_hop = 0.0, 0.0
        total = BETA * s_ppmi

    return total, {'s_ppmi': s_ppmi, 's_idf': s_idf, 's_hop': s_hop}


def buscar_hibrido(query: str, con_or_db, top_k: int = 10) -> list[dict]:
    idx = IndicesBioRAG(con_or_db)
    q_toks = _tokenizar(query)
    q_toks_unique = set(q_toks)
    es_corta = len(q_toks_unique) <= MAX_Q
    if es_corta:
        try:
            from core.fallback_simbolico import expandir_query_wordnet
            wn_exp = expandir_query_wordnet(q_toks_unique)
            q_toks_unique = q_toks_unique | set(_tokenizar(" ".join(wn_exp)))
        except Exception:
            pass
    pool_set = set(idx.todos_los_conceptos)

    vq = idx.vector_query(q_toks)  # Compute ONCE outside the loop
    resultados = []
    for c_name in idx.todos_los_conceptos:
        total, det = score_candidato(idx, vq, q_toks_unique, es_corta, c_name, pool_set)
        resultados.append({'concepto': c_name, 'score': total, **det})

    resultados.sort(key=lambda x: -x['score'])
    return resultados[:top_k]


# ---------------------------------------------------------------------------
# F3: Analogía Relacional Simbólica (Plan Maestro, INVENCIÓN 5).
# A:B :: C:D  →  v = vec(C) + (vec(B) - vec(A)), ranking por coseno.
# 100% local sobre vecs PPMI+SVD 100-dim existentes. Cero GPU/embeddings/API.
# ---------------------------------------------------------------------------

_PATRON_ANALOGIA_1 = re.compile(
    r"^\s*(?:como\s+)?(.+?)\s+es\s+a\s+(.+?)\s+como\s+(.+?)"
    r"\s+(?:es\s+a|qu[eé]\s+es)\s*\??\s*$",
    re.IGNORECASE,
)
_PATRON_ANALOGIA_2 = re.compile(
    r"^\s*como\s+(.+?)\s+es\s+a\s+(.+?)\s*,\s*qu[eé]\s+es\s+(.+?)\s*\??\s*$",
    re.IGNORECASE,
)


def detectar_analogia(query: str):
    """F3: (a, b, c) si la query es analogía explícita, None si no.

    Formas: "A es a B como C es a ?" / "A es a B como C qué es" /
    "como A es a B, qué es C". Grupos strippeados de espacios/comillas.
    """
    if not query or not isinstance(query, str):
        return None
    for pat in (_PATRON_ANALOGIA_1, _PATRON_ANALOGIA_2):
        m = pat.match(query)
        if not m:
            continue
        abc = tuple(g.strip().strip("\"'“”‘’¿?") for g in m.groups())
        if all(abc):
            return abc
    return None


def _vec_concepto(vecs: dict, nombre: str):
    """Lookup exacto + fallback lower/strip. None si no hay vector."""
    if not vecs or not nombre:
        return None
    v = vecs.get(nombre)
    if v is None:
        v = vecs.get(str(nombre).lower().strip())
    return v


def resolver_analogia_simbolica(cerebro, a: str, b: str, c: str, limite: int = 5):
    """F3: resuelve A:B :: C:? por álgebra PPMI local.

    v = vec(c) + (vec(b) - vec(a)); ranking por coseno sobre idx.vecs
    excluyendo a/b/c y nodos sin vector. Si falta vec(a|b|c) → [].
    Devuelve [(concepto, score_cos)] ordenado desc, top `limite`.
    """
    try:
        idx = getattr(cerebro, "_ppmi_index", None)
        vecs = (idx.vecs or {}) if idx is not None else {}
        va = _vec_concepto(vecs, a)
        vb = _vec_concepto(vecs, b)
        vc = _vec_concepto(vecs, c)
        if va is None or vb is None or vc is None:
            return []
        v_target = np.asarray(vc, dtype="float64") + (
            np.asarray(vb, dtype="float64") - np.asarray(va, dtype="float64")
        )
        if float(np.linalg.norm(v_target)) < 1e-10:
            return []
        excl = {str(a).lower().strip(), str(b).lower().strip(), str(c).lower().strip()}
        scored = []
        for concepto, v in vecs.items():
            if concepto is None or str(concepto).lower().strip() in excl:
                continue
            try:
                s = _coseno(v_target, np.asarray(v, dtype="float64"))
            except Exception:
                continue
            scored.append((concepto, float(s)))
        scored.sort(key=lambda x: -x[1])
        return scored[: max(1, int(limite))]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# F5: Campo Semántico Contextual (Plan Maestro, INVENCIÓN 3).
# Φ(c) = gauss(v_c, v_q) + Σ_{k∈pool,k≠c} gauss(v_c, v_k),
# gauss(a,b) = exp(-||a-b||²/(2σ²)). Vecs a norma unidad (libre de escala:
# snapshot min 0.276/max 1.559). Max-normalizado a [0,1]. O(m²·d), m=pool
# capado por el caller (CAMPO_K). 100% local. Cero GPU/embeddings/API.
# ---------------------------------------------------------------------------

def _unit(v):
    if v is None:
        return None
    try:
        a = np.asarray(v, dtype="float64").ravel()
    except Exception:
        return None
    if a.size == 0:
        return None
    n = float(np.linalg.norm(a))
    if not np.isfinite(n) or n < 1e-10:
        return None
    u = a / n
    if not np.all(np.isfinite(u)):
        return None
    return u


def calcular_campo_potencial_ppmi(cerebro, query_vec, candidatos_pool, sigma=1.0):
    """F5: densidad de campo gaussiano por candidato. Dict {concepto: [0,1]}.

    Sin vecs / sigma<=0 / pool vacío → {}. Candidatos sin vector → 0.0.
    """
    try:
        sig = float(sigma)
        if sig <= 0:
            return {}
        idx = getattr(cerebro, "_ppmi_index", None)
        vecs = (idx.vecs or {}) if idx is not None else {}
        if not vecs:
            return {}
        pool = [c for c in (candidatos_pool or []) if c]
        if not pool:
            return {}
        mat, names = [], []
        for c in pool:
            u = _unit(vecs.get(c))
            if u is not None:
                mat.append(u)
                names.append(c)
        if not names:
            return {c: 0.0 for c in pool}
        V = np.stack(mat)  # (m, d), unitarios
        # Gauss pool: D² = 2-2·G (unitarios), diagonal 0 (k≠c).
        G = V @ V.T
        D2 = np.maximum(0.0, 2.0 - 2.0 * G)
        np.fill_diagonal(D2, np.inf)
        Phi = np.exp(-D2 / (2.0 * sig * sig)).sum(axis=1)
        # Término fuente query.
        q = _unit(query_vec)
        if q is not None:
            if q.size == V.shape[1]:
                D2q = np.maximum(0.0, 2.0 - 2.0 * (V @ q))
                Phi = Phi + np.exp(-D2q / (2.0 * sig * sig))
        m = float(np.max(Phi)) if Phi.size else 0.0
        out = {c: 0.0 for c in pool}
        if m > 1e-12:
            for c, v in zip(names, Phi):
                out[c] = min(1.0, max(0.0, float(v) / m))
        return out
    except Exception:
        return {}
