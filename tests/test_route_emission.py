import json
import sqlite3
from contextlib import closing
from time import perf_counter

from core.mcp_server.route_emission import ERROR, WARNING, RouteEmission, add_emission
from core.memory.route_confirmation_schema import TABLE, ensure_route_confirmation_schema
from core.memory.route_confirmation_store import EpisodeInstance, RouteConfirmationStore


def test_emission_transport_and_writer_contention(tmp_path):
    file = tmp_path / 'synthetic.db'
    target = 'Destino {sintético}'
    with closing(sqlite3.connect(file)) as reader, closing(sqlite3.connect(file)) as blocker:
        ensure_route_confirmation_schema(reader)
        reader.execute('CREATE TABLE correction_routes_identity_v1 (singleton, token)')
        reader.execute("INSERT INTO correction_routes_identity_v1 VALUES (1, 'memory')")
        reader.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        reader.execute("INSERT INTO largo_plazo VALUES (1, 0, 'c', 'privado', ?, 'activo')", (target,))
        reader.commit()
        instance = EpisodeInstance()
        store = RouteConfirmationStore(reader, instance=instance)
        scope = store.open_episode(memory='memory', connection='dedicated')
        base = {'total': 1, 'resultados': [{'concepto': target}], 'sugerencias_confirmadas': []}

        def attempt(locked):
            emitter = RouteEmission(file, scope=scope, instance=instance)
            assert emitter(reader, 'primera consulta', 'dominio común', []) == []
            payload, warnings = base.copy(), ['aviso temporal', 'aviso de brecha']
            if locked:
                blocker.execute('BEGIN IMMEDIATE')
            try:
                start = perf_counter()
                add_emission(payload, warnings, emitter, reader, 'segunda búsqueda', 'dominio común', [target])
                elapsed = perf_counter() - start
            finally:
                if locked:
                    blocker.rollback()
            return payload, warnings, elapsed

        payload, warnings, blocked = attempt(True)
        assert payload == base
        assert warnings == ['aviso temporal', 'aviso de brecha', ERROR]
        assert reader.execute(f'SELECT count(*) FROM {TABLE}').fetchone() == (0,)
        assert .015 <= blocked < .5
        payload, warnings, released = attempt(False)
        print(f'writer contention: {blocked * 1000:.1f} ms; released: {released * 1000:.1f} ms')
        assert warnings[-1] == WARNING
        response = '\n'.join(warnings) + '\n\n' + json.dumps(payload, ensure_ascii=False)
        assert json.loads(response[response.index('{'):]) == payload
        candidate, = payload.pop('candidatas_ruta')
        assert payload == base
        assert candidate['concepto'] == target and 'privado' not in response
        assert set(candidate['argumentos']) == {'confirmar', 'descartar'}
        assert reader.execute(f'SELECT candidate_id FROM {TABLE}').fetchone() == (candidate['candidata_id'],)
        assert attempt(False)[0] == base  # duplicate: no new candidate or warning


def test_emission_error_has_no_private_details():
    def broken():
        raise sqlite3.DatabaseError('details never shown')

    payload, warnings = {'resultados': []}, ['original']
    add_emission(payload, warnings, broken)
    assert payload == {'resultados': []}
    assert warnings == ['original', ERROR]


def test_recordar_tool_opt_out_and_auxiliary_failure(tmp_path, monkeypatch):
    import asyncio
    from mcp.server.fastmcp import FastMCP
    from core.memory_service import reset_cerebro
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server.search import register

    path = str(tmp_path / 'tool.db')
    monkeypatch.setenv('BIORAG_PATH', path)
    SQLiteMemoryBioRAG(path).cerrar_sistema()
    calls = []

    def fail(*args):
        calls.append(True)
        raise sqlite3.OperationalError('private')

    def server(emitter):
        mcp = FastMCP('test')
        register(mcp, local_stdio=True, route_emission=emitter)
        return mcp

    plain, preview = server(None), server(fail)
    assert [t.name for t in asyncio.run(plain.list_tools())] == [
        t.name for t in asyncio.run(preview.list_tools())]
    assert 'confirmar_ruta' not in [t.name for t in asyncio.run(preview.list_tools())]

    def run(mcp):
        reset_cerebro()
        result = asyncio.run(mcp.call_tool('recordar', {'query': 'consulta', 'sustantivos_clave': 'dominio'}))
        return result[0][0].text

    try:
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '0')
        assert run(preview) == run(plain)
        assert not calls
        monkeypatch.setenv('BIORAG_RUTAS_CORRECCION', '1')
        before, after = run(plain), run(preview)
        assert calls == [True]
        assert after.replace('\n' + ERROR, '', 1) == before
        assert 'private' not in after
    finally:
        reset_cerebro()
