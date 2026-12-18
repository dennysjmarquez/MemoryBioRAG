import sqlite3
from contextlib import closing

import pytest

from core.memory.correction_routes import CorrectionStore
from core.memory.route_confirmation_schema import OPEN_EPISODES, TABLE, ensure_route_confirmation_schema
from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore
from core.memory.route_signal_processing import RouteSignalProcessing
from core.memory.route_target_stamp import read_active_original


@pytest.fixture
def signals(tmp_path):
    file = tmp_path / 'signals.db'
    with closing(sqlite3.connect(file)) as db:
        ensure_route_confirmation_schema(db)
        routes = CorrectionStore(db)
        routes.install()
        db.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        db.execute("INSERT INTO largo_plazo VALUES (1, 0, 'category', 'texto', 'node', 'activo')")
        db.commit()
        instance, clock = EpisodeInstance(), [1000]
        store = RouteConfirmationStore(db, instance=instance, clock=lambda: clock[0])
        scope = store.open_episode(memory=routes._identity(), connection='connection')
        candidate = store.register_candidate(scope=scope, target='node', stamp=read_active_original(db, 'node')[1],
                            failed_query='servidor falla', reformulation='servidor lento', context='diagnóstico', enabled=True)
        assert store.record_verdict(scope=scope, candidate_id=candidate, verdict='confirmar', enabled=True) == 'registrar'
        processor = RouteSignalProcessing(scope=scope, instance=instance, route_scope='local-cli', clock=lambda: clock[0])
        yield file, db, instance, scope, clock, processor


def test_atomic_rollback_and_restart_after_commit(signals):
    file, db, _, scope, clock, processor = signals
    db.set_authorizer(lambda action, op, *_: sqlite3.SQLITE_DENY
                      if action == sqlite3.SQLITE_TRANSACTION and op == 'COMMIT' else sqlite3.SQLITE_OK)
    before = list(db.iterdump())
    with pytest.raises(sqlite3.DatabaseError):
        processor(db, enabled=True)
    assert list(db.iterdump()) == before
    assert not db.in_transaction
    db.set_authorizer(None)
    assert processor(db, enabled=True)['promoted'] == 1
    # Treat the successful return as lost; reconnect with a new process identity.
    with closing(sqlite3.connect(file)) as restarted:
        instance = EpisodeInstance()
        store = RouteConfirmationStore(restarted, instance=instance)
        new_scope = store.open_episode(memory=scope.memory, connection='new')
        retry = RouteSignalProcessing(scope=new_scope, instance=instance, route_scope='local-cli', clock=lambda: clock[0])
        assert retry(restarted, enabled=True) == dict(promoted=0, abstained=0, expired=0)
        assert restarted.execute('SELECT count(*) FROM correction_routes_v1').fetchone() == (1,)
        assert restarted.execute('SELECT generation FROM correction_routes_clock_v1').fetchone() == (1,)
        assert restarted.execute(f'SELECT outcome, failed_query, reformulation, context FROM {TABLE}').fetchone() == (
            'promoted', None, None, None)


@pytest.mark.parametrize('case', ['stamp', 'duplicate', 'expiry', 'off'])
def test_guards_and_expiry(signals, case):
    _, db, _, _, clock, processor = signals
    if case == 'stamp':
        db.execute("UPDATE largo_plazo SET contenido='distinto'")
    elif case == 'duplicate':
        db.execute("INSERT INTO largo_plazo VALUES (2, 1, 'category', 'texto', 'other', 'activo')")
    elif case in ('expiry', 'off'):
        clock[0] += 86400
    db.commit()
    expected = 'expired' if case in ('expiry', 'off') else 'abstained'
    assert processor(db, enabled=case != 'off')[expected] == 1
    assert db.execute(f'SELECT outcome, failed_query FROM {TABLE}').fetchone() == (expected, None)
    assert db.execute('SELECT count(*) FROM correction_routes_v1').fetchone() == (0,)


