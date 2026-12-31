import sqlite3
from types import SimpleNamespace

import pytest

from core.local_routes_cli import main
from core.memory.correction_routes import CorrectionStore, Routes, verify_route_schema


def test_cli_confirm_suggest_revoke(tmp_path, monkeypatch, capsys):
    from biorag import cmd_buscar

    path = tmp_path / 'memory.db'
    configured = tmp_path / 'configured.db'
    monkeypatch.setenv('BIORAG_PATH', str(configured))
    conn = sqlite3.connect(path)
    try:
        conn.execute('CREATE TABLE largo_plazo (id INTEGER, concepto, creado_en, categoria, contenido, estado)')
        conn.execute("INSERT INTO largo_plazo VALUES (1,'objetivo','now','ops','pasaje original','activo')")
        conn.execute('ALTER TABLE largo_plazo ADD COLUMN sustantivos_clave TEXT')
        CorrectionStore(conn).install()
        conn.commit()
        assert main(['confirmar', 'objetivo', '--fallo', 'alerta espacio', '--exito', 'volumen agotado', '--contexto', 'servidor', '--db', str(path)]) == 0
        key = capsys.readouterr().out.strip().split()[-1]
        assert not configured.exists()
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        assert main(['listar', '--db', str(path)]) == 0
        assert capsys.readouterr().out.strip().split('\t') == [key, 'objetivo', 'confirmada', 'local-cli']
        memory = SimpleNamespace(conn=conn, cursor=conn.cursor(), buscar_por_frase=lambda *a, **k: ([], 0))
        args = ['volumen nuevo', '--contexto-ruta', 'servidor']
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        statements = []
        conn.set_trace_callback(statements.append)
        assert cmd_buscar(memory, args) == 1
        conn.set_trace_callback(None)
        assert not any('correction_routes' in sql.lower() for sql in statements)
        assert 'objetivo' not in capsys.readouterr().out
        monkeypatch.delenv('BIORAG_RUTAS_CORRECCION')
        assert cmd_buscar(memory, [*args, '--sin-rutas']) == 1
        assert 'objetivo' not in capsys.readouterr().out
        assert cmd_buscar(memory, args) == 0
        assert 'objetivo' in capsys.readouterr().out
        base = [(f'base-{i}', f'preview-{i}', 1.0, 'activo', 1.0, []) for i in range(5)]
        memory.buscar_por_frase = lambda *a, **k: (base, 5)
        # Exercise the actual formatter with the public engine tuple shape.
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        assert cmd_buscar(memory, args) == 0
        before = capsys.readouterr().out
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
        assert cmd_buscar(memory, args) == 0
        after = capsys.readouterr().out
        assert after.startswith(before)
        assert 'objetivo' in after[len(before):]
        memory.buscar_por_frase = lambda *a, **k: ([], 0)
        with conn:
            conn.execute("UPDATE largo_plazo SET estado='dormido'")
        assert cmd_buscar(memory, args) == 1
        with conn:
            conn.execute("UPDATE largo_plazo SET estado='activo'")
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        capsys.readouterr()
        assert main(['revocar', key, '--db', str(path)]) == 0
        assert capsys.readouterr().out.strip() == f'Revocada: {key} (scope: local-cli)'
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
        assert cmd_buscar(memory, args) == 1
        assert 'objetivo' not in capsys.readouterr().out
    finally:
        conn.close()


def test_saturated_posting_abstains_instead_of_picking_first_id():
    bank = [dict(target=str(i), success='volumen lleno', train=dict(text='alerta', context='servidor'))
            for i in range(9)]
    index = Routes(bank, True, fail_closed=True)
    assert index.search(dict(text='volumen nuevo', context='servidor'), guard=True)[0] == []


def test_additive_preparation_rolls_back_after_partial_failure(tmp_path, monkeypatch):
    from core.migrate import migrate

    path = tmp_path / 'migrate.db'
    migrate(path)
    with sqlite3.connect(path) as conn:
        verify_route_schema(conn)
        conn.execute("INSERT INTO correction_routes_v1 VALUES ('old','s','target','fail','success','context',0,'stamp')")
    install = CorrectionStore.install

    def fault(self):
        install(self)
        self.conn.execute('DELETE FROM correction_routes_v1')
        self.conn.execute('CREATE TABLE partial_route_upgrade (id)')
        raise RuntimeError('injected failure')

    monkeypatch.setattr(CorrectionStore, 'install', fault)
    with pytest.raises(RuntimeError, match='injected failure'):
        migrate(path)
    monkeypatch.setattr(CorrectionStore, 'install', install)
    migrate(path)
    with sqlite3.connect(path) as conn:
        verify_route_schema(conn)
        assert conn.execute('SELECT confirmation FROM correction_routes_v1').fetchall() == [('old',)]
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='partial_route_upgrade'").fetchone()


def test_route_reader_observes_only_committed_lifecycle(tmp_path):
    from contextlib import closing
    from core.local_routes_cli import SCOPE, local_suggestions

    with closing(sqlite3.connect(tmp_path / 'routes.db')) as conn:
        conn.execute('CREATE TABLE largo_plazo (id, concepto, creado_en, categoria, contenido, estado)')
        conn.execute("INSERT INTO largo_plazo VALUES (1,'objetivo',1,1,'original','activo')")
        store = CorrectionStore(conn)
        store.install()
        conn.commit()
        memory = SimpleNamespace(conn=conn)

        def visible():
            return [r['target'] for r in local_suggestions(memory, 'volumen nuevo', 'servidor', [])]

        store.confirm(confirmation='route', scope=SCOPE, target='objetivo',
                      failed='alerta espacio', successful='volumen agotado', context='servidor')
        assert visible() == [] and conn.in_transaction
        conn.commit()
        assert visible() == ['objetivo']
        assert store.revoke(confirmation='route', scope=SCOPE)
        assert visible() == ['objetivo'] and conn.in_transaction
        conn.commit()
        conn.execute('BEGIN')
        assert visible() == [] and conn.in_transaction


def test_wal_route_reader_with_independent_writer(tmp_path):
    from contextlib import closing
    from core.local_routes_cli import SCOPE, local_suggestions

    path = tmp_path / 'wal.db'
    with closing(sqlite3.connect(path)) as caller, closing(sqlite3.connect(path)) as writer:
        assert caller.execute('PRAGMA journal_mode=WAL').fetchone() == ('wal',)
        writer.execute('CREATE TABLE largo_plazo (id, concepto, creado_en, categoria, contenido, estado)')
        writer.execute("INSERT INTO largo_plazo VALUES (1,'objetivo',1,1,'original','activo')")
        store = CorrectionStore(writer)
        store.install()
        store.confirm(confirmation='route', scope=SCOPE, target='objetivo',
                      failed='alerta espacio', successful='volumen agotado', context='servidor')
        writer.commit()
        caller.execute('BEGIN')
        caller.execute('SELECT * FROM correction_routes_v1').fetchall()  # Pin the old WAL snapshot.
        memory = SimpleNamespace(conn=caller)

        def visible():
            return [r['target'] for r in local_suggestions(memory, 'volumen nuevo', 'servidor', [])]

        assert store.revoke(confirmation='route', scope=SCOPE)
        assert visible() == ['objetivo'] and writer.in_transaction and caller.in_transaction
        writer.commit()
        assert visible() == [] and caller.in_transaction
        assert caller.execute('SELECT revoked FROM correction_routes_v1').fetchone() == (0,)
