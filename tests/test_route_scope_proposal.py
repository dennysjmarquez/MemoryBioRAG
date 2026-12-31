from core.memory.route_intermediate_decision import Candidate
from core.memory.route_scope_proposal import interpret_and_compare


def test_proposer_only_sees_turn_and_cannot_supply_facts_or_destination():
    text = 'dos semanas con barrera'
    duration, detail = ('tiempo', '14d'), ('inicio', 'proteccion')
    payload = dict(episode_spans=[[0, 11], [16, 23]], negated_spans=[], other_episode_spans=[])

    def evaluate(propose):
        return interpret_and_compare(text, propose, registry={'dos semanas': duration, 'barrera': detail},
                                     candidates={'p': Candidate(frozenset({duration, detail})),
                                                 'n': Candidate(frozenset({duration}), frozenset({detail}))},
                                     routes={'p': (frozenset({duration}), detail)}, ordinary_visible=('x',))

    def propose(turn):
        assert turn == text
        return [payload]

    assert evaluate(propose) == 'p'
    assert evaluate(lambda _: [dict(payload, destination='p')]) is None
    assert evaluate(lambda _: [payload, dict(payload, episode_spans=[[0, 11]])]) is None
    assert evaluate(lambda _: [dict(payload, episode_spans=[[0, 11], [17, 23]])]) is None


def test_span_verification_does_not_prove_scope():
    text = 'dos semanas no el de barrera'
    duration, detail = ('tiempo', '14d'), ('inicio', 'proteccion')
    start = text.index('barrera')
    mistaken = dict(episode_spans=[[0, 11], [start, len(text)]], negated_spans=[], other_episode_spans=[])
    options = dict(registry={'dos semanas': duration, 'barrera': detail},
                   candidates={'p': Candidate(frozenset({duration, detail})),
                               'n': Candidate(frozenset({duration}), frozenset({detail}))},
                   routes={'p': (frozenset({duration}), detail)}, ordinary_visible=())
    # A provably visible phrase can still be misattributed by an interpreter.
    assert interpret_and_compare(text, lambda _: [mistaken], **options) == 'p'
    corrected = dict(mistaken, episode_spans=[[0, 11]], negated_spans=[[start, len(text)]])
    assert interpret_and_compare(text, lambda _: [mistaken, corrected], **options) is None


def test_independent_challenge_conserves_rescue_or_vetoes_scope_error():
    duration, detail = ('tiempo', '14d'), ('inicio', 'proteccion')
    options = dict(registry={'dos semanas': duration, 'barrera': detail},
                   candidates={'p': Candidate(frozenset({duration, detail})),
                               'n': Candidate(frozenset({duration}), frozenset({detail}))},
                   routes={'p': (frozenset({duration}), detail)}, ordinary_visible=())

    def reading(text, negate=False):
        start = text.index('barrera')
        span = [start, start + len('barrera')]
        return dict(episode_spans=[[0, 11]] if negate else [[0, 11], span],
                    negated_spans=[span] if negate else [], other_episode_spans=[])

    positive = 'dos semanas con barrera'
    negative = 'dos semanas pero queda excluida la barrera'
    propose = lambda text: [reading(text)]
    assert interpret_and_compare(positive, propose, challenge=lambda _: [], **options) == 'p'
    assert interpret_and_compare(negative, propose, **options) == 'p'
    assert interpret_and_compare(negative, propose, challenge=lambda text: [reading(text, True)], **options) is None
    assert interpret_and_compare(positive, propose, challenge=lambda _: None, **options) is None


def test_same_words_swapped_between_two_episodes_change_the_offer():
    duration, detail = ('tiempo', '14d'), ('inicio', 'proteccion')
    turns = (
        ('Busco el de dos semanas con barrera; el otro ya apareció.', True),
        ('Busco el de dos semanas; el otro con barrera ya apareció.', False),
    )
    assert sorted(turns[0][0].replace(';', '').split()) == sorted(turns[1][0].replace(';', '').split())
    for text, describes_requested_episode in turns:
        duration_start = text.index('dos semanas')
        detail_start = text.index('barrera')
        entry = (duration_start, duration_start + len('dos semanas'))
        clue = (detail_start, detail_start + len('barrera'))
        proposal = dict(episode_spans=[entry, clue] if describes_requested_episode else [entry],
                        negated_spans=[], other_episode_spans=[] if describes_requested_episode else [clue])
        result = interpret_and_compare(
            text, lambda _: [proposal], registry={'dos semanas': duration, 'barrera': detail},
            candidates={'p': Candidate(frozenset({duration, detail})),
                        'n': Candidate(frozenset({duration}), frozenset({detail}))},
            routes={'p': (frozenset({duration}), detail)}, ordinary_visible=('x',),
        )
        assert result == ('p' if describes_requested_episode else None)


def test_clause_zones_preserve_role_and_allow_exact_matches_inside():
    duration, detail = ('duration', 'six nights'), ('setting', 'ridge')
    options = dict(registry={'six nights': duration, 'ridge path': detail},
                   candidates={'p': Candidate(frozenset({duration, detail})),
                               'n': Candidate(frozenset({duration}), frozenset({detail}))},
                   routes={'p': (frozenset({duration}), detail)}, ordinary_visible=(), use_zones=True)
    for last_role in ('episode_spans', 'negated_spans', 'other_episode_spans'):
        turn = 'The job took six nights; it used the ridge path.'
        boundary = turn.index(';')
        roles = dict(episode_spans=[(0, boundary)], negated_spans=[], other_episode_spans=[])
        roles[last_role].append((boundary + 2, len(turn)))
        assert interpret_and_compare(turn, lambda _: [roles], **options) == (
            'p' if last_role == 'episode_spans' else None)
