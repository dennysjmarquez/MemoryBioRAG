import pytest

from core.memory.route_intermediate_decision import Candidate, direct_destination
from core.memory.route_intermediate_language import spontaneous_facts

D = ('duracion', '14d')
P = ('finalidad_inicial', 'proteccion')
N = ('finalidad_inicial', 'capacitación')
# Open development registry, not independent evidence of generalization.
REGISTRY = {'14 días': D, 'dos semanas': D, 'bloque de protección': P,
            'barrera para proteger': P, 'taller de capacitación': N}
CANDIDATES = {'p': Candidate(frozenset({D, P}), frozenset({N})),
              'n': Candidate(frozenset({D, N}), frozenset({P}))}


@pytest.mark.parametrize('turn, expected', [
    ('¿Cuál era ese trabajo de dos semanas pensado como barrera para proteger?', 'p'),
    ('¿Cuál fue el de dos semanas del taller de capacitación?', None),
    ('¿El de dos semanas?', None),
    ('El de dos semanas que no era una barrera para proteger', None),
    ('El de dos semanas con el «bloque de protección» que dijiste', None),
    ('El de dos semanas con una barrera. Para proteger el otro.', None),
    ('El de dos semanas que hacía de escudo', None),
    ('Ninguno; era otro', None),
])
def test_text_to_rescue_with_fixed_ordinary_response(turn, expected):
    def run(routes):
        return direct_destination(spontaneous=spontaneous_facts(turn, REGISTRY),
                                  contradictions=(), candidates=CANDIDATES, routes=routes,
                                  ordinary_visible=('x',))
    assert run({}) is None
    assert run({'p': (frozenset({D}), P)}) == expected


def test_two_renderings_are_one_fact():
    assert spontaneous_facts('dos semanas, o sea 14 días', REGISTRY) == frozenset({D})


def test_frozen_registry_rejects_post_freeze_edits(tmp_path):
    import hashlib
    from core.memory.route_intermediate_language import load_frozen_registry

    path = tmp_path / 'registry.json'
    data = b'{"dos semanas": ["duracion", "14d"]}'
    path.write_bytes(data)
    seal = hashlib.sha256(data).hexdigest()
    assert load_frozen_registry(path, seal) == {'dos semanas': D}
    path.write_bytes(data + b'\n')
    with pytest.raises(ValueError, match='frozen'):
        load_frozen_registry(path, seal)


def test_frozen_registry_rejects_ambiguous_normalized_keys(tmp_path):
    import hashlib
    from core.memory.route_intermediate_language import load_frozen_registry

    path = tmp_path / 'registry.json'
    data = b'{"dos semanas": ["duracion", "14d"], "DOS  SEMANAS": ["duracion", "15d"]}'
    path.write_bytes(data)
    with pytest.raises(ValueError, match='invalid registry'):
        load_frozen_registry(path, hashlib.sha256(data).hexdigest())


def test_span_binding_keeps_framing_out_of_lexical_evidence():
    from core.memory.route_intermediate_language import bind_user_spans

    registry = {'waiting area': ('lugar', 'sala_espera')}
    original = 'Where did it say waiting area?'
    start = original.index('waiting area')
    spans = ((start, start + len('waiting area')),)
    assert bind_user_spans(original, spans, registry) == frozenset(registry.values())
    assert bind_user_spans(original.replace('waiting area', 'loading area'), spans, registry) is None
    assert bind_user_spans('xwaiting area', ((1, 13),), registry) is None
    assert bind_user_spans(original, spans * 2, registry) is None


def test_same_phrase_has_different_effect_by_scope():
    from core.memory.route_intermediate_language import bind_scoped_reading

    anchor = 'barrera para proteger'
    duration = 'dos semanas'
    for wording, role, expected in [
        ('¿El de dos semanas, diseñado como barrera para proteger?', 'episode', 'p'),
        ('El de dos semanas, no el de la barrera para proteger.', 'negated', None),
        ('El de dos semanas. La barrera para proteger era de otro trabajo.', 'other', None),
    ]:
        def span(value):
            start = wording.index(value)
            return (start, start + len(value))

        reading = bind_scoped_reading(
            wording, episode_spans=(span(duration),) + ((span(anchor),) if role == 'episode' else ()),
            negated_spans=(span(anchor),) if role == 'negated' else (),
            other_episode_spans=(span(anchor),) if role == 'other' else (), registry=REGISTRY,
        )
        assert reading is not None
        assert direct_destination(spontaneous=reading.facts, contradictions=reading.contradictions,
                                  candidates=CANDIDATES, routes={'p': (frozenset({D}), P)},
                                  ordinary_visible=('x',)) == expected
