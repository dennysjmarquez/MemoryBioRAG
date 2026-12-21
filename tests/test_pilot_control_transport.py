import json
import os
from pathlib import Path
import selectors
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.name != 'posix', reason='Unix socket control transport')
@pytest.mark.parametrize('retrieval_only', [False, True])
def test_operator_stdin_is_not_the_client_socket(tmp_path, retrieval_only):
    script = Path(__file__).resolve().parents[1] / 'scripts/experimentos/transporte_control_rutas.py'
    private = tmp_path / 'private'
    private.mkdir(mode=0o700)
    socket = private / 'control.sock'
    upstream = """
import json, sys
for line in sys.stdin:
    message = json.loads(line)
    if 'id' not in message:
        continue
    result = {'tools': [{'name': x} for x in ('recordar', 'confirmar_ruta', 'sueno')]}
    if message['method'] == 'tools/call':
        result = {'name': message['params']['name']}
    print(json.dumps(dict(jsonrpc='2.0', id=message['id'], result=result)), flush=True)
"""
    args = [sys.executable, str(script)]
    controller = subprocess.Popen([*args, 'operator', *(['--retrieval-only'] if retrieval_only else []), str(socket), sys.executable, '-c', upstream],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with selectors.DefaultSelector() as ready:
            ready.register(controller.stdout, selectors.EVENT_READ)
            assert ready.select(10)
        assert controller.stdout.readline() == b'control_socket_ready\n'
        frames = [dict(id=1, method='initialize'), dict(method='notifications/initialized'),
                  dict(id=2, method='tools/list'),
                  dict(id=3, method='tools/call', params={'name': 'sueno'}),
                  dict(id=4, method='tools/call', params={'name': 'recordar'}),
                  dict(id=5, method='tools/call', params={'name': 'confirmar_ruta'})]
        wire = b''.join(json.dumps(dict(jsonrpc='2.0', **frame)).encode() + b'\n' for frame in frames)
        client = subprocess.run([*args, 'client', str(socket)], input=wire, capture_output=True,
                                check=True, timeout=15)
        replies = [json.loads(line) for line in client.stdout.splitlines()]
        assert [reply['id'] for reply in replies] == [1, 2, 3, 4, 5]
        assert replies[1]['result']['tools'] == [{'name': 'recordar'}] + ([] if retrieval_only else [{'name': 'confirmar_ruta'}])
        assert replies[2]['error']['code'] == -32601
        assert replies[3]['result'] == {'name': 'recordar'}
        if retrieval_only:
            assert replies[4]['error']['code'] == -32601
        else:
            assert replies[4]['result'] == {'name': 'confirmar_ruta'}
        report, errors = controller.communicate(None if retrieval_only else b'close\n', timeout=15)
        assert controller.returncode == 0, errors
        expected = [{'client_finished': True, 'denied_tool_calls': 2 if retrieval_only else 1}]
        if not retrieval_only:
            expected.append({'operator_close_acknowledged': True})
        assert [json.loads(line) for line in report.splitlines()] == expected
        assert not socket.exists()
    finally:
        if controller.poll() is None:
            controller.kill()
            controller.communicate(timeout=10)
