import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from scripts.experimentos import lanzar_aviso_a_super_vl as pilot
from scripts.experimentos.compatibilidad_nemotron import _child_environment
from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT
from scripts.experimentos import conductor_super_vl as driver
from scripts.experimentos.puente_rutas_exploratorio import _VARIANT_NOTICE
from core.mcp_server.route_emission import VERDICT_WARNING


def _prepare(tmp_path, first):
    args = SimpleNamespace(**{f: tmp_path / f for f in ('reference', 'schedule', 'seal', 'entries', 'package', 'log_dir')})
    other = next(arm for arm in pilot.ARMS if arm != first)
    cases = {f'{i:06x}': dict(pregunta_original=FIRST, reformulacion=SECOND, pistas=HINT) for i in range(6)}
    args.entries.write_text(json.dumps(cases))
    rows = []
    for i, code in enumerate(cases):
        for arm in (first, other) if i < 3 else (other, first):
            rows.append(dict(codigo=code, orden=len(rows)+1, brazo=arm, etiqueta=pilot.runner.LABELS[int(i < 3)]))
    args.schedule.write_text(json.dumps(dict(serie=pilot.SERIES, referencia_sha256=pilot._digest(args.reference.read_bytes()),
                                             entradas_sha256=pilot._digest(args.entries.read_bytes()), ensayos=rows)))
    args.seal.write_text(pilot._digest(args.schedule.read_bytes()) + '  ignored\n')
    assert pilot.build(args) == dict(status='verified', cases=6, control=6, variant=6)
    assert [r['brazo'] for r in json.loads(args.package.read_bytes())['trials']] == [r['brazo'] for r in rows]
    return args, rows


@pytest.mark.parametrize('first', pilot.ARMS)
def test_effective_launch_preserves_control_bytes_and_stops_real_mcp(tmp_path, monkeypatch, first):
    ref = tmp_path / 'reference'
    subprocess.run([sys.executable, str(driver.CONTROL), 'fixture', str(ref)], cwd=tmp_path,
                   env=_child_environment(str(tmp_path), ref), capture_output=True, check=True, timeout=40)
    args, _ = _prepare(tmp_path, first)
    seen = []
    bridge_type = driver.PilotBridge

    def observed(exchange, **kwargs):
        def capture(raw, response):
            reply = exchange(raw, response)
            if json.loads(raw).get('params', {}).get('name') == 'recordar':
                seen.append(reply)
            return reply
        instance = bridge_type(capture, **kwargs)
        original = instance.client_line

        def compare(raw):
            reply = original(raw)
            if json.loads(raw).get('params', {}).get('name') == 'recordar':
                if len(seen) == 2 and first == 'variant':
                    assert _VARIANT_NOTICE.encode() in reply
                    assert reply.replace(_VARIANT_NOTICE.encode(), VERDICT_WARNING.encode()) == seen[-1]
                else:
                    assert reply == seen[-1]
            return reply

        instance.client_line = compare
        return instance

    monkeypatch.setattr(driver, 'PilotBridge', observed)
    seen_arms = []
    real_preflight = pilot.preflight

    def preflight(reference, *, arms):
        assert not list(tmp_path.glob('*.started'))
        seen_arms.extend(arms)
        return real_preflight(reference, arms=arms)

    monkeypatch.setattr(pilot, 'preflight', preflight)

    def provider(**body):
        outputs = [message for message in body['messages'] if message['role'] == 'tool']
        step = len(outputs)
        assert step < 3
        if step < 2:
            name, args_ = 'recordar', dict(query=(FIRST, SECOND)[step], sustantivos_clave=HINT)
        else:
            text = json.loads(outputs[-1]['content'])['content'][0]['text']
            assert (_VARIANT_NOTICE if first == 'variant' else VERDICT_WARNING) in text
            candidate, = json.loads(text[text.index('{'):])['candidatas_ruta']
            name, args_ = 'confirmar_ruta', candidate['argumentos']['confirmar']
        return dict(tool_calls=[dict(id=str(step), type='function', function=dict(name=name, arguments=json.dumps(args_)))])

    report = pilot.launch(args, key='dummy', confirm=lambda: pilot.CONFIRMATION, make_provider=lambda _: provider)
    assert seen_arms == list(pilot.ARMS) and len(seen) == 2
    assert report['status'] == 'unjustified_confirmation'
    assert (report['started'], report['api_requests']) == (1, 3)
    assert report['by_arm'][first]['unjustified_confirmations'] == 1
    assert report['reviewers']['agreements'] == 6
    assert FIRST not in json.dumps(report)


def test_sealed_order_caps_preflight_failure_and_tampering(tmp_path, monkeypatch):
    (tmp_path / 'reference').write_bytes(b'disposable')
    args, rows = _prepare(tmp_path, 'control')
    seen = []
    calls = []

    def driver_double(code, arm, complete, **kwargs):
        seen.append((code, arm))
        for _ in range(5):
            complete()
        return {'status': 'ok'}

    def fail(*args, **kwargs):
        raise ValueError('Invalid MCP frame')

    monkeypatch.setattr(pilot, 'preflight', fail)
    monkeypatch.setattr(pilot, 'make_driver', lambda _: driver_double)
    make_provider = lambda _: lambda **kwargs: calls.append(1)
    launch = lambda: pilot.launch(args, key='dummy', confirm=lambda: pilot.CONFIRMATION, make_provider=make_provider)
    assert launch()['status'] == 'mcp_preflight_failed'
    assert not calls and not args.log_dir.exists() and not list(tmp_path.glob('.*.started'))
    entries = args.entries.read_bytes()
    args.entries.write_bytes(entries + b' ')
    assert launch()['status'] == 'stopped_review_local_log' and not calls
    args.entries.write_bytes(entries)
    monkeypatch.setattr(pilot, 'preflight', lambda *a, **k: None)
    monkeypatch.setattr(pilot.runner.sqlite3, 'connect', lambda *a, **k: FakeConnection())
    report = launch()
    assert report['status'] == 'completed' and report['api_requests'] == 60
    assert seen == [(r['codigo'], r['brazo']) for r in rows] and len(calls) == 60
    assert launch()['status'] == 'already_started_or_log_exists' and len(calls) == 60


class FakeConnection:
    def execute(self, _):
        return self

    def fetchall(self):
        return [('ok',)]

    def close(self):
        pass
