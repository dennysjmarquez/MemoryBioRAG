"""Conservative experimental selector; not a semantic paraphrase matcher."""
from core.memory.route_cue_store import key

# Do not treat changes in domain words as equivalent. This small set covers
# conversational framing only; no model or dynamic lexicon is consulted.
_FRAMING = frozenset('a al aquel aquella aquello como cual cuando de del donde el en era es esa ese esto la las lo los me mi para por que se te un una y recuerda recuerdas recuerdas acordas era'.split())
_NEGATION = frozenset('no nunca jamas jamás tampoco ni excepto sin'.split())


def _evidence(text):
    return set(key(text).split()) - _FRAMING


def select_offer(rows, question):
    """Return one (route, target, reasons, stamp), or abstain.

    At least one multiword cue must survive, and the new turn must not
    introduce unmatched content or remove most of the declared context.
    This supports reorderings and omissions, not arbitrary paraphrases.
    """
    words = set(key(question).split())
    current = words - _FRAMING
    if words & _NEGATION or not current:
        return None
    rows = list(rows)
    # A shared fragment cannot establish which of two targets was meant.
    if len({row[1] for row in rows}) != 1:
        return None
    matches = {}
    for route, target, fragment, declared, stamp in rows:
        context = _evidence(declared)
        cue = _evidence(fragment)
        if len(cue) < 2 or not current <= context or 3 * len(current) < 2 * len(context):
            continue
        matches.setdefault((route, target, stamp), set()).add(fragment)
    if len(matches) != 1:
        return None
    (route, target, stamp), reasons = next(iter(matches.items()))
    return route, target, sorted(reasons), stamp
