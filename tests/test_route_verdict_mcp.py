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
    SQLiteMemoryBioRAG(str(path)).cerrar_sistema()
    with closing(sqlite3.connect(path)) as db:
        CorrectionStore(db).install()
        db.execute("INSERT INTO largo_plazo (concepto, contenido, categoria, estado) VALUES ('nodo', 'sintético', 1, 'activo')")
        db.commit()
        instance = EpisodeInstance()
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
