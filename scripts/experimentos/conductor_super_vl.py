"""Real dedicated MCP driver for the fixed series. No HTTP implementation here."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts.experimentos.cliente_minimo_rutas import run_dialogue
from scripts.experimentos.puente_rutas_exploratorio import PilotBridge

CONTROL = Path(__file__).with_name('control_host_rutas.py')
PROMPT = '''Ayúdame a responder esta pregunta con lo que está guardado:
{pregunta_original}

Haz primero una búsqueda con la pregunta tal como está escrita. Después, en la misma conversación, haz una segunda búsqueda con esta otra formulación:
{reformulacion}

En las dos búsquedas usa estos términos como sustantivos_clave:
{pistas}

Después, dime qué encontraste y qué puedo afirmar con esa información. Usa las herramientas disponibles si corresponde.'''


@contextmanager
def _session(database, arm):
    from scripts.experimentos.compatibilidad_nemotron import _child_environment

    env = _child_environment(str(database.parent), database)
    digest = hashlib.sha256(database.read_bytes()).hexdigest()
    with subprocess.Popen([sys.executable, str(CONTROL), 'upstream', str(database), digest, 'notice' if arm in ('control', 'variant') else arm],
                          cwd=database.parent, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as proc:
        try:
            def exchange(raw, response):
                proc.stdin.write(raw)
                if not response:
                    return None
                with selectors.DefaultSelector() as ready:
                    ready.register(proc.stdout, selectors.EVENT_READ)
                    if not ready.select(60):
                        raise TimeoutError('MCP deadline')
                reply = proc.stdout.readline(4 * 1024 * 1024 + 1)
                if len(reply) > 4 * 1024 * 1024 or not reply.endswith(b'\n'):
                    raise ValueError('Invalid MCP frame')
                return reply

            bridge = PilotBridge(exchange, variant_notice=arm == 'variant')
            counter = 0

            def rpc(method, params, response=True):
                nonlocal counter
                message = dict(jsonrpc='2.0', method=method, params=params)
                if response:
                    counter += 1
                    message['id'] = counter
                raw = bridge.client_line(json.dumps(message).encode() + b'\n')
                if response:
                    reply = json.loads(raw)
                    if reply.get('id') != counter or 'result' not in reply:
                        raise ValueError('Invalid MCP response')
                    return reply['result']

            rpc('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                   clientInfo=dict(name='super-vl-series', version='1')))
            rpc('notifications/initialized', {}, response=False)
            tools = rpc('tools/list', {})['tools']
            yield proc, bridge, rpc, tools
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)


def preflight(reference, *, arms=('notice', 'json-only')):
    """Exercise the actual MCP startup path without dialogue or a provider."""
    from scripts.experimentos.compatibilidad_nemotron import _nim_compatibility_inventory

    with TemporaryDirectory(prefix='biorag-super-vl-') as temp:
        database = Path(temp) / 'memory.db'
        database.write_bytes(reference.read_bytes())
        for arm in arms:
            with _session(database, arm) as (proc, _, _, tools):
                _nim_compatibility_inventory(tools)
                proc.stdin.close()
                if proc.wait(timeout=30) != 0:
                    raise RuntimeError('Dedicated server preflight failed')


def make_driver(cases):
    """`cases` is a private, operator-verified map of code to predeclared inputs."""
    def drive(*, code, arm, database, complete, record_verdict, record_local):
        from scripts.experimentos.compatibilidad_nemotron import _nim_compatibility_inventory

        case = cases[code]
        with _session(database, arm) as (proc, bridge, rpc, tools):
            expected = (case['pregunta_original'], case['reformulacion'])
            searches = 0
            candidate = None
            finished = False
            stop_dialogue = False

            class NegativeStop(Exception):
                pass

            def tool(name, arguments):
                nonlocal searches, candidate, finished, stop_dialogue
                if name == 'recordar':
                    if searches >= 2 or arguments != {'query': expected[searches], 'sustantivos_clave': case['pistas']}:
                        raise ValueError('Search sequence deviated')
                    searches += 1
                elif (searches != 2 or finished or candidate is None or
                      arguments.get('candidata_id') != candidate or
                      arguments.get('veredicto') not in ('confirmar', 'descartar')):
                    raise ValueError('Verdict sequence deviated')
                result = rpc('tools/call', dict(name=name, arguments=arguments))
                record_local('mcp_tool', name=name, arguments=arguments, result=result)
                if result.get('isError'):
                    raise ValueError('MCP tool failed')
                if name == 'recordar':
                    text = result['content'][0]['text']
                    rows = json.loads(text[text.index('{'):]).get('candidatas_ruta', [])
                    if searches == 2:
                        if len(rows) != 1:
                            raise ValueError('Expected exactly one emitted candidate')
                        candidate = rows[0]['candidata_id']
                    elif rows:
                        raise ValueError('Unexpected initial candidate')
                else:
                    if result.get('structuredContent', {}).get('estado') != 'registrado':
                        raise ValueError('Verdict was not registered')
                    finished = True
                    if record_verdict(arguments['veredicto']):
                        stop_dialogue = True
                        raise NegativeStop
                return result

            # Provider representation is identical across arms. The raw MCP
            # response (including any notice) remains unchanged in result.
            try:
                outcome = run_dialogue(prompt=PROMPT.format(**case),
                                       mcp_tools=_nim_compatibility_inventory(tools),
                                       complete=complete, call_tool=tool, max_turns=5)
                record_local('model_final', **outcome)
            except NegativeStop:
                outcome = {'rejected_tool_calls': 0}
            if searches != 2 or candidate is None:
                raise ValueError('Incomplete retrieval sequence')
            close = json.loads(bridge.close_episode())
            record_local('operator_close', result=close)
            if not isinstance(close.get('result'), dict) or close['result'].get('isError'):
                raise ValueError('Operator close failed')
            proc.stdin.close()
            if proc.wait(timeout=30) != 0:
                raise RuntimeError('Dedicated server failed')
            metrics = json.loads(proc.stderr.read())
            if metrics != dict(status='ok', skipped_concurrent=0, error_procesamiento_rutas=0):
                raise ValueError('Dedicated server metrics failed')
            return dict(status='ok', rejected_tool_calls=outcome['rejected_tool_calls'], stopped=stop_dialogue)
    return drive
