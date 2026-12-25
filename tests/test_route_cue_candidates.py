from core.memory.route_cue_candidates import MAX_CUES, MAX_PROBES, select_cues


def test_only_verified_misses_are_kept_as_literal_spans():
    question = '¿Cómo sonaba aquel Viento  Azul de madrugada?'
    def probe(span):
        return {'Viento  Azul': True, 'de madrugada': False}.get(span)
    assert select_cues(question, probe) == ('Viento  Azul',)


def test_limits_and_repeatability():
    text = ' '.join(f'termino{i}' for i in range(60))
    probes = []
    assert select_cues(text, lambda span: probes.append(span)) == ()
    assert len(probes) == len(set(probes)) == MAX_PROBES
    expected = select_cues(text, lambda _: True)
    assert len(expected) == MAX_CUES
    assert select_cues(text, lambda _: True) == expected


def test_missing_or_overlong_question_never_probes():
    def unexpected(_):
        raise AssertionError('unexpected probe')
    for value in (None, '', 'x' * 1001):
        assert select_cues(value, unexpected) == ()


def test_frozen_anchors_only_receive_priority_not_eligibility():
    calls = []

    def probe(text):
        calls.append(text)
        return text != 'base de datos'

    retained = select_cues('¿Dónde quedó la base de datos lunar azul?', probe,
                           lexical_anchors=('base de datos', 'frase ausente'))
    assert calls[0] == 'base de datos'
    assert 'base de datos' not in retained
    assert 'frase ausente' not in calls
    assert len(retained) <= 4
    assert len(calls) <= 16
