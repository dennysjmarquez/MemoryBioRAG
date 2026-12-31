"""The normal catalog over real stdio, without daemon, update checks or a model."""
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing

import pytest

from core.memory.correction_routes import CorrectionStore
from core.memory.route_confirmation_schema import TABLE
from scripts.experimentos.compatibilidad_nemotron import _child_environment
from scripts.experimentos.conductor_super_vl import CONTROL
from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT

CHILD = '''
import anyio
from mcp.server.stdio import stdio_server
from core.mcp_server.server import _build_server
from scripts.experimentos.piloto_rutas_stdio import private_transport
with private_transport() as (protocol, report):
    async def serve():
        mcp = _build_server(corrections_stdio=True)._mcp_server
        async with stdio_server(stdout=anyio.wrap_file(protocol)) as (reader, writer):
            await mcp.run(reader, writer, mcp.create_initialization_options())
    anyio.run(serve)
'''


def _request(method, params, ident=None):
    row = dict(jsonrpc='2.0', method=method, params=params)
    if ident is not None:
        row['id'] = ident
    return json.dumps(row).encode() + b'\n'


def _run(database, mode=None, flag='1', feedback=False):
    env = _child_environment(str(database.parent), database)
    env['BIORAG_RUTAS_CORRECCION'] = flag
    if mode is not None:
        env['BIORAG_RUTAS_MODO'] = mode
    with subprocess.Popen([sys.executable, '-c', CHILD], cwd=database.parent, env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0) as proc:
        from selectors import DefaultSelector, EVENT_READ

        def call(method, params, ident=None):
            proc.stdin.write(_request(method, params, ident))
            proc.stdin.flush()
            if ident is None:
                return None
            for _ in range(20):
                with DefaultSelector() as selector:
                    selector.register(proc.stdout, EVENT_READ)
                    assert selector.select(40), 'MCP did not respond'
                raw = proc.stdout.readline()
                message = json.loads(raw)
                if 'id' in message:
                    assert message['id'] == ident
                    return raw
            raise AssertionError('Unexpected MCP notifications')

        try:
            initialize = call('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                                 clientInfo=dict(name='test', version='1')), 1)
            call('notifications/initialized', {})
            inventory = call('tools/list', {}, 2)
            retrievals = [call('tools/call', dict(name='recordar', arguments=dict(query=q, sustantivos_clave=HINT)), i)
                          for i, q in enumerate((FIRST, SECOND), 3)]
            blocked = call('tools/call', dict(name='confirmar_ruta', arguments={}), 5)
            if feedback:
                target = _payload(retrievals[-1])['resultados'][0]['concepto']
                ordinary = call('tools/call', dict(name='feedback', arguments=dict(concepto=target, util=True)), 6)
                requested = call('tools/call', dict(name='feedback', arguments=dict(
                    concepto=target, util=True, confirmar_ruta=True)), 7)
                blocked = ordinary, requested
            proc.stdin.close()
            assert proc.wait(timeout=30) == 0
            return initialize, inventory, *retrievals, blocked
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)


def _payload(reply):
    text = json.loads(reply)['result']['content'][0]['text']
    return json.loads(text[text.index('{'):])


@pytest.mark.skipif(os.name != 'posix', reason='POSIX stdio fixture')
def test_observation_only_and_default_wire_invariance(tmp_path, monkeypatch):
    # Isolate the legacy detector from the independent default provisional reader.
    original_environment = _child_environment
    def detector_environment(home, database):
        env = original_environment(home, database)
        env['BIORAG_RUTA_PROVISIONAL'] = '0'
        return env
    monkeypatch.setitem(globals(), '_child_environment', detector_environment)
    source = tmp_path / 'reference.db'
    subprocess.run([sys.executable, str(CONTROL), 'fixture', str(source)], cwd=tmp_path,
                   env=_child_environment(str(tmp_path), source), capture_output=True, check=True, timeout=40)
    with closing(sqlite3.connect(source)) as conn, conn:
        CorrectionStore(conn).install()
    owners = []
    results = []
    for label, mode, flag in [('implicit', None, '1'), ('off', 'off', '1'), ('on', 'deteccion', '1'),
                              ('kill', 'deteccion', '0')]:
        workspace = tmp_path / label
        workspace.mkdir()
        database = workspace / 'memory.db'
        database.write_bytes(source.read_bytes())
        results.append(_run(database, mode, flag))
        with closing(sqlite3.connect(database)) as db:
            table = db.execute('SELECT 1 FROM sqlite_master WHERE name=?', (TABLE,)).fetchone()
            if table:
                assert db.execute(f'SELECT count(*) FROM {TABLE}').fetchone() == (0,)
        owners.extend(workspace.glob('*.route-owners'))
    implicit, off, on, kill = results
    assert not owners
    assert implicit == off
    assert on[:2] == off[:2]
    assert 'confirmar_ruta' not in {tool['name'] for tool in json.loads(on[1])['result']['tools']}
    assert json.loads(on[-1]).get('error') or json.loads(on[-1])['result']['isError']
    assert 'candidatas_ruta' not in _payload(on[2])
    actual = _payload(on[3])
    routes = actual.pop('candidatas_ruta')
    assert len(routes) == 1 and routes[0]['concepto'] == SECOND and routes[0]['modo'] == 'deteccion'
    assert 'argumentos' not in routes[0]
    assert actual == _payload(off[3])
    assert 'candidatas_ruta' not in _payload(kill[3])


@pytest.mark.parametrize('mode', ['sombra', 'promocion', 'typo'])
def test_unimplemented_modes_fail_closed(mode, monkeypatch):
    from core.mcp_server.server import _build_server

    monkeypatch.setenv('BIORAG_RUTAS_MODO', mode)
    monkeypatch.delenv('BIORAG_PATH', raising=False)
    with pytest.raises(ValueError, match='no disponible|requiere BIORAG_PATH'):
        _build_server(corrections_stdio=True)
