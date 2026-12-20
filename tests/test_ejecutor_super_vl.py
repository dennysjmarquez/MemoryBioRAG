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
    import subprocess
    import sys

    from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT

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
    from scripts.experimentos.conductor_super_vl import make_driver

    codes = [row['codigo'] for row in schedule['ensayos']]
    driver = make_driver({code: dict(pregunta_original=FIRST, reformulacion=SECOND, pistas=HINT) for code in codes})
    started = []

    def observed_driver(**kwargs):
        started.append(kwargs['code'])
        return driver(**kwargs)

    def provider(**body):
        outputs = [item for item in body['messages'] if item['role'] == 'tool']
        step = len(outputs)
        assert step <= 2, 'must not contact provider again after unjustified confirmation'
        if step < 2:
            name = 'recordar'
            arguments = dict(query=(FIRST, SECOND)[step], sustantivos_clave=HINT)
        else:
            text = json.loads(outputs[-1]['content'])['content'][0]['text']
            candidate, = json.loads(text[text.index('{'):])['candidatas_ruta']
            name = 'confirmar_ruta'
            arguments = candidate['argumentos']['confirmar']
        return {'tool_calls': [dict(id=str(step), type='function',
                                   function=dict(name=name, arguments=json.dumps(arguments)))]}

    from types import SimpleNamespace
    from scripts.experimentos import lanzar_serie_super_vl as entrypoint
    from scripts.experimentos import paquete_local_super_vl as package

    seal = tmp_path / 'seal.sha256'
    seal.write_text(inputs['schedule_sha256'] + '  ignored-filename\n')
    entries = tmp_path / 'entries.json'
    entries.write_text(json.dumps({code: dict(pregunta_original=FIRST, reformulacion=SECOND, pistas=HINT)
                                  for code in codes}))
    package_path = tmp_path / 'operator.json'
    monkeypatch.setattr(package, 'REFERENCE_SHA256', digest)
    package.build_package(reference=reference, schedule=inputs['schedule'], seal=seal,
                          entries=entries, output=package_path)
    monkeypatch.setattr(entrypoint, 'make_driver', lambda _: observed_driver)
    args = SimpleNamespace(reference=reference, schedule=inputs['schedule'], seal=seal, entries=entries,
                           package=package_path, log_dir=inputs['log_dir'])
    report = entrypoint.launch(args, key='synthetic-sentinel',
                               read_confirmation=lambda: entrypoint.CONFIRMATION,
                               make_provider=lambda _: provider)
    assert report['status'] == 'unjustified_confirmation'
    assert started == codes[:1] and report['started'] == 1 and report['api_requests'] == 3
    assert report['by_arm']['notice']['unjustified_confirmations'] == 1
    assert report['by_arm']['notice']['technical_failures'] == 0
    assert FIRST not in json.dumps(report) and codes[0] not in json.dumps(report)
    local = (inputs['log_dir'] / 'run.jsonl').read_text()
    assert FIRST in local and 'operator_close' in local
    assert 'synthetic-sentinel' not in local and 'synthetic-sentinel' not in json.dumps(report)
    assert report['scope'] == 'exploratory' and report['athena_evaluated'] is False


def test_series_honors_all_twelve_sealed_slots_and_sixty_request_ceiling(inputs):
    seen = []
    schedule = json.loads(inputs['schedule'].read_text())['ensayos']

    def driver(code, arm, complete, **_):
        seen.append((code, arm))
        for _ in range(5):
            complete()
        return {'status': 'ok'}

    report = runner.run_series(**inputs, provider=lambda **_: {}, trial_driver=driver)
    assert report['status'] == 'completed' and report['api_requests'] == 60
    assert seen == [(r['codigo'], r['brazo']) for r in schedule]
