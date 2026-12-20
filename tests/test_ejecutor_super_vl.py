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
