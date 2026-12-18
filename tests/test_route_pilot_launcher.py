import json
import os
from pathlib import Path
import selectors
import subprocess
import sys

import pytest

from scripts.experimentos import piloto_rutas_stdio as launcher


@pytest.mark.parametrize('arm', ['notice', 'json-only'])
@pytest.mark.skipif(os.name != 'posix', reason='Pilot launcher requires POSIX')
def test_launcher_real_stdio_one_episode(tmp_path, arm):
    sentinel = tmp_path / 'do-not-open.db'
    sentinel.write_bytes(b'not a database')
    child_env = dict(os.environ, BIORAG_PATH=str(sentinel), BIORAG_RUTAS_CORRECCION='0',
                     BIORAG_DMN_ESTADO_PATH=str(tmp_path / 'do-not-create.json'), TMPDIR=str(tmp_path))
    proc = subprocess.Popen([sys.executable, str(Path(launcher.__file__).resolve()), '--arm', arm],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=child_env, cwd=tmp_path, bufsize=0)
    with selectors.DefaultSelector() as selector:
        selector.register(proc.stdout, selectors.EVENT_READ)

        def send(method, params, request_id=None):
            message = dict(jsonrpc='2.0', method=method, params=params)
            if request_id is not None:
                message['id'] = request_id
            proc.stdin.write(json.dumps(message).encode() + b'\n')
            if request_id is None:
                return None
            assert selector.select(timeout=60), 'MCP response timed out'
            response = json.loads(proc.stdout.readline())
            assert response['jsonrpc'] == '2.0' and response['id'] == request_id
            return response['result']

        try:
            send('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                    clientInfo=dict(name='fixture', version='1')), 1)
            send('notifications/initialized', {})
            tools = send('tools/list', {}, 2)['tools']
            assert 'confirmar_ruta' in {tool['name'] for tool in tools}
            for i, query in enumerate(('quasarzz', 'dimensiones'), 3):
                result = send('tools/call', dict(name='recordar', arguments=dict(
                    query=query, sustantivos_clave='dimensiones,servidor')), i)
                assert not result.get('isError')
                text = result['content'][0]['text']
                start = text.index('{')
                payload = json.loads(text[start:])
                if i == 3:
                    assert 'candidatas_ruta' not in payload
                else:
                    candidate, = payload['candidatas_ruta']
                    assert candidate['instruccion'] == 'Si no puedes comprobarlo, no confirmes.'
                    assert ('CANDIDATA DE RUTA' in text[:start]) == (arm == 'notice')
            proc.stdin.close()
            assert proc.wait(timeout=30) == 0
            assert proc.stdout.read() == b''
            assert json.loads(proc.stderr.read()) == {
                'status': 'ok', 'skipped_concurrent': 0, 'error_procesamiento_rutas': 0}
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                stream.close()
    assert sentinel.read_bytes() == b'not a database'
    assert not (tmp_path / 'do-not-create.json').exists()
    assert not list(tmp_path.glob('biorag-route-trial-*'))


def test_launcher_rejects_unverified_snapshot_before_opening_sqlite(tmp_path, monkeypatch):
    invalid = tmp_path / 'fake.db'
    invalid.write_bytes(b'wrong')
    monkeypatch.setattr(launcher, 'SNAPSHOT', invalid)
    with pytest.raises(ValueError, match='fingerprint mismatch'):
        launcher.verified_copy(tmp_path / 'destination.db')
