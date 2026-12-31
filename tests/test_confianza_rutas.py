from scripts.experimentos.preflight_confianza_rutas import masks, generate_development


def test_masks_use_separate_streams_and_not_copies_or_inverses():
    seen = []

    class Stream:
        def __init__(self, seed):
            seen.append(seed)
            self.value = 0 if seed.endswith(':positive') else 3

        def randrange(self, _):
            return self.value

    assert masks(4, 'neutro', 'probe', stream=Stream) == ((True,) * 4, (False,) * 4)
    assert seen == ['217034:probe:positive', '217034:probe:negative']
    pairs = [c['masks'] for c in generate_development() if c['cell'][1] == 'neutro']
    assert any(a != b and a != tuple(not x for x in b) for a, b in pairs)
    assert any(a == b for a, b in pairs)
    assert any(a != b for a, b in pairs)
