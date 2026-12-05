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
