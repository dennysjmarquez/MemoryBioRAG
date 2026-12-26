"""Contrast verifier for provisional-route activation (frozen rule: plan
docs/PLAN_AHORRO_SALTOS_RUTAS_V1.md §11.1, written before any code).

Word overlap only RETRIEVES candidate routes; it never recommends. Delivery
requires the current question to add a content detail that (a) the route's own
stored wording does not contain and (b) no other plausible candidate contains.
If the contrast cannot single out one route, there is no aporte.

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


def elegibles(query_cues, rutas):
    """Routes that pass the frozen contrast rule.

    Elegible(R) <=> R is a candidate AND the query adds a detail absent from R
    AND that added detail appears in no other candidate. Returns sorted list;
    more than one eligible route means abstain upstream (never pick by order).
    """
    candidatas_set = candidatas(query_cues, rutas)
    salida = []
    for ref in sorted(candidatas_set):
        detalle = query_cues - rutas[ref]
        if not detalle:
            continue
        if any(detalle & rutas[otra] for otra in candidatas_set if otra != ref):
            continue
        salida.append(ref)
    return salida


def elegir(query, rutas):
    """Single-entry point: returns (referencia_elegible | None, diagnostico).

    diagnostico explains the abstention: 'sin_candidatas', 'sin_contraste',
    'contraste_ambiguo', or the activating detail on success.
    """
    query_cues = cues(query)
    candidatas_set = candidatas(query_cues, rutas)
    if not candidatas_set:
        return None, 'sin_candidatas'
    opciones = elegibles(query_cues, rutas)
    if not opciones:
        return None, 'sin_contraste'
    if len(opciones) > 1:
        return None, 'contraste_ambiguo'
    ref = opciones[0]
    detalle = sorted(query_cues - rutas[ref])
    return ref, 'detalle nuevo: ' + ', '.join(detalle)
