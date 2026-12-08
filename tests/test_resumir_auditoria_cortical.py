import json

from scripts.experimentos.resumir_auditoria_cortical import aggregate


def test_only_aggregate_metrics_and_pending_gates_are_exposed():
    row = dict(supplemental_rank1=4, supplemental_rescues=4, injected_suggestions=0,
               target_false_positives=0, regressions=0, ordered_changes=0, work_changes=0,
               outside_raw_cases=0, outside_raw_pool=0, outside_with_context_pool=0,
               target='private-id')
    routes = {'summary': {mode: {'taught': {'learned': row, 'learned_duplicate_guard': row}}
                          for mode in ('original', 'unrelated', 'collision_corpus', 'collision_routes')}}
    lifecycle = {'summary': dict(public_page_changes=0, enabled_suggestions=4, negative_target_suggestions=0,
                                 revoked_target_suggestions=0, outside_raw_cases=0, outside_raw_pool=0,
                                 unseen_target_suggestions=0), 'rows': ['private-id']}
    report = aggregate(routes, lifecycle)
    assert report['outside_raw_status'] == 'not_evaluated'
    assert report['gates']['evidence_gain_after_correction'] is None
    assert report['gates']['clean_rescues_retained'] and not report['publication_ready']
    assert 'private-id' not in json.dumps(report)
