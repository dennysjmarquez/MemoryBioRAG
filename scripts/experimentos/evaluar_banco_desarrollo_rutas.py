"""Paired decision layer for the synthetic route development executor."""
from collections import Counter
from fractions import Fraction
from typing import NamedTuple

POLICIES = ('actual', 'C50', 'C67', 'R90')


class Outcomes(NamedTuple):
    hit: bool
    error: bool
    emissions: int


def paired(rows, policy):
    counts = Counter(n=len(rows), errors=0, errors_actual=0, new_errors=0,
                     hits_actual=0, retained=0, lost=0, emissions=0)
    tables = {name: dict.fromkeys(('00', '01', '10', '11'), 0) for name in ('hit', 'error')}
    for row in rows:
        baseline, candidate = row['actual'], row[policy]
        for field, table in tables.items():
            table[f'{int(getattr(baseline, field))}{int(getattr(candidate, field))}'] += 1
        counts.update(errors=int(candidate.error), errors_actual=int(baseline.error),
                      new_errors=int(candidate.error and not baseline.error),
                      hits_actual=int(baseline.hit), retained=int(baseline.hit and candidate.hit),
                      lost=int(baseline.hit and not candidate.hit), emissions=candidate.emissions)
    enough = counts['errors_actual'] >= 10 and counts['hits_actual'] >= 10
    passes = (enough and counts['errors'] * 4 <= counts['errors_actual'] * 3
              and counts['retained'] * 10 >= counts['hits_actual'] * 9 and not counts['new_errors'])
    weights = ((1, 5, 2), (1, 2, 2), (1, 10, 2), (1, 5, 1), (1, 5, 5))
    costs = {str(w): Fraction(100 * sum(a * counts[b] for a, b in zip(w, ('emissions', 'errors', 'lost'))),
                              max(1, len(rows))) for w in weights}
    return dict(counts=counts, tables=tables, enough=enough, passes=passes,
                primary_cost=costs[str(weights[0])], costs=costs)


def choose(development):
    """Do not accept the sealed partition as an argument to selection."""
    reports = {policy: paired(development, policy) for policy in POLICIES}
    candidates = [policy for policy in POLICIES[1:] if reports[policy]['passes']]
    winner = min(candidates, key=lambda p: (reports[p]['primary_cost'], POLICIES.index(p))) if candidates else None
    return winner, reports
