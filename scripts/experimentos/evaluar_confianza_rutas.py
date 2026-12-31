"""One-shot synthetic development on frozen base observations; no sealed input."""
import argparse
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.experimentos.evaluar_banco_desarrollo_rutas import Outcomes, emit, paired

POLICIES = ('actual', 'C50', 'C67', 'puerta')
REQUIRED = ('neutro', 'adverso')


def evaluate(records):
    groups = defaultdict(list)
    for case, positive_page, negative_page, high in records:
        # Base pages are immutable inputs; policies return supplements only.
        pages = (tuple(positive_page), tuple(negative_page))
        scores = {}
        for policy in POLICIES:
            use = 'actual' if policy == 'puerta' else policy
            proposed = [([] if policy == 'puerta' and high[i] else emit(case, case[sign], pages[i], use))
                        for i, sign in enumerate(('positive', 'negative'))]
            scores[policy] = Outcomes(case['target'] in proposed[0],
                                      any(node != case['neighbor'] for node in proposed[1]),
                                      sum(map(len, proposed)))
        groups[case['cell'][1]].append(scores)
    reports = {name: {policy: paired(rows, policy) for policy in POLICIES} for name, rows in groups.items()}
    passes = [p for p in POLICIES[1:] if all(reports[s][p]['passes'] for s in REQUIRED)]
    winner = max(passes, key=lambda p: sum(reports[s][p]['tables']['error']['10'] for s in REQUIRED), default=None)
    return dict(scenarios=reports, passing_both=passes, candidate=winner, sealed_opened=False,
                base_drift=dict(ordered_ids=0, compared_queries=len(records) * 2,
                                method='immutable frozen base pages; supplement only',
                                fields_and_pagination='not independently replayed'),
                status='candidate_de_desarrollo' if winner else 'no activable todavía')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        parser.error('report already exists; refusing second development run')
    raw = args.artifact.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.sha256:
        parser.error('frozen artifact mismatch')
    with args.report.open('x') as output:
        report = evaluate(json.loads(raw))
        json.dump(report, output, default=lambda v: str(v) if isinstance(v, Fraction) else None,
                  sort_keys=True, indent=2, ensure_ascii=False)
        output.write('\n')


if __name__ == '__main__':
    main()
