from core.memory.scoring import _calcular_jaccard
from scripts.experimentos.evaluar_puerta_competencia_rutas import masks, margin, similarity, veto, LIMIT


def test_independent_streams():
    calls = []

    class Stream:
        def __init__(self, seed):
            calls.append(seed)
            self.draws = iter((0, 3, 0, 3) if seed.endswith('positive') else (0, 0, 3, 3))

        def randrange(self, upper):
            assert upper == 4
            return next(self.draws)

    assert masks(4, 'neutro', 'case', stream=Stream) == ((True, False, True, False), (True, True, False, False))
    assert calls == ['217035:case:positive', '217035:case:negative']


def test_original_metric_exact_cut_and_strict_veto():
    q, a, b = ('abc' * 350, 'abc' * 350 + 'xyz', 'abd' * 350)
    assert LIMIT == 1024
    assert similarity(q, a) == _calcular_jaccard(None, q[:1024], a[:1024])
    assert margin(q, a, b) == _calcular_jaccard(None, q[:1024], a[:1024]) - _calcular_jaccard(None, q[:1024], b[:1024])
    assert veto(1e-12) and not veto(0) and not veto(-1e-12) and not veto(None)
