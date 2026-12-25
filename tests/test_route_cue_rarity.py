from core.memory.route_cue_rarity import rare_anchors


def test_equivalence_is_explicit_and_distinct_from_literal():
    indexed = [('a', 'barro azul'), ('b', 'barro verde')]
    assert not rare_anchors(indexed, ['arcilla azul'])
    assert rare_anchors(indexed, ['arcilla azul'], equivalents={'arcilla azul': ['barro azul']}) == {
        'a': [dict(pista='barro azul', observada='arcilla azul', tipo='equivalencia_local', destinos=1)]}


def test_target_not_route_frequency_and_irrelevant_growth():
    indexed = [('a', 'barro azul'), ('a', 'barro azul')]
    baseline = rare_anchors(indexed, ['barro azul'])
    assert baseline['a'][0]['destinos'] == 1
    assert rare_anchors(indexed + [(str(i), f'vidrio {i}') for i in range(500)], ['barro azul']) == baseline
    ambiguous = rare_anchors(indexed + [('b', 'barro azul')], ['barro azul'])
    assert {e['destinos'] for values in ambiguous.values() for e in values} == {2}


def test_single_word_is_not_enough_for_this_diagnostic():
    assert not rare_anchors([('a', 'barro azul')], ['barro'], equivalents={'barro': ['barro azul']})
