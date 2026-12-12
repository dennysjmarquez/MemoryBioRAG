from scripts.experimentos.evaluar_banco_desarrollo_rutas import Outcomes, choose, paired


def test_selection_uses_fixed_priority_and_reports_paired_losses():
    rows = []
    for i in range(20):
        rows.append(dict(actual=Outcomes(True, i < 12, 2),
                         C50=Outcomes(i != 0, i < 6, 1),
                         C67=Outcomes(i != 0, i < 6, 1),
                         R90=Outcomes(i < 17, False, 1)))
    winner, reports = choose(rows)
    assert winner == 'C50'
    assert reports['C50']['tables']['error'] == {'00': 8, '01': 0, '10': 6, '11': 6}
    assert reports['C50']['counts']['lost'] == 1
    assert not reports['R90']['passes']


def test_missing_information_and_new_errors_do_not_pass():
    changed = dict(actual=Outcomes(True, False, 1), C50=Outcomes(True, True, 2))
    original = dict(actual=Outcomes(True, True, 2), C50=Outcomes(True, False, 1))
    assert not paired([original] * 9, 'C50')['enough']
    assert not paired([original] * 10 + [changed], 'C50')['passes']
