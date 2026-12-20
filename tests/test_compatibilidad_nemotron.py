import subprocess
import sys

import pytest

from scripts.experimentos import compatibilidad_nemotron as compat


@pytest.mark.parametrize('enabled', [True, False])
def test_disposable_home_preserves_only_enabled_python_user_site(tmp_path, monkeypatch, enabled):
    monkeypatch.setattr(compat.site, 'ENABLE_USER_SITE', enabled)
    user_base = tmp_path / 'python-packages'
    monkeypatch.setattr(compat.site, 'USER_BASE', str(user_base))
    monkeypatch.setenv('NVIDIA_API_KEY', 'synthetic-sentinel')
    monkeypatch.setenv('BIORAG_PATH', 'must-not-inherit')
    home = tmp_path / 'disposable'
    home.mkdir()
    env = compat._child_environment(str(home), home / 'control.db')
    assert env['HOME'] == str(home)
    assert env['BIORAG_PATH'] == str(home / 'control.db')
    assert 'NVIDIA_API_KEY' not in env
    if enabled:
        assert env['PYTHONUSERBASE'] == str(user_base)
        output = subprocess.check_output([sys.executable, '-c', 'import site; print(site.getuserbase())'], env=env, text=True)
        assert output.strip() == str(user_base)
    else:
        assert 'PYTHONUSERBASE' not in env
        assert env['PYTHONNOUSERSITE'] == '1'


def test_provider_error_only_returns_allowlisted_technical_hints():
    import io
    import json
    from urllib.error import HTTPError

    body = {'detail': [{'loc': ['body', 'tools', 0, 'function', 'parameters', '$ref'],
                        'msg': 'not supported; Bearer secret-sentinel and private-prompt',
                        'input': 'private-prompt'}]}
    error = HTTPError('https://example.invalid/', 400, 'bad request', {},
                      io.BytesIO(json.dumps(body).encode()))
    result = compat._safe_http_detail(error)
    assert result == {'provider_error_category': 'unsupported',
                      'provider_error_fields': ['tools', 'function', 'parameters', '$ref']}
    assert 'secret-sentinel' not in json.dumps(result)
    assert 'private-prompt' not in json.dumps(result)


@pytest.mark.parametrize('raw,category', [(b'private-prompt', 'unavailable_or_non_json'),
                                         (b'x' * 16385, 'oversized_body')])
def test_non_json_and_oversized_provider_errors_are_not_echoed(raw, category):
    import io
    from urllib.error import HTTPError

    error = HTTPError('https://example.invalid/', 400, 'bad request', {}, io.BytesIO(raw))
    assert compat._safe_http_detail(error) == {'provider_error_category': category, 'provider_error_fields': []}


def test_nim_projection_is_small_and_does_not_rewrite_mcp_descriptors():
    from copy import deepcopy

    upstream = [
        dict(name='recordar', description='original' * 2000, inputSchema={
            'type': 'object', 'properties': {'query': {}, 'sustantivos_clave': {}, 'dimensiones': {}},
        }),
        dict(name='confirmar_ruta', description='original', inputSchema={
            'type': 'object', 'properties': {'candidata_id': {}, 'veredicto': {}},
            'required': ['candidata_id', 'veredicto'],
        }),
    ]
    snapshot = deepcopy(upstream)
    projected = compat._nim_compatibility_inventory(upstream)
    assert upstream == snapshot
    assert [tool['name'] for tool in projected] == ['recordar', 'confirmar_ruta']
    assert all(len(tool['description']) < 100 for tool in projected)
    assert set(projected[0]['inputSchema']['properties']) == {'query', 'sustantivos_clave'}
    assert projected[1]['inputSchema']['properties']['veredicto']['enum'] == ['confirmar', 'descartar']
    assert all(tool['inputSchema']['additionalProperties'] is False for tool in projected)
    upstream[0]['inputSchema']['required'] = ['dimensiones']
    with pytest.raises(ValueError, match='arguments changed'):
        compat._nim_compatibility_inventory(upstream)


@pytest.mark.parametrize('message,visible', [
    ('Function name is not accepted.', True),
    ('Rejected: secret-sentinel', False),
    ('Prueba ficticia de transporte. Haz dos llamadas a recordar.', False),
    ('Error\nheaders: example', False),
])
def test_local_provider_message_is_opt_in_and_suppresses_echoes(monkeypatch, capsys, message, visible):
    import io
    import json
    from urllib.error import HTTPError

    monkeypatch.setattr(compat.sys.stderr, 'isatty', lambda: True)
    error = HTTPError('https://example.invalid/', 400, '', {},
                      io.BytesIO(json.dumps({'error': {'message': message}}).encode()))
    compat._safe_http_detail(error, local_hint=True, secrets=('secret-sentinel',))
    captured = capsys.readouterr()
    assert (message in captured.err) is visible
    assert captured.out == ''


@pytest.mark.parametrize('verdict', ['confirmar', 'descartar'])
def test_super_vl_with_simulated_provider_and_real_synthetic_mcp(monkeypatch, verdict):
    import io
    import json
    import os
    from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT

    if os.name != 'posix':
        pytest.skip('Dedicated runner requires POSIX')

    class FakeProvider:
        def open(self, request, timeout):
            body = json.loads(request.data)
            assert body['model'] == compat.SUPER_VL
            assert body['reasoning_effort'] == 'none'
            assert body['parallel_tool_calls'] is False
            assert 'chat_template_kwargs' not in body
            assert {tool['function']['name'] for tool in body['tools']} == {'recordar', 'confirmar_ruta'}
            assert not any('reasoning_content' in msg for msg in body['messages'])
            outputs = [msg for msg in body['messages'] if msg['role'] == 'tool']
            step = len(outputs)
            if step == 3:
                msg = {'content': 'Fin ficticio.'}
            else:
                if step < 2:
                    name, args = 'recordar', dict(query=(FIRST, SECOND)[step], sustantivos_clave=HINT)
                else:
                    text = json.loads(outputs[-1]['content'])['content'][0]['text']
                    candidate, = json.loads(text[text.index('{'):])['candidatas_ruta']
                    name, args = 'confirmar_ruta', candidate['argumentos'][verdict]
                msg = {'reasoning_content': 'not replayed', 'tool_calls': [dict(
                    id=str(step), type='function', function=dict(name=name, arguments=json.dumps(args)))]}
            return io.BytesIO(json.dumps({'choices': [{'message': msg}]}).encode())

    monkeypatch.setattr(compat, 'build_opener', lambda *_: FakeProvider())
    report = dict(api_requests=0, recordar_calls=0, verdict_calls=0, verdict_registered=False)
    compat.run('synthetic-not-a-key', report, model=compat.SUPER_VL, expected_verdict=verdict)
    assert report == dict(api_requests=4, recordar_calls=2, verdict_calls=1, verdict_registered=True,
                          operator_close_acknowledged=True, rejected_tool_calls=0, status='passed')
