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


def test_paired_output_does_not_call_base_hit_exclusive():
    from scripts.experimentos.auditar_cortical_mcp import paired_routes

    empty = dict(resultados=[], sugerencias_confirmadas=[])
    hit = empty | dict(sugerencias_confirmadas=[{'concepto': 'target'}])
    report = paired_routes((empty, hit, empty, 'target'))
    assert report['exclusiva'] and report['revocacion_limpia'] and report['base_intacta']
    base = dict(resultados=[{'concepto': 'target'}])
    report = paired_routes((empty | base, hit | base, empty | base, 'target'))
    assert not report['exclusiva'] and report['revocacion_limpia'] is None


def test_stale_derivatives_do_not_reuse_the_original(tmp_path):
    import sqlite3
    from contextlib import closing
    from core.memory.correction_routes import CorrectionStore
    from scripts.experimentos.auditar_cortical_mcp import stale_reference_controls

    source = tmp_path / 'source.db'
    with closing(sqlite3.connect(source)) as conn, conn:
        conn.execute('CREATE TABLE largo_plazo(id, concepto, creado_en, categoria, contenido, estado)')
        conn.execute("INSERT INTO largo_plazo VALUES (1,'target',1,1,'original','activo')")
        store = CorrectionStore(conn)
        store.install()
        store.confirm(confirmation='k', scope='local', target='target', failed='disk error',
                      successful='volume full', context='server')

    def read(path, query):
        with closing(sqlite3.connect(path)) as conn:
            store = CorrectionStore(conn)
            out = store.suggest(scope='local', snapshot=store.snapshot(scope='local'), query=query,
                                enabled=True, authorize_node=lambda _: True)
        return {'sugerencias_confirmadas': [{'concepto': row['target']} for row in out]}

    q = dict(text='volume error', context='server')
    assert read(source, q)['sugerencias_confirmadas']
    out = stale_reference_controls(source, tmp_path, 'target', q, read)
    assert out == {'editada': False, 'borrada': False, 'dormida': False}
    assert read(source, q)['sugerencias_confirmadas']


def test_blind_selection_and_inactive_preflight(tmp_path):
    import sqlite3
    import pytest
    from contextlib import closing
    from scripts.experimentos.preflight_rutas import select, verify_targets, fingerprints

    def episode(i):
        return dict(episode_at=f'2026-01-{i+1:02}T00:00:00Z', episode_id=f'key{i}',
                    split='taught', target=f'node{i}', train=dict(text=f'old{i}', context='topic'),
                    success=f'found{i}', heldout=dict(text=f'reserved{i}', context='topic'),
                    negatives=[dict(text=f'other{i}', context='topic')], hard_negatives=[f'alternate{i}'])

    pool = [episode(i) for i in range(10)]
    chosen, excluded = select(pool[::-1], pool[:1])
    assert excluded == 1
    assert [r['target'] for r in chosen] == [f'node{i}' for i in range(1, 9)]
    db = tmp_path / 'frozen.db'
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute('CREATE TABLE largo_plazo(concepto, estado)')
        conn.executemany('INSERT INTO largo_plazo VALUES (?, ?)', [(r['target'], 'activo') for r in chosen])
    verify_targets(db, chosen)
    assert fingerprints(db, chosen) == fingerprints(db, select(pool, pool[:1])[0])
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE largo_plazo SET estado='dormido' WHERE concepto='node1'")
    with pytest.raises(ValueError, match='inactivo'):
        verify_targets(db, chosen)


def test_verdict_distinguishes_missing_controls_from_valid_negative():
    from collections import Counter
    from scripts.experimentos.auditar_cortical_mcp import route_verdict

    controls = {f'{control}_reached_sleep': 1 for control in ('no_action', 'reformulation', 'revoked')}
    rows = [dict(aprendida=False, exclusiva=None, activa=None) for _ in range(8)]
    report = dict(controls, episodes=rows, heldout_transfer=Counter(), active_after_revocation=0)
    assert route_verdict(report)[0] == 'fracaso'
    assert route_verdict(report | {'no_action_reached_sleep': 0})[0] == 'no_concluyente'
    for row in rows[:4]:
        row.update(aprendida=True, exclusiva=True, activa=True, revocacion_limpia=True,
                   control_obsoleto_sensible=True,
                   referencias_obsoletas_sugeridas=dict(editada=False, borrada=False, dormida=False))
    assert route_verdict(report)[0] == 'exito'
    rows[0]['referencias_obsoletas_sugeridas']['editada'] = True
    assert route_verdict(report) == ('no_concluyente', 'referencia_obsoleta_emitida')
