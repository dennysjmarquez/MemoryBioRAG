from dataclasses import replace

from unittest import TestCase

from core.memory.route_candidate_policy import CandidateScope, CandidateState, decide_verdict

SCOPE = CandidateScope('memory', 'connection', 'episode')
STATE = CandidateState(SCOPE, 300, 'stamp')


def decide(**overrides):
    args = dict(enabled=True, candidate=STATE, scope=SCOPE, now=299,
                verdict='confirmar', active_stamp=lambda: 'stamp')
    return decide_verdict(**(args | overrides))


class TestRouteCandidatePolicy(TestCase):
    def test_unavailable_does_not_inspect_target(self):
        cases = [
            {'enabled': False}, {'candidate': None}, {'now': 300}, {'now': 301},
            {'scope': replace(SCOPE, memory='other')},
            {'scope': replace(SCOPE, connection='other')},
            {'scope': replace(SCOPE, episode='other')},
        ]
        def unexpected_lookup():
            self.fail("target lookup before scope and expiry checks")

        for overrides in cases:
            with self.subTest(**overrides):
                self.assertEqual(decide(active_stamp=unexpected_lookup, **overrides), "no_disponible")

    def test_verdict_state_and_node_integrity(self):
        assert decide() == 'registrar'
        assert decide(verdict='descartar') == 'registrar'
        assert decide(verdict=True) == 'veredicto_invalido'
        assert decide(active_stamp=lambda: None) == 'no_disponible'
        assert decide(active_stamp=lambda: 'changed') == 'no_disponible'
        confirmed = replace(STATE, verdict='confirmar')
        assert decide(candidate=confirmed) == 'ya_registrado'
        assert decide(candidate=confirmed, verdict='descartar') == 'conflicto'
