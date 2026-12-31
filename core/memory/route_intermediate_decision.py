"""Offline contrast policy over canonical facts, not a text extractor."""
from collections.abc import Collection, Mapping
from dataclasses import dataclass

Fact = tuple[str, str]


@dataclass(frozen=True)
class Candidate:
    facts: frozenset[Fact]
    # Only independently checked exclusions. Missing facts are not exclusions.
    excludes: frozenset[Fact] = frozenset()


def direct_destination(
    *,
    spontaneous: Collection[Fact],
    contradictions: Collection[Fact],
    candidates: Mapping[str, Candidate],
    routes: Mapping[str, tuple[frozenset[Fact], Fact]],
    ordinary_visible: Collection[str],
) -> str | None:
    """Return one experimental rescue or abstain; never reorder ordinary hits.

    Inputs must come from distinct provenance channels. This function cannot
    establish that the candidate set is exhaustive or parse language/negation.
    """
    observed = frozenset(spontaneous)
    if len(candidates) < 2 or observed.intersection(contradictions):
        return None
    matches = []
    for target, (entry, clue) in routes.items():
        candidate = candidates.get(target)
        if (candidate is None or not entry or not entry <= observed or clue not in observed
                or clue not in candidate.facts or clue[0] in {fact[0] for fact in entry}
                or observed.intersection(candidate.excludes)
                or candidate.facts.intersection(contradictions)):
            continue
        if all(clue in other.excludes and clue not in other.facts
               for key, other in candidates.items() if key != target):
            matches.append(target)
    return matches[0] if len(matches) == 1 and matches[0] not in ordinary_visible else None


@dataclass(frozen=True)
class Reading:
    """One proposed interpretation of user text, not one vote for a route."""
    facts: frozenset[Fact]
    contradictions: frozenset[Fact] = frozenset()


def resolve_readings(
    readings: Collection[Reading],
    *,
    candidates: Mapping[str, Candidate],
    routes: Mapping[str, tuple[frozenset[Fact], Fact]],
    ordinary_visible: Collection[str],
) -> str | None:
    """A fallback may propose readings; it cannot choose among them.

    Caller supplies only viable readings from one resolution tier. Empty,
    excessive, disagreeing or insufficient interpretations fail closed.
    """
    if not 1 <= len(readings) <= 8:
        return None
    outcomes = {
        direct_destination(spontaneous=reading.facts, contradictions=reading.contradictions,
                           candidates=candidates, routes=routes, ordinary_visible=ordinary_visible)
        for reading in readings
    }
    return next(iter(outcomes)) if len(outcomes) == 1 else None


def clarification_contrast(
    *,
    candidates: Mapping[str, Candidate],
    observed: Collection[Fact],
) -> tuple[Fact, Fact] | None:
    """Return two grounded options, not an offer or user evidence.

    Caller may render an open question on None and must include 'neither' on
    a contrast. Display order derives from facts, never route availability.
    """
    if len(candidates) != 2:
        return None
    left, right = candidates.values()
    pending = frozenset(observed)
    left_options = (left.facts & right.excludes) - right.facts - pending
    right_options = (right.facts & left.excludes) - left.facts - pending
    pairs = sorted({tuple(sorted((a, b))) for a in left_options for b in right_options
                    if a[0] == b[0]})
    return pairs[0] if len(pairs) == 1 else None
