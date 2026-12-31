"""Offline candidate generation from a frozen lexical resource, not ranking."""
from collections.abc import Callable, Collection, Iterable
import re

_PHRASE = re.compile(r'[^\W_]+(?: [^\W_]+)*', re.UNICODE)


def unique_synset_bridges(
    anchors: Iterable[str],
    *,
    senses: Callable[[str], Collection[str]],
    renderings: Callable[[str], Collection[str]],
) -> dict[str, str]:
    """Invert a resource *from learned anchors*, never from evaluation turns.

    A full rendering and its full anchor must point to the same unique sense.
    This supplies candidates, not proof of intent, and never composes chains.
    """
    def normalize(text):
        return ' '.join(text.casefold().split())

    offered: dict[str, set[str]] = {}
    anchors = {normalize(text) for text in anchors}
    if len(anchors) > 64:
        raise ValueError('too many lexical anchors')
    for anchor in sorted(anchors):
        if not _PHRASE.fullmatch(anchor) or not 2 <= len(anchor.split()) <= 5:
            continue
        anchor_senses = set(senses(anchor))
        if len(anchor_senses) != 1:
            continue
        names = renderings(next(iter(anchor_senses)))
        if len(names) > 32:
            continue
        for name in names:
            phrase = normalize(name)
            if phrase in anchors or not _PHRASE.fullmatch(phrase) or not 2 <= len(phrase.split()) <= 5:
                continue
            if set(senses(phrase)) == anchor_senses:
                offered.setdefault(phrase, set()).add(anchor)
    return {phrase: next(iter(targets)) for phrase, targets in sorted(offered.items()) if len(targets) == 1}
