from core.memory.route_synset_bridge import unique_synset_bridges


def test_reverse_lookup_does_not_need_evaluation_queries():
    mapping = {'frase destino': {'s'}, 'frase alterna': {'s'}, 'frase ambigua': {'s', 'n'}}
    options = ['frase ambigua', 'frase alterna', 'frase destino', 'otra frase']
    assert unique_synset_bridges(['frase destino'], senses=lambda x: mapping.get(x, ()),
                                 renderings=lambda _: options) == {'frase alterna': 'frase destino'}


def test_shared_rendering_never_chooses_between_anchors():
    options = ['primer ancla', 'segunda ancla', 'otra forma']
    assert unique_synset_bridges(options[:2], senses=lambda _: {'s'},
                                 renderings=lambda _: options) == {}
