import json
from pathlib import Path

import pytest

from scripts.qa_pertinencia import relevant_fragment


CASES = json.loads((Path(__file__).resolve().parents[1] /
                    'scripts/fixtures/pertinencia/casos.json').read_text())


@pytest.mark.parametrize('case', CASES, ids=[c['id'] for c in CASES])
def test_control_does_not_use_gold_or_document_title(case):
    quote = relevant_fragment(case['pregunta'], case['texto'])
    assert bool(quote) == case['cita']
    if quote:
        assert quote in case['texto']


def test_followup_citation_checks_title_and_relation_without_gold(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from qa_torneo_ampliado import draft

    for case in CASES:
        question = {'query': case['pregunta']}
        rows = [(1, 'berilo', {'concepto': 'nota',
                              'contenido': 'Expediente berilo. ' + case['texto']})]
        assert (draft(question, rows, gate=relevant_fragment)['cita'] == 'nota') == case['cita']
        assert draft(question, [(1, 'otro', rows[0][2])], gate=relevant_fragment)['cita'] is None
