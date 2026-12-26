from scripts.experimentos.contraste_alcance_rutas import cases, run


def test_report_separates_negation_from_wrong_episode():
    proposed = {i: [dict(episode_spans=spans, negated_spans=[], other_episode_spans=[])]
                for i, (_, spans, *_) in enumerate(cases())}
    report = run(proposed, by_role=True)
    arm = 'alcance_propuesto'
    assert report['totales'][arm]['indebidas'] == 12
    assert report['por_tipo']['negacion'][arm]['indebidas'] == 6
    assert report['por_tipo']['otro_episodio'][arm]['indebidas'] == 6
    assert report['por_tipo']['afirmacion'][arm]['aciertos'] == 6
