"""Contrast verifier for provisional-route activation (positive evidence rule).

Word overlap only RETRIEVES candidate routes; it never recommends. Absence of
a query word from a route's stored wording is NEVER positive evidence (e.g. a
route whose evidence says only 'inspección' must NOT fire on 'inspección
submarina').

Delivery requires positive support from the route's own stored cues:
- With a single candidate: at least 2 distinct query content tokens must be
  supported by the route AND the query must contain no unsupported content
  tokens outside that route.
- With 2+ candidates: exactly one candidate must have at least 1 supported
  query content token absent from every other candidate (if 0 or 2+ qualify,
  abstain — never pick by row order).

Pure, deterministic and local: no DB, no ranking, no weights.
"""
from core.memory.correction_routes import route_cues


def cues(texto):
    """Content tokens of a text (>=3 chars, stopwords excluded)."""
    return route_cues(texto or '')


def rutas_cues(texto_ruta):
    """Union of content cues across a route's stored wording.

    texto_ruta: iterable of the route's texts (failed attempts, successful
    query, pregunta_original aliases and intermediate node names).
    """
    conjunto = set()
    for texto in texto_ruta:
        conjunto |= cues(texto)
    return conjunto


def candidatas(query_cues, rutas):
    """Routes the query retrieves by cue intersection. Retrieval, not advice."""
    return {ref for ref, rc in rutas.items() if query_cues & rc}


def _distintivos(query_cues, rutas, candidatas_set):
    """Map candidate ref -> query cues positively supported by ref and no other."""
    resultado = {}
    for ref in sorted(candidatas_set):
        respaldo = query_cues & rutas[ref]
        otros = set()
        for otra in candidatas_set:
            if otra != ref:
                otros |= rutas[otra]
        resultado[ref] = respaldo - otros
    return resultado


def elegibles(query_cues, rutas):
    """Routes that pass positive contrast (never absence as evidence).

    Returns a sorted list of eligible refs; more than one means abstain
    upstream (never pick by order).
    """
    candidatas_set = candidatas(query_cues, rutas)
    if not candidatas_set:
        return []
    if len(candidatas_set) == 1:
        ref = next(iter(candidatas_set))
        respaldo = query_cues & rutas[ref]
        if len(respaldo) >= 2 and query_cues <= rutas[ref]:
            return [ref]
        return []
    dist = _distintivos(query_cues, rutas, candidatas_set)
    return [ref for ref, tokens in dist.items() if tokens]


def elegir(query, rutas):
    """Single-entry point: returns (referencia_elegible | None, diagnostico).

    diagnostico explains the abstention: 'sin_candidatas', 'sin_contraste',
    'contraste_ambiguo', or the positively supported tokens on success.
    """
    query_cues = cues(query)
    candidatas_set = candidatas(query_cues, rutas)
    if not candidatas_set:
        return None, 'sin_candidatas'
    opciones = elegibles(query_cues, rutas)
    if not opciones:
        if len(candidatas_set) > 1:
            return None, 'contraste_ambiguo'
        return None, 'sin_contraste'
    if len(opciones) > 1:
        return None, 'contraste_ambiguo'
    ref = opciones[0]
    if len(candidatas_set) == 1:
        respaldo = sorted(query_cues & rutas[ref])
        return ref, 'respaldo positivo: ' + ', '.join(respaldo)
    dist = sorted(_distintivos(query_cues, rutas, candidatas_set)[ref])
    return ref, 'respaldo distintivo: ' + ', '.join(dist)
