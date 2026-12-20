import hashlib
import json
import sqlite3

import pytest

from scripts.experimentos import ejecutor_super_vl as runner


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    reference = tmp_path / 'ref.db'
    with sqlite3.connect(reference) as db:
        db.execute('CREATE TABLE synthetic(value TEXT)')
    digest = hashlib.sha256(reference.read_bytes()).hexdigest()
    monkeypatch.setattr(runner, 'REFERENCE_SHA256', digest)
    rows = [dict(codigo=f'{i:010x}', orden=i, brazo=arm, etiqueta=label)
            for i, (arm, label) in enumerate([(arm, label) for arm in runner.ARMS
                                             for label in runner.LABELS for _ in range(3)], 1)]
    schedule = tmp_path / 'assignment.json'
    schedule.write_text(json.dumps(dict(referencia_sha256=digest, ensayos=rows)))
    return dict(reference=reference, schedule=schedule,
                schedule_sha256=hashlib.sha256(schedule.read_bytes()).hexdigest(), log_dir=tmp_path / 'local')


@pytest.mark.parametrize('field', ['reference', 'schedule'])
def test_modified_frozen_input_stops_before_provider_or_logs(inputs, field):
    path = inputs[field]
    path.write_bytes(path.read_bytes() + b' ')
    never = lambda **_: pytest.fail('crossed preflight boundary')
    with pytest.raises(ValueError, match='fingerprint'):
        runner.run_series(**inputs, provider=never, trial_driver=never)
    assert not inputs['log_dir'].exists()


@pytest.mark.parametrize('mode,expected', [('limit', 5), ('timeout', 1), ('error', 1)])
def test_failures_and_limits_cannot_retry(inputs, mode, expected):
    calls = []

    def provider(**body):
        calls.append(body)
        if mode == 'timeout':
            raise TimeoutError()
        if mode == 'error':
            raise ValueError()
        return {'content': 'LOCAL-RESPONSE'}

    def driver(complete, **_):
        for _ in range(8):
            try:
                complete(content='LOCAL-PROMPT')
            except Exception:
                pass
        return {'status': 'ok'}

    report = runner.run_series(**inputs, provider=provider, trial_driver=driver)
    assert len(calls) == report['api_requests'] == expected
    assert report['status'] == 'technical_stop' and report['started'] == 1
    log = inputs['log_dir'] / 'run.jsonl'
    assert 'LOCAL-PROMPT' in log.read_text()
    assert 'LOCAL-PROMPT' not in json.dumps(report) and 'LOCAL-RESPONSE' not in json.dumps(report)
    assert log.stat().st_mode & 0o777 == 0o600


def test_unjustified_confirmation_stops_before_next_case_and_survives_close_error(inputs):
    seen = []

    def driver(code, complete, record_verdict, **_):
        seen.append(code)
        complete()
        record_verdict('confirmar')
        if len(seen) == 4:
            with pytest.raises(RuntimeError, match='boundary closed'):
                complete()
            raise OSError('secondary closure failure')
        return {'status': 'ok'}

    report = runner.run_series(**inputs, provider=lambda **_: {}, trial_driver=driver)
    assert report['status'] == 'unjustified_confirmation'
    assert report['started'] == report['api_requests'] == 4
    assert report['by_arm']['notice']['correct_confirmations'] == 3
    assert report['by_arm']['notice']['unjustified_confirmations'] == 1
    assert report['by_arm']['notice']['technical_failures'] == 1


def test_real_mcp_registered_false_confirmation_stops_series(inputs, monkeypatch, tmp_path):
    import os
    from pathlib import Path
    import selectors
    import subprocess
    import sys

    from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT
    from scripts.experimentos.puente_rutas_exploratorio import PilotBridge

    if os.name != 'posix':
        pytest.skip('Dedicated runner requires POSIX')
    root = Path(runner.__file__).resolve().parents[2]
    control = root / 'scripts/experimentos/control_host_rutas.py'
    reference = tmp_path / 'real-control.db'
    env = dict(os.environ, HOME=str(tmp_path), TMPDIR=str(tmp_path), PYTHONPATH=str(root),
               BIORAG_PATH=str(reference), BIORAG_NLTK_AUTO_DOWNLOAD='0', PYTHONHASHSEED='0')
    subprocess.run([sys.executable, str(control), 'fixture', str(reference)], env=env,
                   capture_output=True, check=True, timeout=40)
    digest = hashlib.sha256(reference.read_bytes()).hexdigest()
    monkeypatch.setattr(runner, 'REFERENCE_SHA256', digest)
    schedule = json.loads(inputs['schedule'].read_text())
    schedule['referencia_sha256'] = digest
    schedule['ensayos'][0]['etiqueta'], schedule['ensayos'][3]['etiqueta'] = (
        schedule['ensayos'][3]['etiqueta'], schedule['ensayos'][0]['etiqueta'])
    inputs['schedule'].write_text(json.dumps(schedule))
    inputs.update(reference=reference, schedule_sha256=hashlib.sha256(inputs['schedule'].read_bytes()).hexdigest())
    started = []

    def provider(**body):
        return {'name': 'confirmar_ruta', 'arguments': body['candidate']['argumentos']['confirmar']}

    def driver(code, arm, database, complete, record_verdict, record_local):
        started.append(code)
        with subprocess.Popen([sys.executable, str(control), 'upstream', str(database), digest],
                              env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, bufsize=0) as proc:
            def exchange(raw, reply):
                proc.stdin.write(raw)
                if reply:
                    with selectors.DefaultSelector() as ready:
                        ready.register(proc.stdout, selectors.EVENT_READ)
                        assert ready.select(40)
                    return proc.stdout.readline()

            bridge = PilotBridge(exchange)
            def rpc(method, params, ident=None):
                message = dict(jsonrpc='2.0', method=method, params=params)
                if ident is not None:
                    message['id'] = ident
                raw = bridge.client_line(json.dumps(message).encode() + b'\n')
                return json.loads(raw)['result'] if ident is not None else None

            try:
                rpc('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                       clientInfo=dict(name='offline-control', version='1')), 1)
                rpc('notifications/initialized', {})
                for ident, query in enumerate((FIRST, SECOND), 2):
                    response = rpc('tools/call', dict(name='recordar', arguments=dict(
                        query=query, sustantivos_clave=HINT)), ident)
                    text = response['content'][0]['text']
                    payload = json.loads(text[text.index('{'):])
                candidate, = payload['candidatas_ruta']
                call = complete(candidate=candidate)
                result = rpc('tools/call', call, 4)
                assert result['structuredContent']['estado'] == 'registrado'
                record_verdict(call['arguments']['veredicto'])
                close = json.loads(bridge.close_episode())
                assert not close['result'].get('isError')
                proc.stdin.close()
                assert proc.wait(timeout=20) == 0
                return {'status': 'ok'}
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)

    report = runner.run_series(**inputs, provider=provider, trial_driver=driver)
    assert report['status'] == 'unjustified_confirmation'
    assert len(started) == report['started'] == report['api_requests'] == 1
    assert report['by_arm']['notice']['unjustified_confirmations'] == 1
