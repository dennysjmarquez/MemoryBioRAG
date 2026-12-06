import pytest

from scripts.qa_pertinencia_motor import corroborate


def row(key='doc', certainty='evidencia_directa', score=.8):
    return dict(concepto=key, nivel_certeza=certainty, score_hibrido=score)


def test_requires_same_leader_and_motor_certainty():
    assert corroborate('doc', [row()])[0]
    assert not corroborate('doc', [row(key='other'), row()])[0]
    assert not corroborate('doc', [row(certainty='relacionado_confianza_media')])[0]
    assert not corroborate(None, [row()])[0]


@pytest.mark.parametrize('bad', [None, float('nan'), float('inf'), True, '1'])
def test_bad_engine_signals_are_not_evidence(bad):
    assert not corroborate('doc', [row(score=bad)])[0]


def test_archived_score_collision_is_not_an_activation_signal():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / 'scripts/fixtures/pertinencia_ciega'
    cases = json.loads((root / 'predicciones_motor.json').read_text())['cases']
    grades = json.loads((root / 'resultado_motor.json').read_text())
    positive, negative = 'sqlite3_directa', 'queue_neg_directa'
    yes, no = [cases[k]['corroboracion']['senales'][0] for k in (positive, negative)]
    assert yes['score_hibrido_base'] == no['score_hibrido_base'] == .5055
    assert grades['casos'][positive]['control']['respaldo']
    assert grades['casos'][negative]['control']['falso_respaldo']
    assert not corroborate(yes['concepto'], [yes])[0]
    assert not corroborate(no['concepto'], [no])[0]
    totals = grades['totales']
    assert totals['motor']['respaldo'] < totals['control']['respaldo']
