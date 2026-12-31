import sqlite3

from core.memory.source_evidence import SectionRef, section_digest, verify_sections


def test_opens_table_not_intro_and_checks_declared_coverage():
    intro = 'Descripción general, ningún campo enumerado.\n'
    table = '| campo | tipo |\n| canal | texto |'
    rules = 'Excluir pruebas. Convertir divisas.'
    with sqlite3.connect(':memory:') as conn:
        conn.execute('CREATE TABLE largo_plazo(id INTEGER PRIMARY KEY, concepto, contenido, estado)')
        conn.executemany('INSERT INTO largo_plazo VALUES (?,?,?,?)', [
            (1, 'esquema', intro + table, 'activo'), (2, 'reglas', rules, 'activo')])
        refs = [SectionRef('tabla', 'esquema', 1, len(intro), len(table), section_digest(table)),
                SectionRef('trials', 'reglas', 2, 0, 16, section_digest(rules[:16])),
                SectionRef('divisa', 'reglas', 2, 17, len(rules)-17, section_digest(rules[17:]))]
        opened = verify_sections(conn, ['tabla'], refs[:1], authorize=lambda _: True)
        assert opened['status'] == 'complete' and opened['verified'][0]['text'] == table
        incomplete = verify_sections(conn, ['trials', 'divisa', 'comisión'], refs[1:], authorize=lambda _: True)
        assert incomplete['missing'] == ['comisión'] and incomplete['source_reads'] == 2
        denied = verify_sections(conn, ['tabla'], refs[:1], authorize=lambda _: False)
        assert denied['verified'] == [] and denied['source_reads'] == 0
        conn.execute("UPDATE largo_plazo SET contenido=replace(contenido,'canal','origen') WHERE id=1")
        changed = verify_sections(conn, ['tabla'], refs[:1], authorize=lambda _: True)
        assert changed['status'] == 'incomplete' and changed['verified'] == []


def test_shadow_adapter_does_not_open_sections_when_off_and_marks_missing_when_on():
    from core.memory.correction_routes import CorrectionStore, search_with_corrections

    class Memory:
        def __init__(self, conn):
            self.conn = conn

        def buscar_por_frase(self, text, limite):
            return [('summary', 'preview', 1., 'activo', .8, '')], 1

    with sqlite3.connect(':memory:') as conn:
        memory = Memory(conn)
        off = search_with_corrections(memory, 'MRR', required_sections=['comisión'])
        assert 'source_evidence' not in off
        store = CorrectionStore(conn)
        store.install()
        conn.commit()
        on = search_with_corrections(memory, 'MRR', enabled=True, scope='audit',
                                     snapshot=store.snapshot(scope='audit'), authorize_node=lambda _: False, candidate_filter=lambda _: False,
                                     required_sections=['comisión'], section_filter=lambda _: False)
        assert on['base'] == off['base'] and on['total'] == off['total']
        assert not on['evidence_ready'] and on['source_evidence']['missing'] == ['comisión']


def test_operator_policy_blocks_superseded_source_before_opening():
    from dataclasses import asdict
    from core.contextual.ledger import Claim, Ledger
    from scripts.experimentos.verificar_evidencia_local import verify

    class Memory:
        def __init__(self, conn):
            self.conn = conn

        def buscar_por_frase(self, text, limite):
            return [('old', 'not for output', 1., 'activo', .9, ''),
                    ('private', 'secret', 1., 'activo', .8, '')], 2

    with sqlite3.connect(':memory:') as conn:
        conn.execute('CREATE TABLE largo_plazo(id INTEGER PRIMARY KEY, concepto, contenido, estado)')
        conn.executemany('INSERT INTO largo_plazo VALUES (?,?,?,?)',
                         [(1, 'old', 'gross', 'activo'), (2, 'new', 'net', 'activo')])
        conn.commit()
        ledger = Ledger(conn)
        ledger.add(Claim('old', 'old', 'income', 'formula', 'finance', 'gross', 'wiki', 0., confirmed=True))
        ledger.add(Claim('new', 'new', 'income', 'formula', 'finance', 'net', 'policy', 1., confirmed=True))
        ledger.supersede('new', 'old', 'manual revision')
        policy = {'finance': dict(nodes=['old', 'new'], requirements={
            'formula': dict(entity='income', attribute='formula', at=2.)})}
        q = dict(scope='finance', text='ingresos', required_sections=['formula'])
        old = asdict(SectionRef('formula', 'old', 1, 0, 5, section_digest('gross')))
        new = asdict(SectionRef('formula', 'new', 2, 0, 3, section_digest('net')))
        rejected = verify(Memory(conn), dict(q, sections=[dict(ref=old)]), policy)
        assert rejected['source_evidence']['source_reads'] == 0
        assert rejected['section_decisions']['formula'] == 'retrieval_gap'
        assert rejected['authorized_base'] == ['old'] and not rejected['evidence_ready']
        resolved = verify(Memory(conn), dict(q, sections=[dict(ref=new)]), policy)
        assert resolved['evidence_ready'] and resolved['source_evidence']['verified'][0]['text'] == 'net'


