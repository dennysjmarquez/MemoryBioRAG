import asyncio
import sqlite3
from contextlib import closing

from mcp.shared.memory import create_connected_server_and_client_session

from core.memory.correction_routes import CorrectionStore
from core.memory.route_confirmation_schema import TABLE
from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore
from core.memory.route_target_stamp import read_active_original
from core.mcp_server.route_verdict import DedicatedRouteSession, build_dedicated_route_server


def test_verdict_catalog_validation_and_session_isolation(tmp_path, monkeypatch):
    from core.memory_store import SQLiteMemoryBioRAG
    from core.memory_service import reset_cerebro

    path = tmp_path / 'dedicated.db'
    monkeypatch.setenv('BIORAG_PATH', str(path))
    monkeypatch.setenv('BIORAG_NO_LOG', '1')
    SQLiteMemoryBioRAG(str(path)).cerrar_sistema()
    with EpisodeInstance(path) as instance, closing(sqlite3.connect(path)) as db:
        CorrectionStore(db).install()
        db.execute("INSERT INTO largo_plazo (concepto, contenido, categoria, estado) VALUES ('nodo', 'sintético', 1, 'activo')")
        db.commit()
        store = RouteConfirmationStore(db, instance=instance)
        scope = store.open_episode(memory=CorrectionStore(db)._identity(), connection='dedicated')
        candidate = store.register_candidate(scope=scope, target='nodo',
            stamp=read_active_original(db, 'nodo')[1], failed_query='q', reformulation='r', context='c', enabled=True)
        params = {'candidata_id': candidate, 'veredicto': 'confirmar'}
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        off = build_dedicated_route_server(path, scope=scope, instance=instance)
        assert 'confirmar_ruta' not in {t.name for t in asyncio.run(off.list_tools())}
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
        server = build_dedicated_route_server(path, scope=scope, instance=instance)
        calls = []
        original = DedicatedRouteSession.verdict

        def counted(self, *args):
            calls.append(True)
            return original(self, *args)

        monkeypatch.setattr(DedicatedRouteSession, 'verdict', counted)

        async def status(client, arguments):
            result = await client.call_tool('confirmar_ruta', arguments)
            assert not result.isError
            return result.structuredContent['estado']

        async def scenario():
            async with create_connected_server_and_client_session(server) as owner:
                schema = next(t.inputSchema for t in (await owner.list_tools()).tools if t.name == 'confirmar_ruta')
                assert schema['additionalProperties'] is False
                assert set(schema['required']) == set(schema['properties']) == set(params)
                # Extra with otherwise valid fields must fail before the handler.
                assert (await owner.call_tool('confirmar_ruta', params | {'extra': 1})).isError
                assert calls == []
                for invalid in ({}, params | {'veredicto': 'sí'},
                                params | {'candidata_id': 4}, params | {'candidata_id': 'mal'}):
                    assert (await owner.call_tool('confirmar_ruta', invalid)).isError
                assert calls == []
                assert await status(owner, params) == 'no_disponible'  # verdict cannot claim session
                remembered = await owner.call_tool('recordar', {'query': 'nodo', 'sustantivos_clave': 'nodo'})
                assert not remembered.isError
                async with create_connected_server_and_client_session(server) as foreign:
                    await foreign.call_tool('recordar', {'query': 'nodo', 'sustantivos_clave': 'nodo'})
                    assert await status(foreign, params) == 'no_disponible'
                assert db.execute(f'SELECT verdict FROM {TABLE}').fetchone() == (None,)
                assert await status(owner, params) == 'registrado'
                assert await status(owner, params) == 'ya_registrado'
                assert await status(owner, params | {'veredicto': 'descartar'}) == 'conflicto'
                monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
                assert await status(owner, params) == 'no_disponible'

        try:
            asyncio.run(scenario())
        finally:
            reset_cerebro()
        assert db.execute(f'SELECT verdict, outcome FROM {TABLE}').fetchone() == ('confirmar', None)


def test_first_sleep_binds_even_with_flag_disabled(tmp_path, monkeypatch):
    from core.memory_store import SQLiteMemoryBioRAG
    from core.memory_service import reset_cerebro

    path = tmp_path / 'expiry.db'
    monkeypatch.setenv('BIORAG_PATH', str(path))
    monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
    SQLiteMemoryBioRAG(str(path)).cerrar_sistema()
    with EpisodeInstance(path) as instance, closing(sqlite3.connect(path)) as db:
        routes = CorrectionStore(db)
        routes.install()
        db.execute("INSERT INTO largo_plazo (concepto, contenido, categoria, estado) VALUES ('nodo', 'sintético', 1, 'activo')")
        db.commit()
        store = RouteConfirmationStore(db, instance=instance, clock=lambda: 1)
        scope = store.open_episode(memory=routes._identity(), connection='dedicated')
        cid = store.register_candidate(scope=scope, target='nodo', stamp=read_active_original(db, 'nodo')[1],
                                      failed_query='q', reformulation='r', context='c', enabled=True)
        assert store.record_verdict(scope=scope, candidate_id=cid, verdict='confirmar', enabled=True) == 'registrar'
        server = build_dedicated_route_server(path, scope=scope, instance=instance)

        async def scenario():
            import json
            from core.mcp_server import consolidation
            monkeypatch.setattr(consolidation, '_ULTIMO_SUENO_TS', consolidation.time.time())
            async with create_connected_server_and_client_session(server) as owner:
                result = await owner.call_tool('consolidar', {})
                assert not result.isError
                payload = json.loads(result.content[0].text)
                assert payload['guardrail_activo']
                assert payload['estado_rutas']['expired'] == 1
                async with create_connected_server_and_client_session(server) as other:
                    result = await other.call_tool('consolidar', {})
                    assert 'estado_rutas' not in json.loads(result.content[0].text)

        try:
            asyncio.run(scenario())
        finally:
            reset_cerebro()
        assert db.execute(f'SELECT outcome, failed_query FROM {TABLE}').fetchone() == ('expired', None)
        assert not store._is_open(db, scope)


