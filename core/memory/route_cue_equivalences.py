"""A bounded, directed phrase map for offline route experiments only."""
import json
from pathlib import Path
import re

from core.memory.route_cue_store import key

_MAX_BYTES = 65536
_MAX_RULES = 128
_NEGATION = frozenset('no ni nunca jamas jamás tampoco excepto sin'.split())


def load_equivalences(path):
    with Path(path).open('rb') as handle:
        data = handle.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ValueError('equivalence file too large')
    pairs = json.loads(data)
    if not isinstance(pairs, dict) or len(pairs) > _MAX_RULES:
        raise ValueError('expected bounded phrase map')
    result = {}
    for observed, declared in pairs.items():
        if not isinstance(declared, str):
            raise ValueError('expected one directed destination phrase')
        a, b = key(observed), key(declared)
        if (not all(2 <= len(span.split()) <= 5 for span in (a, b)) or a == b
                or a in result or (_NEGATION & set((a + ' ' + b).split()))):
            raise ValueError('invalid phrase pair')
        result[a] = b
    return result


def rewrites(question, equivalents):
    """One substitution at a time, within punctuation, no chains or ranking."""
    if not question or len(question) > 1000 or _NEGATION & set(key(question).split()):
        return []
    outcomes = []
    for segment in re.finditer(r'[\w\s]+', question):
        tokens = list(re.finditer(r'[^\W_]+', segment.group()))
        for start in range(len(tokens)):
            for stop in range(start + 2, min(start + 5, len(tokens)) + 1):
                a = segment.start() + tokens[start].start()
                b = segment.start() + tokens[stop - 1].end()
                observed = key(question[a:b])
                replacement = equivalents.get(observed)
                if replacement:
                    outcomes.append((question[:a] + replacement + question[b:], observed, replacement))
                    if len(outcomes) == 8:
                        return []  # excessive ambiguity; never choose by enumeration order
    return outcomes
