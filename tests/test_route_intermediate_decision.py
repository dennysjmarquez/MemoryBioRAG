import pytest

from core.memory.route_intermediate_decision import Candidate, direct_destination

D = ('duracion', '14d')
P = ('inicio', 'proteccion')
N = ('inicio', 'entrevistas')


@pytest.mark.parametrize('target, clue, other', [('p', P, N), ('n', N, P)])
def test_same_ordinary_response_when_route_is_reversed(target, clue, other):
    def run(facts, *, negative=(), ordinary=('x',), competing=None):
        return direct_destination(
            spontaneous=facts, contradictions=negative, ordinary_visible=ordinary,
            routes={target: (frozenset({D}), clue)},
            candidates=competing if competing is not None else {
                'p': Candidate(frozenset({D, P}), frozenset({N})),
                'n': Candidate(frozenset({D, N}), frozenset({P})),
            },
        )
    assert run({D, clue}) == target
    assert run({D, other}) is None
    assert run({D}) is None
    assert run({D, clue}, negative={clue}) is None
    assert run({D, clue}, ordinary=('x', target)) is None
    assert run({D, clue}, competing={target: Candidate(frozenset({D, clue})),
                                     'unknown': Candidate(frozenset({D}))}) is None
    assert run({D, clue}, competing={target: Candidate(frozenset({D, clue})),
                                     'shared': Candidate(frozenset({D, clue}))}) is None


def test_fallback_resolves_by_agreement_not_provider_order_or_vote_count():
    from core.memory.route_intermediate_decision import Reading, resolve_readings

    def run(readings):
        return resolve_readings(readings, candidates={
            'p': Candidate(frozenset({D, P}), frozenset({N})),
            'n': Candidate(frozenset({D, N}), frozenset({P})),
        }, routes={'p': (frozenset({D}), P), 'n': (frozenset({D}), N)}, ordinary_visible=('x',))

    p = Reading(frozenset({D, P}))
    n = Reading(frozenset({D, N}))
    weak = Reading(frozenset({D}))
    contradicted = Reading(p.facts, frozenset({P}))
    assert run([p, p]) == 'p'
    assert run([p, p, n]) is None
    assert run([n, p, p]) is None
    assert run([p, weak]) is None
    assert run([p, contradicted]) is None
    assert run([]) is None
    assert run([p] * 9) is None


def test_intermediate_ablation_separates_offer_from_clarification():
    from core.memory.route_intermediate_decision import clarification_contrast

    incomplete = {'p': Candidate(frozenset({D}), frozenset({N})),
                  'n': Candidate(frozenset({D, N}), frozenset({P}))}
    verified = {**incomplete, 'p': Candidate(frozenset({D, P}), frozenset({N}))}

    def offer(candidates, facts):
        return direct_destination(spontaneous=facts, contradictions=(), candidates=candidates,
                                  routes={'p': (frozenset({D}), P)}, ordinary_visible=('x',))

    assert offer(incomplete, {D, P}) is None
    assert offer(verified, {D, P}) == 'p'
    assert offer(verified, {D}) is None
    assert offer(verified, {D, N}) is None
    assert clarification_contrast(candidates=incomplete, observed={D}) is None
    question = clarification_contrast(candidates=verified, observed={D})
    assert question == tuple(sorted((N, P)))
    assert clarification_contrast(candidates=dict(reversed(tuple(verified.items()))), observed={D}) == question
    assert clarification_contrast(candidates=verified, observed={D, P}) is None
