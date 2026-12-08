from scripts.experimentos.medir_rutas_correccion import Routes, combine, overlaps, summarize


def test_confirmed_success_bridge_no_failed_word_overlap():
    training = [dict(target='disk', train=dict(text='no cabía nada', context='servidor'),
                     success='volumen colmado')]
    q = dict(text='volumen saturado', context='servidor')
    assert not overlaps(q['text'], training[0]['train']['text'])['words']
    assert Routes(training, False).search(q)[0] == []
    route = Routes(training, True)
    top, work, evidence = route.search(q)
    assert top == ['disk']
    assert evidence['disk'][0]['source'] == 'confirmed_success'
    assert evidence['disk'][0]['query_words'] == ['volumen']
    assert route.search(dict(q, context='batería'))[0] == []
    assert route.search(dict(text='misterio', context='servidor'))[0] == []
    assert all(work[k] <= limit for k, limit in dict(probes=8, posting_reads=64, inspected=16).items())

    # Synthetic engine outcomes, explicitly simulated rather than inferred from real SQLite.
    base = ['a', 'b', 'c', 'd', 'e']
    def row(kind, target, raw, ids, split='taught'):
        empty = dict(**combine(base, [], []), work=work)
        return dict(kind=kind, split=split, target=target, raw_pool_hit=raw, base=base,
                    arms=dict(hybrid=empty, alias=empty, learned=dict(**combine(base, [], ids), work=work)))
    rows = [row('heldout','disk',False,top), row('negative','disk',False,[]),
            row('heldout','a',True,top), row('heldout','unknown',False,top,'unseen')]
    stats = summarize({'original': rows, 'unrelated': list(rows)})
    learned = stats['unrelated']['taught']['learned']
    assert learned['outside_raw_pool'] == learned['outside_raw_cases'] == 1
    assert learned['target_false_positives'] == learned['regressions'] == 0
    assert learned['ordered_changes'] == learned['work_changes'] == 0
    assert stats['original']['unseen']['learned']['outside_raw_pool'] == 0


def test_shadow_replay_bounds(tmp_path):
    from scripts.experimentos.medir_rutas_correccion import benchmark, store

    source = tmp_path / 'source.db'
    with store(source) as db:
        for node, text in [('disk', 'archivo almacenamiento agotado'), ('battery', 'circuito voltaje'),
                           ('other', 'proceso servidor')]:
            db.percibir_corto_plazo(node, text)
            db.consolidar_concepto(node)
    before = source.read_bytes()
    case = dict(target='disk', split='taught', train=dict(text='no cabía nada', context='servidor'),
                success='zedvol agotado', hard_negatives=['battery'],
                heldout=dict(text='zedvol saturado', context='servidor'),
                negatives=[dict(text='zedvol recarga', context='batería')])
    reports = benchmark(source, [case], tmp_path)
    for mode, rows in reports.items():
        if mode != 'collision_routes':
            assert rows[0]['arms']['learned']['evidence']['disk']
        assert not rows[1]['arms']['learned']['evidence']
        for row in rows:
            for arm in row['arms'].values():
                assert all(arm['work'][k] <= limit for k, limit in
                           dict(probes=32, posting_reads=256, inspected=64).items())
    assert source.read_bytes() == before
    stats = summarize(reports)['original']['taught']['learned']
    assert stats['outside_raw_pool'] == 1
    assert stats['target_false_positives'] == stats['regressions'] == 0
    unrelated = summarize(reports)['unrelated']['taught']['learned']
    assert unrelated['ordered_changes'] == unrelated['work_changes'] == 0
    assert set(reports) == {'original', 'unrelated', 'collision_corpus', 'collision_routes'}
    assert 'raw_pool_hit' in reports['original'][0]['base_with_context']
    collisions = summarize(reports)['collision_routes']['taught']
    assert collisions['learned_unguarded']['injected_route_proposals'] > 0
    assert collisions['learned']['injected_route_proposals'] == 0
    assert collisions['learned']['queries_with_route_abstention'] > 0
    assert collisions['learned']['reintroduced_ambiguities'] == 0
    corpus = summarize(reports)['collision_corpus']['taught']
    assert corpus['learned_duplicate_guard']['injected_suggestions'] == 0
    assert corpus['learned_duplicate_guard']['supplemental_rescues'] == 1
    for row in reports['collision_routes']:
        guarded = row['arms']['learned']
        assert not set(guarded['supplemental']) & set(guarded['ambiguous_routes'])
        assert guarded['top5'] == row['base']


def test_guard_detects_duplicate_beyond_posting_cap_and_allows_new_evidence():
    training = [dict(target=f'a{i}', train=dict(text='volumen colmado', context='servidor'),
                     success='volumen colmado') for i in range(10)]
    training.append(dict(target='real', train=dict(text='volumen saturado', context='servidor oficina'),
                         success='volumen saturado'))
    index = Routes(training, True)
    audit = {}
    assert index.search(dict(text='volumen colmado', context='servidor'), guard=True, audit=audit)[0] == []
    assert audit['ambiguous_routes']
    assert index.search(dict(text='volumen saturado', context='oficina'), guard=True)[0] == ['real']


def test_combined_veto_keeps_public_page_and_blocks_both_sources():
    assert combine(['base'], ['ambiguous', 'safe'], ['route', 'ambiguous'], ['ambiguous', 'base']) == {
        'top5': ['base'], 'supplemental': ['route', 'safe'],
    }


def test_duplicate_guard_does_not_pick_arbitrary_copy():
    from scripts.experimentos.medir_rutas_correccion import duplicate_content_ids

    assert duplicate_content_ids([('a', 'Pestaña  uno'), ('b', 'PESTAÑA\nuno'),
                                  ('c', 'Pestaña dos'), ('empty', None)]) == {'a', 'b'}


def test_route_gate_does_not_treat_function_words_as_evidence():
    route = Routes([dict(target='disk', train=dict(text='error de espacio', context='en servidor'),
                         success='volumen agotado')], True)
    assert route.search(dict(text='volumen nuevo', context='en portátil'), guard=True)[0] == []
    assert route.search(dict(text='parte de otra cosa', context='servidor'), guard=True)[0] == []
    assert route.search(dict(text='volumen nuevo', context='servidor'), guard=True)[0] == ['disk']