def test_joint_replay_opens_evidence_only_while_route_is_active(tmp_path):
    from dataclasses import asdict
    from scripts.experimentos.medir_injerto_lexico import store
    from scripts.experimentos.verificar_evidencia_local import replay_joint

    source = tmp_path / 'source.db'
    body = '| canal | texto |'
    with store(source) as memory:
        memory.percibir_corto_plazo('schema', body)
        memory.consolidar_concepto('schema')
        row_id, = memory.conn.execute("SELECT id FROM largo_plazo WHERE concepto='schema'").fetchone()
    before = source.read_bytes()
    ref = asdict(SectionRef('tabla', 'schema', row_id, 0, len(body), section_digest(body)))
    request = dict(scope='local', text='zedvol saturado', context='servidor',
                   required_sections=['tabla'], sections=[dict(ref=ref)])
    policy = {'local': dict(nodes=['schema'], requirements={'tabla': 'static'})}
    events = [dict(confirmation='event', scope='local', target='schema', failed='no cabía',
                   successful='zedvol agotado', context='servidor')]
    result = replay_joint(source, tmp_path, request, policy, events)
    stages = result['stages']
    assert result['authorized_page_unchanged']
    assert stages['enabled']['evidence_ready'] and stages['enabled']['authorized_supplemental'] == ['schema']
    assert stages['enabled']['source_evidence']['verified'][0]['text'] == body
    for mode in ('baseline', 'revoked'):
        assert not stages[mode]['evidence_ready'] and stages[mode]['source_evidence']['source_reads'] == 0
    assert source.read_bytes() == before


def test_policy_contract_prevents_request_from_omitting_a_rule(tmp_path):
    from dataclasses import asdict
    from scripts.experimentos.medir_injerto_lexico import store
    from scripts.experimentos.verificar_evidencia_local import verify

    with store(tmp_path / 'contracts.db') as memory:
        memory.percibir_corto_plazo('reglas', 'Excluir trials.')
        memory.consolidar_concepto('reglas')
        id_, = memory.conn.execute("SELECT id FROM largo_plazo WHERE concepto='reglas'").fetchone()
        ref = asdict(SectionRef('trials', 'reglas', id_, 0, 15, section_digest('Excluir trials.')))
        policy = {'finance': dict(nodes=['reglas'], requirements={'trials': 'static', 'fee': 'static'},
                                  contracts={'mrr': ['trials', 'fee']})}
        request = dict(scope='finance', contract='mrr', text='reglas',
                       required_sections=['trials'], sections=[dict(ref=ref)])
        result = verify(memory, request, policy)
        assert not result['evidence_ready'] and result['source_evidence']['missing'] == ['fee']
        assert [r['requirement'] for r in result['source_evidence']['verified']] == ['trials']


def test_public_shadow_cli_rejects_configured_db_before_opening(tmp_path, monkeypatch, capsys):
    import pytest
    from core.cli import dispatch_early
    import core.paths

    db = tmp_path / 'active.db'
    db.touch()
    monkeypatch.setattr(core.paths, 'resolve_db_path', lambda: db)
    with pytest.raises(SystemExit) as exc:
        dispatch_early(['evidencia-sombra', '--db', str(db), '--request', 'unused', '--policy', 'unused'])
    assert exc.value.code == 2
    assert 'not the configured active database' in capsys.readouterr().err
    assert db.stat().st_size == 0


def test_public_shadow_cli_returns_only_authorized_original(tmp_path, capsys):
    from dataclasses import asdict
    import json
    from core.cli import dispatch_early
    from scripts.experimentos.medir_injerto_lexico import store

    source = tmp_path / 'backup.db'
    body = '| canal | texto |'
    with store(source) as memory:
        memory.percibir_corto_plazo('schema', body)
        memory.consolidar_concepto('schema')
        row_id, = memory.conn.execute("SELECT id FROM largo_plazo WHERE concepto='schema'").fetchone()
    capsys.readouterr()
    before = source.read_bytes()
    request = tmp_path / 'request.json'
    policy = tmp_path / 'policy.json'
    ref = asdict(SectionRef('table', 'schema', row_id, 0, len(body), section_digest(body)))
    request.write_text(json.dumps(dict(scope='local', contract='schema', text='schema', sections=[dict(ref=ref)])))
    policy.write_text(json.dumps({'local': dict(nodes=['schema'], requirements={'table': 'static'},
                                                contracts={'schema': ['table']})}))
    assert dispatch_early(['evidencia-sombra', '--db', str(source), '--request', str(request), '--policy', str(policy)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report['evidence_ready'] and report['source_evidence']['verified'][0]['text'] == body
    assert source.read_bytes() == before
