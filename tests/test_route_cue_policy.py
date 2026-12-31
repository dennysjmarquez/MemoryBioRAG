from core.memory.route_cue_policy import select_offer


def test_conservative_offer_and_controls():
    rows = [('route', 'target', 'vidrio lunar', '¿Dónde guardé el vidrio lunar azul?', 'stamp')]
    assert select_offer(rows, '¿El vidrio lunar azul dónde lo guardé?') == (
        'route', 'target', ['vidrio lunar'], 'stamp')
    for question in ('No era el vidrio lunar azul', 'Vidrio lunar rojo', '¿Vidrio?'):
        assert select_offer(rows, question) is None
    assert select_offer(rows + [('other', 'other', 'vidrio lunar', 'vidrio lunar rojo', 'v')],
                        'vidrio lunar azul') is None
