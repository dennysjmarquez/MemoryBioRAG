"""Experimental, candidate-only specificity across stored route destinations.

Absolute support does not depend on the size of unrelated corpus additions.
An equivalence may nominate a route for comparison, never certify intention.
"""
from collections import defaultdict
from collections.abc import Iterable, Mapping

from core.memory.route_cue_store import key


def rare_anchors(
    indexed: Iterable[tuple[str, str]],
    observed: Iterable[str],
    *, equivalents: Mapping[str, Iterable[str]] | None = None,
) -> dict[str, list[dict]]:
    """Describe corroboration, without producing or ranking an MCP offer.

    `indexed` contains (destination, verified multiword fragment) pairs.
    `observed` contains spans from the new question, not rewritten tool terms.
    Equivalences must be explicit directed local mappings of whole spans.
    """
    observed_keys = {key(span) for span in observed if len(key(span).split()) >= 2}
    sources = defaultdict(set)
    for span in observed_keys:
        sources[span].add((span, 'literal'))
        for equivalent in (equivalents or {}).get(span, ()):
            canonical = key(equivalent)
            if len(canonical.split()) >= 2 and canonical != span:
                sources[canonical].add((span, 'equivalencia_local'))
    support = defaultdict(set)
    matched = []
    for target, fragment in indexed:
        canonical = key(fragment)
        if canonical in sources:
            support[canonical].add(target)
            matched.append((target, canonical))
    result = defaultdict(list)
    for target, anchor in sorted(set(matched)):
        for span, kind in sorted(sources[anchor]):
            result[target].append(dict(pista=anchor, observada=span, tipo=kind,
                                       destinos=len(support[anchor])))
    return dict(result)
