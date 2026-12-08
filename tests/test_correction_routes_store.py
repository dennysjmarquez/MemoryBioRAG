import sqlite3

from core.memory.correction_routes import CorrectionStore


def test_explicit_lifecycle_backup_scope_and_revocation(tmp_path):
    query = dict(text='volumen saturado', context='servidor')
    with sqlite3.connect(tmp_path / 'source.db') as conn:
        conn.execute('CREATE TABLE largo_plazo(id INTEGER PRIMARY KEY AUTOINCREMENT, concepto UNIQUE, contenido, estado, creado_en DEFAULT 0, categoria DEFAULT 1)')
        conn.execute("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES ('disk','original','activo')")
        store = CorrectionStore(conn)
        assert store.suggest(scope='one', snapshot=None, query=query) == []
        store.install()
        store.install()
        event = dict(confirmation='event', scope='one', target='disk', failed='no cabía',
                     successful='volumen colmado', context='servidor')
        assert store.confirm(**event)
        assert not store.confirm(**event)
        conn.commit()
        before = store.snapshot(scope='one')
        assert store.suggest(scope='another', snapshot=before, query=query, enabled=True, authorize_node=lambda _: True) == []
        with sqlite3.connect(tmp_path / 'backup.db') as backup:
            conn.backup(backup)
        conn.execute("UPDATE largo_plazo SET estado='dormido' WHERE concepto='disk'")
        assert store.suggest(scope='one', snapshot=before, query=query, enabled=True, authorize_node=lambda _: True) == []
        conn.execute("DELETE FROM largo_plazo WHERE concepto='disk'")
        assert store.suggest(scope='one', snapshot=before, query=query, enabled=True, authorize_node=lambda _: True) == []
    with sqlite3.connect(tmp_path / 'backup.db') as conn:
        store = CorrectionStore(conn)
        snapshot = store.snapshot(scope='one')
        hit, = store.suggest(scope='one', snapshot=snapshot, query=query, enabled=True, authorize_node=lambda _: True)
        assert hit['content'] == 'original' and hit['evidence'][0]['confirmation'] == 'event'
        assert not store.revoke(confirmation='event', scope='another')
        assert store.revoke(confirmation='event', scope='one')
        assert not store.confirm(**event)
        assert store.suggest(scope='one', snapshot=snapshot, query=query, enabled=True, authorize_node=lambda _: True) == []
        conn.commit()
        assert store.suggest(scope='one', snapshot=store.snapshot(scope='one'), query=query, enabled=True, authorize_node=lambda _: True) == []


def test_shadow_replay_uses_engine_without_changing_public_page(tmp_path):
    from scripts.experimentos.medir_injerto_lexico import store
    from scripts.experimentos.reproducir_ciclo_rutas import replay, summarize

    source = tmp_path / 'source.db'
    with store(source) as memory:
        memory.percibir_corto_plazo('disk', 'archivo almacenamiento agotado')
        memory.consolidar_concepto('disk')
    before = source.read_bytes()
    bank = [dict(target='disk', split='taught', train=dict(text='no cabía', context='servidor'),
                 success='zedvol agotado', heldout=dict(text='zedvol saturado', context='servidor'),
                 negatives=[dict(text='zedvol recarga', context='batería')])]
    report = summarize(replay(source, bank, tmp_path))
    assert report['enabled_suggestions'] == report['outside_raw_pool'] == 1
    assert report['public_page_changes'] == report['negative_target_suggestions'] == 0
    assert report['revoked_target_suggestions'] == 0
    assert source.read_bytes() == before


def test_route_rejects_changed_or_recreated_original(tmp_path):
    with sqlite3.connect(tmp_path / 'identity.db') as conn:
        conn.execute('CREATE TABLE largo_plazo(id INTEGER PRIMARY KEY AUTOINCREMENT, concepto UNIQUE, contenido, estado, creado_en DEFAULT 0, categoria DEFAULT 1)')
        conn.execute("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES ('disk','original','activo')")
        store = CorrectionStore(conn)
        store.install()
        store.confirm(confirmation='c', scope='scope', target='disk', failed='lleno',
                      successful='volumen colmado', context='servidor')
        conn.commit()
        args = dict(scope='scope', snapshot=store.snapshot(scope='scope'), enabled=True, authorize_node=lambda _: True,
                    query=dict(text='volumen saturado', context='servidor'))
        assert store.suggest(**args)
        statements = []
        conn.set_trace_callback(statements.append)
        assert store.suggest(**dict(args, authorize_node=lambda _: False)) == []
        conn.set_trace_callback(None)
        assert not any('FROM largo_plazo' in sql for sql in statements)
        conn.execute("UPDATE largo_plazo SET contenido='revisado' WHERE concepto='disk'")
        assert store.suggest(**args) == []
        conn.execute("DELETE FROM largo_plazo WHERE concepto='disk'")
        conn.execute("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES ('disk','original','activo')")
        assert store.suggest(**args) == []


def test_contextual_gate_prefers_explicit_successor_and_reports_retrieval_gap():
    from core.contextual.ledger import Claim
    from core.contextual.selector import Query
    from core.memory.correction_routes import check_contextual_evidence

    class Ledger:
        def context(self, *args):
            return {k: Claim(k, node, 'income', 'formula', 'scope', value, 'source', at, None, True)
                    for k, node, value, at in [('old', 'n23', 'gross', 0.), ('new', 'n26', 'net', 1.)]}

        def edges(self, *args):
            return [('new', 'old', 'approved')]

    base = [('n23', 'old', 1., 'activo', .99, '')]
    q = Query('income', 'formula', 'scope', 2.)
    assert check_contextual_evidence(Ledger(), q, base, [])['status'] == 'retrieval_gap'
    result = check_contextual_evidence(Ledger(), q, base, [{'target': 'n26'}])
    assert result['status'] == 'resolved' and result['winner'] == 'n26'
    assert result['superseded'] == ('old',) and base[0][0] == 'n23'
