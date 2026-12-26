"""Build a shareable aggregate audit from private cortical replay reports."""
import argparse
import json
from pathlib import Path


def aggregate(routes, lifecycle, evidence=None):
    arm = 'learned_duplicate_guard'
    controls = ('original', 'unrelated', 'collision_corpus', 'collision_routes')
    metrics = ('supplemental_rank1', 'supplemental_rescues', 'injected_suggestions',
               'target_false_positives', 'regressions', 'ordered_changes', 'work_changes',
               'outside_raw_cases', 'outside_raw_pool', 'outside_with_context_pool')
    summary = routes['summary']
    comparison = {mode: {name: {key: summary[mode]['taught'][name][key] for key in metrics}
                         for name in ('learned', arm)} for mode in controls}
    rt = {mode: comparison[mode][arm] for mode in controls}
    life_keys = ('public_page_changes', 'enabled_suggestions', 'negative_target_suggestions',
                 'revoked_target_suggestions', 'outside_raw_cases', 'outside_raw_pool',
                 'unseen_target_suggestions')
    life = {key: lifecycle['summary'][key] for key in life_keys}
    real_evidence = None
    if evidence is not None:
        real_evidence = {mode: dict(ready=result['evidence_ready'],
                                    verified_count=len(result['source_evidence']['verified']),
                                    missing_count=len(result['source_evidence']['missing']))
                         for mode, result in evidence['stages'].items()}
        real_evidence['authorized_page_unchanged'] = evidence['authorized_page_unchanged']
    gates = dict(
        clean_rescues_retained=(rt['original']['supplemental_rank1']
                               >= comparison['original']['learned']['supplemental_rank1'] > 0),
        unrelated_order_and_work=not (rt['unrelated']['ordered_changes'] or rt['unrelated']['work_changes']),
        no_injected_suggestions=all(rt[m]['injected_suggestions'] == 0 for m in controls),
        no_route_regressions_or_target_false_positives=all(
            not (rt[m]['regressions'] or rt[m]['target_false_positives']) for m in controls),
        lifecycle_unchanged_clean_revoked=(life['enabled_suggestions'] > 0 and not any(
            life[k] for k in ('public_page_changes', 'negative_target_suggestions', 'revoked_target_suggestions'))),
        evidence_gain_after_correction=(None if real_evidence is None else
            real_evidence['authorized_page_unchanged'] and real_evidence['enabled']['ready']
            and not real_evidence['baseline']['ready'] and not real_evidence['revoked']['ready']),
    )
    outside = rt['original']
    return dict(route_comparison=comparison, lifecycle=life, joint_evidence=real_evidence, gates=gates,
                outside_raw_status=('not_evaluated' if not outside['outside_raw_cases'] else
                                    'observed' if outside['outside_raw_pool'] else 'no_rescue'),
                publication_ready=False,
                remaining_review=['input provenance', 'caller authorization and integration', 'release QA'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routes', type=Path, required=True)
    parser.add_argument('--lifecycle', type=Path, required=True)
    parser.add_argument('--evidence', type=Path)
    args = parser.parse_args()
    def load(path):
        return json.loads(path.read_text())
    print(json.dumps(aggregate(load(args.routes), load(args.lifecycle),
                               load(args.evidence) if args.evidence else None), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
