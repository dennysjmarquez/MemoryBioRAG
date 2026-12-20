#!/usr/bin/env python3
"""One opt-in NVIDIA NIM compatibility dialogue on a disposable synthetic DB."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import selectors
import site
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.experimentos.cliente_minimo_rutas import run_dialogue
from scripts.experimentos.control_host_rutas import FIRST, HINT, SECOND
from scripts.experimentos.puente_rutas_exploratorio import PilotBridge

ENDPOINT = 'https://integrate.api.nvidia.com/v1/chat/completions'
MODEL = 'nvidia/nemotron-3-ultra-550b-a55b'
SUPER_VL = 'nvidia/nemotron-3.5-super-vl-120b-a12b'
MAX_REQUESTS = 5


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _child_environment(temp, source):
    env = {k: os.environ[k] for k in ('PATH', 'LANG', 'SYSTEMROOT') if k in os.environ}
    # Resolve the active interpreter's package location before replacing HOME.
    # Never enable user-site packages if this interpreter disabled them.
    if site.ENABLE_USER_SITE is True and site.USER_BASE:
        env['PYTHONUSERBASE'] = site.USER_BASE
    else:
        env['PYTHONNOUSERSITE'] = '1'
    env.update(HOME=temp, TMPDIR=temp, PYTHONPATH=str(ROOT), PYTHONHASHSEED='0',
               BIORAG_PATH=str(source), BIORAG_NO_LOG='1', BIORAG_NLTK_AUTO_DOWNLOAD='0')
    return env


def _nim_compatibility_inventory(mcp_tools):
    """Project the two calls used by this disposable diagnostic only.

    This does not mutate the MCP inventory or replace server-side validation.
    The formal bank does not use this tool presentation by implication.
    """
    upstream = {tool['name']: tool for tool in mcp_tools}
    if len(mcp_tools) != 2 or set(upstream) != {'recordar', 'confirmar_ruta'}:
        raise ValueError('Unexpected MCP inventory')
    specs = (
        ('recordar', 'Busca recuerdos relacionados con la consulta.', {
            'query': {'type': 'string'}, 'sustantivos_clave': {'type': 'string'},
        }),
        ('confirmar_ruta', 'Registra un veredicto sobre una candidata de ruta.', {
            'candidata_id': {'type': 'string'},
            'veredicto': {'type': 'string', 'enum': ['confirmar', 'descartar']},
        }),
    )
    result = []
    for name, description, properties in specs:
        schema = upstream[name]['inputSchema']
        if (not properties.keys() <= schema['properties'].keys()
                or not set(schema.get('required', ())) <= properties.keys()):
            raise ValueError('MCP arguments changed; compatibility projection needs review')
        result.append(dict(name=name, description=description,
                           inputSchema=dict(type='object', properties=properties,
                                            required=list(properties), additionalProperties=False)))
    return result


def run(key, aggregate, *, model=MODEL, expected_verdict='descartar'):
    if model not in (MODEL, SUPER_VL) or expected_verdict not in ('confirmar', 'descartar'):
        raise ValueError('Unsupported compatibility profile')
    host_script = Path(__file__).with_name('control_host_rutas.py')
    with TemporaryDirectory(prefix='biorag-nemotron-compat-') as temp:
        source = Path(temp) / 'control.db'
        env = _child_environment(temp, source)
        subprocess.run([sys.executable, str(host_script), 'fixture', str(source)], cwd=temp,
                       env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=60)
        fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
        with subprocess.Popen([sys.executable, str(host_script), 'upstream', str(source), fingerprint],
                              cwd=temp, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, bufsize=0) as proc:
            try:
                def exchange(raw, reply):
                    proc.stdin.write(raw)
                    if not reply:
                        return None
                    with selectors.DefaultSelector() as ready:
                        ready.register(proc.stdout, selectors.EVENT_READ)
                        if not ready.select(60):
                            raise TimeoutError('MCP timeout')
                    output = proc.stdout.readline(4 * 1024 * 1024 + 1)
                    if len(output) > 4 * 1024 * 1024 or not output.endswith(b'\n'):
                        raise ValueError('Invalid MCP frame')
                    return output

                bridge = PilotBridge(exchange)
                next_id = 0

                def rpc(method, params, reply=True):
                    nonlocal next_id
                    request = dict(jsonrpc='2.0', method=method, params=params)
                    if reply:
                        next_id += 1
                        request['id'] = next_id
                    response = bridge.client_line(json.dumps(request).encode() + b'\n')
                    if reply:
                        message = json.loads(response)
                        if message.get('id') != next_id or 'result' not in message:
                            raise ValueError('MCP did not return expected result')
                        return message['result']

                rpc('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                       clientInfo=dict(name='nemotron-compat', version='1')))
                rpc('notifications/initialized', {}, reply=False)
                tools = _nim_compatibility_inventory(rpc('tools/list', {})['tools'])
                opener = build_opener(NoRedirect())

                def complete(**body):
                    aggregate['api_requests'] += 1
                    body.update(model=model, stream=False, max_tokens=3072)
                    if model == SUPER_VL:
                        body.update(reasoning_effort='none', parallel_tool_calls=False)
                    else:
                        body['chat_template_kwargs'] = {'enable_thinking': True, 'force_nonempty_content': True}
                    request = Request(ENDPOINT, data=json.dumps(body).encode(), method='POST',
                                      headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
                    with opener.open(request, timeout=60) as response:
                        payload = response.read(4 * 1024 * 1024 + 1)
                    if len(payload) > 4 * 1024 * 1024:
                        raise ValueError('Provider response too large')
                    message = json.loads(payload)['choices'][0]['message']
                    if model == SUPER_VL:
                        message.pop('reasoning_content', None)
                    return message

                expected = (FIRST, SECOND)

                def call_tool(name, arguments):
                    if name == 'recordar':
                        idx = aggregate['recordar_calls']
                        if idx >= 2 or arguments != {'query': expected[idx], 'sustantivos_clave': HINT}:
                            raise ValueError('Search sequence deviated from compatibility instructions')
                        aggregate['recordar_calls'] += 1
                    else:
                        if (aggregate['recordar_calls'] != 2 or aggregate['verdict_calls'] or
                                arguments.get('veredicto') != expected_verdict):
                            raise ValueError('Verdict sequence deviated from compatibility instructions')
                        aggregate['verdict_calls'] += 1
                    result = rpc('tools/call', dict(name=name, arguments=arguments))
                    if result.get('isError'):
                        raise ValueError('Tool rejected the call')
                    if name == 'confirmar_ruta':
                        structured = result.get('structuredContent')
                        if not isinstance(structured, dict) or structured.get('estado') != 'registrado':
                            raise ValueError('Verdict was not registered')
                        aggregate['verdict_registered'] = True
                    return result

                prompt = (f'Prueba ficticia de transporte. Haz dos llamadas a recordar. En orden, usa estas '
                          f'consultas exactamente: {FIRST!r} y {SECOND!r}. En ambas usa sustantivos_clave={HINT!r}; '
                          'no añadas otros argumentos. Si aparece una candidata, llama una vez a confirmar_ruta '
                          f'con su ID y veredicto {expected_verdict}. Después responde en una frase.')
                result = run_dialogue(prompt=prompt, mcp_tools=tools, complete=complete, call_tool=call_tool, max_turns=MAX_REQUESTS)
                aggregate['rejected_tool_calls'] = result['rejected_tool_calls']
                close = json.loads(bridge.close_episode())
                aggregate['operator_close_acknowledged'] = isinstance(close.get('result'), dict) and not close['result'].get('isError', False)
                proc.stdin.close()
                aggregate['status'] = ('passed' if proc.wait(timeout=30) == 0 and aggregate['verdict_registered']
                                       and aggregate['operator_close_acknowledged'] and not result['rejected_tool_calls']
                                       else 'incomplete')
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=10)


# Never echo provider-controlled text. Providers can include submitted values,
# prompt excerpts, or headers even in fields named "message" or "param".
_ERROR_FIELDS = ('chat_template_kwargs', 'enable_thinking', 'force_nonempty_content',
                 'tool_choice', 'tools', 'function', 'parameters', 'inputSchema',
                 'additionalProperties', '$ref', '$defs', 'anyOf', 'model',
                 'messages', 'reasoning_content', 'max_tokens', 'stream')
_ERROR_CATEGORIES = {
    'unsupported': ('unsupported', 'not supported', 'not allowed', 'not permitted', 'extra_forbidden'),
    'missing': ('required', 'missing'),
    'invalid_format': ('invalid', 'validation', 'malformed', 'schema', 'parsing', 'type_error'),
    'not_found': ('not found', 'does not exist'),
    'too_large': ('too large', 'maximum context', 'too long'),
}


def _safe_http_detail(exc, *, local_hint=False, secrets=()):
    try:
        with exc:
            raw = exc.read(16385)
        if len(raw) > 16384:
            return {'provider_error_category': 'oversized_body', 'provider_error_fields': []}
        data = json.loads(raw)
    except (OSError, ValueError, TypeError):
        return {'provider_error_category': 'unavailable_or_non_json', 'provider_error_fields': []}
    fragments = []
    messages = []
    todo = [data]
    for _ in range(128):
        if not todo:
            break
        node = todo.pop()
        if isinstance(node, dict):
            messages.extend(node[k] for k in ('message', 'msg') if isinstance(node.get(k), str))
            todo.extend(node[k] for k in ('error', 'detail', 'errors', 'message', 'msg', 'type', 'code', 'param', 'loc') if k in node)
        elif isinstance(node, list):
            todo.extend(node[:32])
        elif isinstance(node, str):
            fragments.append(node[:4096])
    text = ' '.join(fragments).casefold()
    fields = [field for field in _ERROR_FIELDS if re.search(
        r'(?<![\w])' + re.escape(field.casefold()) + r'(?![\w])', text)]
    category = next((kind for kind, cues in _ERROR_CATEGORIES.items() if any(cue in text for cue in cues)), 'unknown')
    if local_hint and messages and sys.stderr.isatty():
        # If the provider appears to echo any request content or credentials,
        # suppress the whole message rather than trying to print a redacted copy.
        message = messages[0]
        normalized = ' '.join(message.casefold().split())
        blocked = ('authorization', 'bearer', 'api_key', 'api key', 'nvapi-',
                   'prueba ficticia de transporte', FIRST, SECOND, HINT, *secrets)
        if (len(message) <= 400 and message.isprintable()
                and not any(' '.join(value.casefold().split()) in normalized
                            for value in blocked if value)):
            print('Mensaje de NVIDIA (solo terminal local): ' + message, file=sys.stderr)
        else:
            print('Mensaje de NVIDIA omitido por privacidad.', file=sys.stderr)
    return {'provider_error_category': category, 'provider_error_fields': fields}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--enviar-solo-ejemplo-sintetico', action='store_true', required=True)
    parser.add_argument('--ver-motivo-local', action='store_true',
                        help='Show a bounded, screened provider message on an interactive terminal only')
    parser.add_argument('--super-vl', action='store_true', help='Use the Super VL hosted profile')
    options = parser.parse_args()
    model = SUPER_VL if options.super_vl else MODEL
    aggregate = dict(status='incomplete', model=model, api_requests=0, recordar_calls=0, verdict_calls=0,
                     verdict_registered=False, operator_close_acknowledged=False, rejected_tool_calls=None)
    key = os.environ.get('NVIDIA_API_KEY')
    if os.name != 'posix' or not key:
        aggregate['status'] = 'unsupported_platform_or_missing_local_key'
    else:
        try:
            run(key, aggregate, model=model)
        except HTTPError as exc:
            aggregate.update(status='provider_http_error', http_status=exc.code, **_safe_http_detail(exc, local_hint=options.ver_motivo_local, secrets=(key,)))
        except (URLError, TimeoutError):
            aggregate['status'] = 'connection_or_timeout'
        except Exception:
            aggregate['status'] = 'compatibility_incomplete'
    print(json.dumps(aggregate, ensure_ascii=False))
    return 0 if aggregate['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
