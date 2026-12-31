"""Request/response bridge for a trusted operator owning one private stdio MCP.

Expose only client_line to the client transport. The operator retains the
instance, its upstream transport and close_episode; none are MCP capabilities.
"""
import json
from threading import Lock
from uuid import uuid4

ALLOWED = frozenset({'recordar', 'confirmar_ruta'})


def _line(message):
    return json.dumps(message, ensure_ascii=False, separators=(',', ':')).encode() + b'\n'


_VARIANT_NOTICE = (
    '🛤️ CANDIDATA DE RUTA — antes de responder, contrasta el recuerdo candidato con la pregunta original. '
    'Si el recuerdo establece la respuesta dentro del alcance pedido, llama una vez a confirmar_ruta '
    'con su candidata_id y el veredicto confirmar, aunque la respuesta a la pregunta sea «no». '
    'Si hay una discrepancia decisiva de alcance, llama una vez con el veredicto descartar. '
    'Descartar es una respuesta válida. Si no puedes determinar si el recuerdo encaja, no confirmes.'
)


def _variant_reply(raw):
    from core.mcp_server.route_emission import VERDICT_WARNING

    reply = json.loads(raw)
    result = reply.get('result', {})
    if result.get('isError'):
        return raw
    content = result.get('content', [])
    if not content or content[0].get('type') != 'text':
        raise ValueError('Unexpected pilot retrieval response')
    text = content[0]['text']
    boundary = text.find('{')
    if boundary < 0:
        raise ValueError('Missing pilot retrieval JSON')
    prefix, payload = text[:boundary], text[boundary:]
    lines = prefix.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line == VERDICT_WARNING + '\n']
    has_candidate = bool(json.loads(payload).get('candidatas_ruta'))
    if not has_candidate and not matches:
        return raw
    if len(matches) != 1 or not has_candidate:
        raise ValueError('Expected one current notice accompanying the candidate')
    lines[matches[0]] = _VARIANT_NOTICE + '\n'
    content[0]['text'] = ''.join(lines) + payload
    structured = result.get('structuredContent', {})
    occurrences = 1
    if structured.get('result') == text:
        structured['result'] = content[0]['text']
        occurrences += 1
    for ascii_only in (False, True):
        before = json.dumps(VERDICT_WARNING, ensure_ascii=ascii_only)[1:-1].encode()
        after = json.dumps(_VARIANT_NOTICE, ensure_ascii=ascii_only)[1:-1].encode()
        if raw.count(before) == occurrences:
            changed = raw.replace(before, after)
            if json.loads(changed) == reply:
                return changed
    raise ValueError('Cannot replace the pilot notice without altering the frame')


class PilotBridge:
    def __init__(self, exchange, *, variant_notice=False, retrieval_only=False):
        self._exchange = exchange  # One private serialized stdio session.
        self._tools = frozenset({'recordar'}) if retrieval_only else ALLOWED
        self._variant_notice = variant_notice
        self._lock = Lock()
        self._state = 'new'
        self.denied_calls = 0

    def client_line(self, raw):
        with self._lock:
            try:
                request = json.loads(raw)
            except (ValueError, UnicodeError):
                request = None
            if not isinstance(request, dict) or request.get('jsonrpc') != '2.0':
                return _line({'jsonrpc': '2.0', 'id': None,
                              'error': {'code': -32600, 'message': 'Invalid request'}})
            method = request.get('method')
            params = request.get('params', {})
            ident = request.get('id')

            def reject():
                if method == 'tools/call':
                    self.denied_calls += 1
                if 'id' not in request:
                    return None
                return _line({'jsonrpc': '2.0', 'id': ident,
                              'error': {'code': -32601, 'message': 'Unavailable in this session'}})

            if self._state == 'new' and method == 'initialize' and ident is not None:
                reply = self._exchange(raw, True)
                if 'result' in json.loads(reply):
                    self._state = 'initializing'
                return reply
            if (self._state == 'initializing' and method == 'notifications/initialized'
                    and 'id' not in request):
                self._exchange(raw, False)
                self._state = 'open'
                return None
            if self._state != 'open' or ident is None or not isinstance(params, dict):
                return reject()
            if method == 'tools/call' and isinstance(params.get('name'), str) and params['name'] in self._tools:
                reply = self._exchange(raw, True)
                if self._variant_notice and params['name'] == 'recordar':
                    return _variant_reply(reply)
                return reply  # Preserve every upstream byte.
            if method == 'tools/list' and not params:
                upstream = self._exchange(raw, True)
                reply = json.loads(upstream)
                if 'result' not in reply:
                    return upstream
                tools = [tool for tool in reply['result']['tools'] if tool['name'] in self._tools]
                if len(tools) != len(self._tools) or {tool['name'] for tool in tools} != self._tools:
                    raise RuntimeError('Dedicated tool inventory did not match the pilot')
                reply['result'] = {'tools': tools}
                return _line(reply)
            return reject()

    def close_episode(self):
        """Terminal, operator-only action. A failed acknowledgement is not retried."""
        with self._lock:
            if self._tools != ALLOWED or self._state != 'open':
                raise RuntimeError('No open pilot episode')
            self._state = 'closed'
            return self._exchange(_line({'jsonrpc': '2.0', 'id': uuid4().hex,
                                         'method': 'tools/call',
                                         'params': {'name': 'sueno', 'arguments': {}}}), True)
