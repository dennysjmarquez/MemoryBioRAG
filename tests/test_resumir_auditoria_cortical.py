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


def test_one_command_run_aggregates_without_leaking_case_ids(tmp_path):
    from scripts.experimentos.ejecutar_auditoria_cortical import run_audit
    from scripts.experimentos.medir_injerto_lexico import store

    source = tmp_path / 'source.db'
    with store(source) as memory:
        for node, text in [('private-disk', 'archivo volumen agotado'),
                           ('private-battery', 'circuito batería'), ('anchor', 'servidor')]:
            memory.percibir_corto_plazo(node, text)
            memory.consolidar_concepto(node)
    before = source.read_bytes()
    cases = [dict(target='private-disk', split='taught', train=dict(text='no cabía', context='servidor'),
                  success='zedvol agotado', hard_negatives=['private-battery'],
                  heldout=dict(text='zedvol saturado', context='servidor'),
                  negatives=[dict(text='zedvol recarga', context='batería')])]
    report = run_audit(source, cases, tmp_path)
    assert report['lifecycle']['enabled_suggestions'] == 1
    assert not report['lifecycle']['revoked_target_suggestions']
    assert report['joint_evidence'] is None
    assert 'private-disk' not in json.dumps(report)
    assert source.read_bytes() == before
