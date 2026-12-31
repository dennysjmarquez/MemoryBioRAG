"""Bounded literal rendering registry for the offline route experiment.

Unknown wording abstains. A rendering is not learned from an evaluation turn.
This is not a general paraphrase or negation parser.
"""
import re
from collections.abc import Mapping

from core.memory.route_intermediate_decision import Fact

_TOKEN = re.compile(r'[^\W_]+')
_UNCERTAIN = frozenset('no nunca jamás jamas sin tampoco ni excepto salvo quizá quiza quizás'.split())


def spontaneous_facts(text: str, registry: Mapping[str, Fact]) -> frozenset[Fact]:
    if not text or len(text) > 1000 or len(registry) > 64:
        return frozenset()
    if any(mark in text for mark in ('"', '«', '»', '“', '”', '\n')):
        return frozenset()  # Do not count quoted language as spontaneous evidence.
    tokens = _TOKEN.findall(text.casefold())
    if _UNCERTAIN.intersection(tokens):
        return frozenset()
    matches = set()
    for rendering, fact in registry.items():
        if len(rendering) > 100:
            continue
        parts = _TOKEN.findall(rendering.casefold())
        if not parts:
            continue
        # Don't manufacture phrases across punctuation or sentence boundaries.
        pattern = r'(?<!\w)' + r'[^\S\n]+'.join(map(re.escape, parts)) + r'(?!\w)'
        if re.search(pattern, text.casefold()):
            matches.add(fact)
    if len({dimension for dimension, _ in matches}) != len(matches):
        return frozenset()
    return frozenset(matches)


def load_frozen_registry(path, expected_sha256: str) -> dict[str, Fact]:
    """Load an exact pre-registered development resource, never evaluation text."""
    import hashlib
    import json
    from pathlib import Path

    with Path(path).open('rb') as handle:
        data = handle.read(16385)
    if len(data) > 16384 or hashlib.sha256(data).hexdigest() != expected_sha256:
        raise ValueError('registry differs from the frozen resource')

    def unique_object(pairs):
        if len({key for key, _ in pairs}) != len(pairs):
            raise ValueError('duplicate registry key')
        return dict(pairs)

    entries = json.loads(data, object_pairs_hook=unique_object)
    if not isinstance(entries, dict) or not 1 <= len(entries) <= 64:
        raise ValueError('expected a bounded rendering registry')
    result = {}
    for rendering, fact in entries.items():
        key = ' '.join(rendering.casefold().split())
        if (not key or len(key) > 100 or key in result or not _TOKEN.search(key)
                or not isinstance(fact, list) or len(fact) != 2
                or not all(isinstance(part, str) and part.strip() and len(part) <= 100 for part in fact)):
            raise ValueError('invalid registry entry')
        result[key] = (fact[0], fact[1])
    return result


def bind_user_spans(text: str, spans: tuple[tuple[int, int], ...],
                    registry: Mapping[str, Fact]) -> frozenset[Fact] | None:
    """Bind a proposed reading to exact user-text offsets, never stored text.

    This verifies lexical provenance, not polarity, scope, or completeness.
    A caller must establish those separately before treating facts as positive.
    """
    if not 0 < len(text) <= 1000 or not 0 < len(spans) <= 8:
        return None
    facts = set()
    end = 0
    for start, stop in sorted(spans):
        if not end <= start < stop <= len(text):
            return None
        if ((start and text[start - 1].isalnum()) or
                (stop < len(text) and text[stop].isalnum())):
            return None
        fact = registry.get(' '.join(text[start:stop].casefold().split()))
        if fact is None:
            return None
        facts.add(fact)
        end = stop
    return frozenset(facts)


def bind_scoped_reading(text: str, *, episode_spans: tuple[tuple[int, int], ...],
                        negated_spans: tuple[tuple[int, int], ...],
                        other_episode_spans: tuple[tuple[int, int], ...],
                        registry: Mapping[str, Fact]):
    """Validate spans of a proposed scope analysis, not the analysis itself.

    The proposer must distinguish the requested episode from quoted, negated
    or unrelated mentions. Feed competing viable analyses to resolve_readings.
    """
    from core.memory.route_intermediate_decision import Reading

    spans = episode_spans + negated_spans + other_episode_spans
    if not episode_spans or bind_user_spans(text, spans, registry) is None:
        return None
    facts = bind_user_spans(text, episode_spans, registry)
    negative = bind_user_spans(text, negated_spans, registry) if negated_spans else frozenset()
    other = bind_user_spans(text, other_episode_spans, registry) if other_episode_spans else frozenset()
    if facts & (negative | other) or len({dimension for dimension, _ in facts}) != len(facts):
        return None
    return Reading(facts, negative)


def locate_zone_spans(text, zones, registry):
    """Find frozen renderings inside disjoint original-text zones, by role.

    A match supplies lexical evidence only. Zone attribution is still a
    proposal. Conflicting overlapping renderings are not resolved by length.
    """
    if not 0 < len(text) <= 1000 or not 0 < len(zones) <= 8 or len(registry) > 64:
        return None
    out = {role: [] for role in ('episode_spans', 'negated_spans', 'other_episode_spans')}
    previous = 0
    for start, stop, role in sorted(zones):
        if role not in out or not previous <= start < stop <= len(text):
            return None
        if ((start and text[start - 1].isalnum() and text[start].isalnum()) or
                (stop < len(text) and text[stop - 1].isalnum() and text[stop].isalnum())):
            return None
        previous = stop
        matches = []
        for key, fact in registry.items():
            words = key.split()
            if not words or len(key) > 100:
                continue
            pattern = r'(?<!\w)' + r'[^\S\n]+'.join(map(re.escape, words)) + r'(?!\w)'
            for match in re.finditer(pattern, text, re.IGNORECASE):
                if start <= match.start() < match.end() <= stop:
                    matches.append((match.start(), match.end(), fact))
        selected = []
        for a, b, fact in sorted(matches, key=lambda match: (match[0], -match[1])):
            overlaps = [(x, y, prior) for x, y, prior in selected if a < y and x < b]
            if overlaps:
                if any(prior != fact or not x <= a < b <= y for x, y, prior in overlaps):
                    return None
                continue
            selected.append((a, b, fact))
        out[role].extend((a, b) for a, b, _ in selected)
    return {role: tuple(spans) for role, spans in out.items()}