def test_restart_does_not_consume_live_episode_but_recovers_closed_signal(signals):
    file, db, instance, scope, clock, _ = signals
    with closing(sqlite3.connect(file)) as other:
        new_instance = EpisodeInstance()
        new_scope = RouteConfirmationStore(other, instance=new_instance).open_episode(memory=scope.memory, connection='other')
        process = RouteSignalProcessing(scope=new_scope, instance=new_instance, route_scope='local-cli', clock=lambda: clock[0])
        assert process(other, enabled=True)['promoted'] == 0
        assert db.execute(f'SELECT 1 FROM {OPEN_EPISODES} WHERE episode_id=?', (scope.episode,)).fetchone()
        assert RouteConfirmationStore(db, instance=instance).close_episode(scope=scope)
        assert process(other, enabled=True)['promoted'] == 1


def test_shared_sleep_callback_and_existing_short_cycle_guard(monkeypatch):
    import json
    from types import SimpleNamespace
    from mcp.server.fastmcp import FastMCP
    from core.mcp_server import consolidation, session

    events = []
    fake = SimpleNamespace(
        cursor=SimpleNamespace(execute=lambda *_: fake.cursor, fetchone=lambda: (0,)),
        conn=object(), ciclo_sueno_consolidacion=lambda: events.append('cycle'),
        cerrar_sistema=lambda: None,
    )
    monkeypatch.setattr(consolidation, '_get_cerebro', lambda: fake)
    monkeypatch.setattr(consolidation, '_interceptar', lambda *args: None)
    monkeypatch.setattr(consolidation, '_ULTIMO_SUENO_TS', 0)
    monkeypatch.setattr(consolidation.time, 'time', lambda: 1000)
    monkeypatch.setattr(session, '_get_cerebro', lambda: fake)
    monkeypatch.setattr(session, 'registrar_accion', lambda *args: None)
    monkeypatch.setattr(session, 'autoguardar_fin_sesion', lambda *args: None)
    server = FastMCP('sleep-test')

    def process(conn):
        assert conn is fake.conn
        events.append('signals')

    consolidation.register(server, route_sleep=process)
    session.register(server, route_sleep=process)
    tools = {tool.name: tool.fn for tool in server._tool_manager.list_tools()}
    tools['sueno']()
    assert events == ['cycle', 'signals']
    assert json.loads(tools['consolidar']())['guardrail_activo']
    assert events == ['cycle', 'signals', 'signals']
    tools['contexto_fin']('fixture')
    assert events == ['cycle', 'signals', 'signals', 'signals']


def test_enabled_sleep_scrubs_pending_and_respects_revoked_successful_form(signals):
    _, db, instance, scope, clock, process = signals
    db.execute("UPDATE largo_plazo SET contenido='otro' WHERE concepto='node'")
    db.commit()
    stamp = read_active_original(db, 'node')[1]
    db.execute(f"UPDATE {TABLE} SET stamp=?, failed_query='gamma delta', context='servidor'", (stamp,))
    routes = CorrectionStore(db)
    routes.confirm(confirmation='old', scope='local-cli', target='node', failed='alpha beta',
                   successful='gamma delta', context='otro contexto')
    assert routes.revoke(confirmation='old', scope='local-cli')
    db.commit()
    store = RouteConfirmationStore(db, instance=instance, clock=lambda: clock[0])
    pending = store.register_candidate(scope=scope, target='otro', stamp='stamp', failed_query='pendiente',
                                      reformulation='reformulación', context='contexto', enabled=True)
    clock[0] += 300
    assert process(db, enabled=True)['abstained'] == 1
    assert db.execute(f'SELECT outcome, failed_query, reformulation, context FROM {TABLE} WHERE candidate_id=?',
                      (pending,)).fetchone() == ('expired', None, None, None)
    assert db.execute('SELECT count(*) FROM correction_routes_v1').fetchone() == (1,)