def test_contexto_fin_with_neuron_disabled_closes_and_promotes(tmp_path, monkeypatch):
    import json
    from core.memory_store import SQLiteMemoryBioRAG
    from core.memory_service import reset_cerebro

    path = tmp_path / 'closing.db'
    monkeypatch.setenv('BIORAG_PATH', str(path))
    monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
    monkeypatch.setenv('BIORAG_NEURONA', '0')
    SQLiteMemoryBioRAG(str(path)).cerrar_sistema()
    with EpisodeInstance(path) as instance, closing(sqlite3.connect(path)) as db:
        routes = CorrectionStore(db)
        routes.install()
        db.execute("INSERT INTO largo_plazo (concepto, contenido, categoria, estado) VALUES ('nodo', 'sintético', 1, 'activo')")
        db.commit()
        store = RouteConfirmationStore(db, instance=instance)
        scope = store.open_episode(memory=routes._identity(), connection='dedicated')
        cid = store.register_candidate(scope=scope, target='nodo', stamp=read_active_original(db, 'nodo')[1],
                                      failed_query='pregunta original', reformulation='otra formulación',
                                      context='dominio', enabled=True)
        assert store.record_verdict(scope=scope, candidate_id=cid, verdict='confirmar', enabled=True) == 'registrar'
        server = build_dedicated_route_server(path, scope=scope, instance=instance)

        async def scenario():
            async with create_connected_server_and_client_session(server) as owner:
                result = await owner.call_tool('contexto_fin', {'agente': 'a', 'resumen': 'cierre de sesión real'})
                assert not result.isError
                payload = json.loads(result.content[0].text)
                assert payload['estado_rutas']['promoted'] == 1

        try:
            asyncio.run(scenario())
        finally:
            reset_cerebro()
        assert not store._is_open(db, scope)
        assert db.execute(f'SELECT outcome, failed_query FROM {TABLE}').fetchone() == ('promoted', None)
        assert db.execute('SELECT target FROM correction_routes_v1').fetchall() == [('nodo',)]


def test_empty_quarantine_purge_releases_only_its_own_transaction(tmp_path):
    from types import SimpleNamespace
    from core.memory.quarantine import purgar_cuarentena_vencida

    path = tmp_path / 'quarantine.db'
    with closing(sqlite3.connect(path)) as db, closing(sqlite3.connect(path, timeout=0)) as writer:
        db.execute('CREATE TABLE largo_plazo (estado, fecha_expiracion)')
        memory = SimpleNamespace(conn=db, cursor=db.cursor())
        assert purgar_cuarentena_vencida(memory) == 0
        assert not db.in_transaction
        writer.execute('BEGIN IMMEDIATE')
        writer.rollback()
        db.execute("INSERT INTO largo_plazo VALUES ('activo', NULL)")
        assert purgar_cuarentena_vencida(memory) == 0
        assert db.in_transaction
        assert writer.execute('SELECT count(*) FROM largo_plazo').fetchone() == (0,)
        assert db.execute('SELECT count(*) FROM largo_plazo').fetchone() == (1,)
        db.rollback()


def test_dedicated_sleep_failure_counts_only_aggregate(tmp_path, monkeypatch):
    import json
    from core.memory_store import SQLiteMemoryBioRAG
    from core.memory_service import reset_cerebro
    from core.mcp_server import consolidation
    from core.mcp_server.route_verdict import RouteSignalProcessing

    path = tmp_path / 'sleep-metrics.db'
    monkeypatch.setenv('BIORAG_PATH', str(path))
    monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
    SQLiteMemoryBioRAG(str(path)).cerrar_sistema()
    monkeypatch.setattr(consolidation, '_ULTIMO_SUENO_TS', consolidation.time.time())

    def fail(*args, **kwargs):
        raise sqlite3.OperationalError('private')

    monkeypatch.setattr(RouteSignalProcessing, '__call__', fail)
    with EpisodeInstance(path) as instance, closing(sqlite3.connect(path)) as db:
        routes = CorrectionStore(db)
        routes.install()
        db.commit()
        scope = RouteConfirmationStore(db, instance=instance).open_episode(
            memory=routes._identity(), connection='dedicated')
        metrics = {}
        server = build_dedicated_route_server(path, scope=scope, instance=instance, metrics=metrics)

        async def scenario():
            async with create_connected_server_and_client_session(server) as owner:
                for count in (1, 2):
                    result = await owner.call_tool('consolidar', {})
                    assert not result.isError
                    text = result.content[0].text
                    assert json.loads(text)['estado_rutas'] == 'error_procesamiento_rutas'
                    assert 'private' not in text
                    assert metrics == {'skipped_concurrent': 0, 'error_procesamiento_rutas': count}

        try:
            asyncio.run(scenario())
        finally:
            reset_cerebro()
