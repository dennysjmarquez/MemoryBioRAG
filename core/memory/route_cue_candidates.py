"""Bounded, deterministic candidates from agent-declared question text.

No database or corpus size enters extraction. The caller must supply a
read-only ordinary-retrieval verdict before a candidate can be retained.
"""
import re
from collections.abc import Callable

_WORD = re.compile(r'[^\W_]+', re.UNICODE)
_BOUNDARY = re.compile(r'[^\w\s]|_')
MAX_QUESTION_CHARS = 1000
MAX_PROBES = 16
MAX_CUES = 4
_FRAME = frozenset("a al aquel aquella aquello como cómo cual cuál cuando de del donde dónde el en era es esa ese esto la las lo los me mi para por que qué se te un una y".split())


def select_cues(question: str | None, ordinary_miss: Callable[[str], bool | None], *, lexical_anchors=()) -> tuple[str, ...]:
    """Keep literal spans with a verified miss; None means inconclusive.

    Probe cost is at most MAX_PROBES calls, independent of corpus size.
    Individual probe complexity belongs to the caller. This is not a matcher.
    """
    if not question or len(question) > MAX_QUESTION_CHARS:
        return ()
    spans = []
    for segment in _BOUNDARY.split(question):
        words = list(_WORD.finditer(segment))
        for width in (5, 4, 3, 2, 1):
            for start in range(len(words) - width + 1):
                selected = words[start:start + width]
                framing = sum(word.group().casefold() in _FRAME for word in selected)
                rank = (width < 2, framing, abs(width - 3), start, len(spans))
                spans.append((rank, segment[selected[0].start():selected[-1].end()]))
    # Give frozen lexical anchors up to two probes, never a verification bypass.
    def key(text):
        return ' '.join(text.casefold().split())

    ranked = sorted(spans)
    anchors = {key(anchor) for anchor in lexical_anchors}
    priority = {}
    for _, text in ranked:
        if key(text) in anchors:
            priority.setdefault(key(text), text)
            if len(priority) == 2:
                break
    seen = set()
    retained = []
    for text in (*priority.values(), *(text for _, text in ranked)):
        normalized = key(text)
        if normalized in seen:
            continue
        if len(seen) == MAX_PROBES:
            break
        seen.add(normalized)
        if ordinary_miss(text) is True:
            retained.append(text)
            if len(retained) == MAX_CUES:
                break
    return tuple(retained)
