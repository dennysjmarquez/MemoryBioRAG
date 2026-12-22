"""Frozen experimental CPU rule; no learned or model-generated judgement."""
from core.memory.correction_routes import route_cues, words


def normalized(query):
    return ' '.join(words(query))


def match_attempt(query, failed, successful):
    """Exact wording or conservative two-signal overlap; otherwise abstain.

    Keep marker differences (including negation) and reject novel content cues.
    The second signal must come from the successful clarification, not from
    duplicating a cue in the failed formulation.
    """
    key = normalized(query)
    if not key:
        return None
    if key == normalized(failed):
        return 'exacta'
    q, f, s = map(route_cues, (query, failed, successful))
    markers = {'no', 'sin', 'nunca', 'jamas', 'jamás', 'otro', 'otra', 'excepto'}
    if set(words(query)) & markers != set(words(failed)) & markers:
        return None
    if len(q & f) >= 2 and q & (s - f) and not q - (f | s):
        return 'dos_senales'
    return None
