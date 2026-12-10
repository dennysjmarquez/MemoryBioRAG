import json
from pathlib import Path
import subprocess
import sys

from scripts.experimentos.medir_injerto_lexico import store


def test_audit_keeps_source_unchanged_and_outputs_only_counts(tmp_path, monkeypatch):
    path = tmp_path / 'source.db'
    monkeypatch.setenv('BIORAG_PATH', str(tmp_path / 'not-the-source.db'))
    with store(path) as db:
        for node, text in [('disk_full', 'volumen almacenamiento agotado'),
                           ('battery', 'circuito batería agotada'), ('anchor', 'operación del volumen')]:
            db.percibir_corto_plazo(node, text)
            db.consolidar_concepto(node)
    before = path.read_bytes()
    cases = tmp_path / 'cases.json'
    cases.write_text(json.dumps([dict(split='taught', target='disk_full',
        train=dict(text='qqzzvvu xzvvzz', context='servidor'), success='volumen agotado',
        heldout=dict(text='agotamiento volumen', context='servidor'), hard_negatives=['battery'],
        negatives=[dict(text='circuito batería', context='hardware')])]))
    script = Path(__file__).resolve().parents[1] / 'scripts/experimentos/auditar_cortical_mcp.py'
    result = subprocess.run([sys.executable, str(script), '--db', str(path), '--cases', str(cases)],
                            check=True, capture_output=True, text=True, timeout=120)
    report = json.loads(result.stdout)
    assert path.read_bytes() == before
    assert 'disk_full' not in result.stdout
    for counts in report['cortical'].values():
        assert counts['initial_routes'] == counts['confirmed_suggestions'] == 0
        assert counts['positive_queries'] == counts['negative_queries'] == 1
        assert counts['max_work']['inspected'] <= 64
    assert report['latent']['action_attempted'] == 1


def test_page_delta_separates_content_membership_and_order():
    from scripts.experimentos.auditar_cortical_mcp import page_delta

    a = {'concepto': 'a', 'edad_dias': 1}
    b = {'concepto': 'b', 'edad_dias': 2}
    start = {'resultados': [a, b]}
    assert page_delta(start, start) == ('identica', ())
    assert page_delta(start, {'resultados': [b, a]}) == ('orden_distinto', ())
    assert page_delta(start, {'resultados': [b]}) == ('miembros_distintos', ())
    assert page_delta(start, {'resultados': [a | {'edad_dias': 2}, b]}) == ('campos_distintos', ('edad_dias',))


def test_fresh_bank_rejects_exposed_targets_and_queries():
    import pytest
    from scripts.experimentos.auditar_cortical_mcp import validate_fresh_cases

    def case(i):
        return dict(target=f'node{i}', split='taught', train=dict(text=f'failed {i}'), success=f'found {i}',
                    heldout=dict(text=f'new {i}'), negatives=[dict(text=f'negative {i}')])

    fresh = [case(i) for i in range(5)]
    validate_fresh_cases(fresh, [case(10)])
    with pytest.raises(ValueError, match='más de cuatro'):
        validate_fresh_cases(fresh[:4], [case(10)])
    with pytest.raises(ValueError, match='objetivos expuestos'):
        validate_fresh_cases(fresh, [case(0)])
    with pytest.raises(ValueError, match='consultas expuestas'):
        validate_fresh_cases(fresh, [case(10) | {'heldout': {'text': 'NEW, 0'}}])