def test_sigkill_recovers_dead_owner_without_touching_live_owner(tmp_path):
    import json
    import os
    import signal
    import subprocess
    import sys

    if os.name != 'posix':
        pytest.skip('SIGKILL and flock integration test')
    file = tmp_path / 'processes.db'
    with closing(sqlite3.connect(file)) as db:
        ensure_route_confirmation_schema(db)
        routes = CorrectionStore(db)
        routes.install()
        db.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        db.execute("INSERT INTO largo_plazo VALUES (1, 0, 'cat', 'texto muerto', 'dead', 'activo')")
        db.execute("INSERT INTO largo_plazo VALUES (2, 0, 'cat', 'texto vivo', 'live', 'activo')")
        db.commit()
        identity = routes._identity()
        child = r'''
import json, sqlite3, sys
from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore
from core.memory.route_target_stamp import read_active_original
path, target, memory = sys.argv[1:]
with EpisodeInstance(path) as instance, sqlite3.connect(path) as db:
    store = RouteConfirmationStore(db, instance=instance)
    scope = store.open_episode(memory=memory, connection=target)
    cid = store.register_candidate(scope=scope, target=target, stamp=read_active_original(db, target)[1],
        failed_query='primera ' + target, reformulation='segunda ' + target, context='contexto ' + target, enabled=True)
    assert store.record_verdict(scope=scope, candidate_id=cid, verdict='confirmar', enabled=True) == 'registrar'
    print(json.dumps([scope.episode, cid]), flush=True)
    sys.stdin.read(1)
'''
        children = []
        try:
            for name in ('dead', 'live'):
                proc = subprocess.Popen([sys.executable, '-c', child, str(file), name, identity],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
                children.append(proc)
            # Both publish a committed verdict before the first process is killed.
            import select
            assert all(select.select([process.stdout], [], [], 15)[0] for process in children)
            (dead_episode, dead_id), (live_episode, live_id) = [json.loads(p.stdout.readline()) for p in children]
            os.kill(children[0].pid, signal.SIGKILL)
            assert children[0].wait(timeout=10) == -signal.SIGKILL
            with EpisodeInstance(file) as recovery:
                scope = RouteConfirmationStore(db, instance=recovery).open_episode(memory=identity, connection='recovery')
                process = RouteSignalProcessing(scope=scope, instance=recovery, route_scope='local-cli')
                assert process(db, enabled=True)['promoted'] == 1
                assert process(db, enabled=True)['promoted'] == 0
                assert db.execute('SELECT target FROM correction_routes_v1').fetchall() == [('dead',)]
                assert db.execute(f'SELECT episode_id FROM {OPEN_EPISODES}').fetchall() == [(live_episode,)]
                assert db.execute(f'SELECT outcome, failed_query FROM {TABLE} WHERE candidate_id=?',
                                  (dead_id,)).fetchone() == ('promoted', None)
                assert db.execute(f'SELECT outcome, failed_query FROM {TABLE} WHERE candidate_id=?',
                                  (live_id,)).fetchone() == (None, 'primera live')
                assert children[1].poll() is None
                # A missing proof file must not be recreated or treated as a dead owner.
                incomplete = recovery.new_episode_id()
                prefix = incomplete.split(':')[1]  # valid ID with no lock file
                db.execute(f'''INSERT INTO {OPEN_EPISODES}
                    (episode_id, memory_identity, connection_id, lock_owner)
                    VALUES (?, ?, 'unknown', ?)''', (prefix + ':unknown', identity, prefix))
                db.commit()
                assert process(db, enabled=True)['promoted'] == 0
                assert db.execute(f'SELECT 1 FROM {OPEN_EPISODES} WHERE lock_owner=?', (prefix,)).fetchone()
                assert not (file.with_name(file.name + '.route-owners') / prefix).exists()
        finally:
            for proc in children:
                if proc.poll() is None:
                    proc.kill()
                proc.communicate(timeout=10)


def test_backup_restore_does_not_resurrect_permission_or_replay_processed_signal(signals, tmp_path):
    from core.database_backup import create_backup
    from core.memory.route_candidate_policy import CandidateScope

    file, db, _, scope, clock, processor = signals
    before = create_backup(file, purpose='recovery')
    assert processor(db, enabled=True)['promoted'] == 1
    after = create_backup(file, purpose='recovery')
    for name, backup, promoted in [('before', before, 0), ('after', after, 1)]:
        restored = tmp_path / (name + '.db')
        with closing(sqlite3.connect(backup)) as src, closing(sqlite3.connect(restored)) as dst:
            src.backup(dst)
        with EpisodeInstance(restored) as instance, closing(sqlite3.connect(restored)) as conn:
            store = RouteConfirmationStore(conn, instance=instance)
            new = store.open_episode(memory=scope.memory, connection='restored')
            candidate, = conn.execute(f'SELECT candidate_id FROM {TABLE}').fetchone()
            assert store.record_verdict(scope=CandidateScope(scope.memory, scope.connection, scope.episode),
                                        candidate_id=candidate, verdict='confirmar', enabled=True) == 'no_disponible'
            process = RouteSignalProcessing(scope=new, instance=instance, route_scope='local-cli', clock=lambda: clock[0])
            assert process(conn, enabled=True)['promoted'] == 0
            assert conn.execute('SELECT count(*) FROM correction_routes_v1').fetchone() == (promoted,)


def test_auxiliary_failure_preserves_sleep_and_existing_postprocessing(monkeypatch):
    import asyncio
    import json
    from types import SimpleNamespace
    from mcp.server.fastmcp import FastMCP
    from mcp.shared.memory import create_connected_server_and_client_session
    from core.mcp_server import consolidation, session

    events = []
    fake = SimpleNamespace(
        cursor=SimpleNamespace(execute=lambda *_: fake.cursor, fetchone=lambda: (0,)),
        conn=object(), ciclo_sueno_consolidacion=lambda: events.append('cycle'),
        cerrar_sistema=lambda: None,
    )
    monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
    monkeypatch.setattr(consolidation, '_get_cerebro', lambda: fake)
    monkeypatch.setattr(consolidation, '_interceptar', lambda *args: None)
    monkeypatch.setattr(consolidation, '_ULTIMO_SUENO_TS', 0)
    monkeypatch.setattr(session, '_get_cerebro', lambda: fake)
    monkeypatch.setattr(session, 'registrar_accion', lambda *args: None)
    monkeypatch.setattr(session, 'autoguardar_fin_sesion', lambda *args: None)

    def fail(conn):
        assert conn is fake.conn
        events.append('routes')
        raise sqlite3.OperationalError('private details')

    mcp = FastMCP('sleep-errors')
    consolidation.register(mcp, route_sleep=fail,
        cortical_cache=SimpleNamespace(refresh=lambda _: events.append('cortical')),
        latent_routes=SimpleNamespace(consolidate=lambda *_: events.append('latent')))
    session.register(mcp, route_sleep=fail)

    async def scenario():
        async with create_connected_server_and_client_session(mcp) as client:
            for name, params in [('consolidar', {}), ('sueno', {}), ('contexto_fin', {'agente': 'fixture'})]:
                result = await client.call_tool(name, params)
                assert not result.isError
                text = result.content[0].text
                payload = json.loads(text)
                assert payload['status'] == 'ok'
                assert payload['estado_rutas'] == 'error_procesamiento_rutas'
                assert 'private details' not in text
                if name == 'sueno':
                    assert payload['guardrail_activo']
                if name == 'contexto_fin':
                    assert payload['auto_guardado'] is None

    asyncio.run(scenario())
    assert events == ['cycle', 'routes', 'latent', 'cortical', 'routes', 'routes']
