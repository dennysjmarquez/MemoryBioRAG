import ast
import json
from pathlib import Path

import pytest

from scripts.experimentos import pantalla_piloto_humano as ui
from scripts.experimentos.piloto_humano_rutas import synthetic_trial


def test_ui_has_no_client_or_native_action(tmp_path):
    source = Path(ui.__file__).read_text()
    tree = ast.parse(source)
    assert {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names} == {'os', 'json'}
    assert not any(isinstance(node, ast.ImportFrom) for node in ast.walk(tree))
    assert not {'confirmar_ruta', 'tools/call', 'rpc', 'exec', 'eval', '__import__'} & {
        n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else n.value
        for n in ast.walk(tree) if isinstance(n, (ast.Name, ast.Attribute)) or
        isinstance(n, ast.Constant) and isinstance(n.value, str)}
    path = tmp_path / 'log'
    shown = []
    answers = iter(('1', 's', '0', '1'))
    with ui.Journal(path) as journal:
        ui.show(journal, 'q', 'r', 'e', read=lambda _: next(answers), display=shown.append)
        assert journal.stopped
        with pytest.raises(ValueError):
            journal.record('would_use')
    assert ui.NOTICE in shown[0]
    assert [json.loads(line)['event'] for line in path.read_text().splitlines()] == ['decision', 'feedback', 'correction']
    assert path.stat().st_mode & 0o777 == 0o600


def test_no_default_decision(tmp_path):
    path = tmp_path / 'log'
    with ui.Journal(path) as journal, pytest.raises(ValueError):
        ui.show(journal, 'q', 'r', 'e', read=lambda _: '', display=lambda _: None)
    assert path.read_bytes() == b''


@pytest.mark.parametrize('choice', ('1', '2', '3'))
def test_real_mcp_read_only_human_pilot(choice):
    def probe(call):
        assert [tool['name'] for tool in call('tools/list', {})['tools']] == ['recordar']
        for name in ('confirmar_ruta', 'sueno', 'aprender'):
            with pytest.raises(PermissionError):
                call('tools/call', dict(name=name, arguments={}))

    answers = iter((choice, 's', '0', '2'))
    result = synthetic_trial(read=lambda _: next(answers), display=lambda _: None, probe=probe)
    assert result == dict(status='completed', candidates=1, human_records=1, corrections=0,
                          native_verdicts=0, promotions=0)


def test_rejected_calls_never_reach_upstream():
    from scripts.experimentos.piloto_humano_rutas import search_gateway

    calls = []
    gateway = search_gateway(lambda *args: calls.append(args))
    for name in ('confirmar_ruta', 'sueno', 'aprender'):
        with pytest.raises(PermissionError):
            gateway('tools/call', {'name': name, 'arguments': {}})
    assert calls == []
