"""Offline boundary between a text interpreter and the route evaluator."""
from core.memory.route_intermediate_language import bind_scoped_reading, locate_zone_spans
from core.memory.route_intermediate_decision import resolve_readings


def interpret_and_compare(text, propose, *, registry, candidates, routes, ordinary_visible, challenge=None, use_zones=False):
    """The proposer receives only the turn. No destination or test label is passed."""
    proposals = propose(text)
    if not isinstance(proposals, (list, tuple)) or not 1 <= len(proposals) <= 8:
        return None
    if challenge is not None:
        review = challenge(text)
        # None means the review could not be completed. An empty list means
        # it completed and found no additional viable reading, not approval.
        if not isinstance(review, (list, tuple)) or len(proposals) + len(review) > 8:
            return None
        proposals = (*proposals, *review)
    readings = []
    names = ('episode_spans', 'negated_spans', 'other_episode_spans')
    for proposal in proposals:
        if not isinstance(proposal, dict) or set(proposal) != set(names):
            return None
        roles = {}
        for name in names:
            spans = proposal[name]
            if not isinstance(spans, (list, tuple)) or len(spans) > 8:
                return None
            if any(not isinstance(span, (list, tuple)) or len(span) != 2 or
                   any(type(offset) is not int for offset in span) for span in spans):
                return None
            roles[name] = tuple(map(tuple, spans))
        if use_zones:
            zones = [(a, b, role) for role, spans in roles.items() for a, b in spans]
            roles = locate_zone_spans(text, zones, registry)
            if roles is None:
                return None
        reading = bind_scoped_reading(text, registry=registry, **roles)
        if reading is None:
            return None  # Do not discard an inconvenient competing interpretation.
        readings.append(reading)
    return resolve_readings(readings, candidates=candidates, routes=routes,
                            ordinary_visible=ordinary_visible)
