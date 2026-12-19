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


class PilotBridge:
    def __init__(self, exchange):
        self._exchange = exchange  # One private serialized stdio session.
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
            if method == 'tools/call' and isinstance(params.get('name'), str) and params['name'] in ALLOWED:
                return self._exchange(raw, True)  # Preserve every upstream byte.
            if method == 'tools/list' and not params:
                upstream = self._exchange(raw, True)
                reply = json.loads(upstream)
                if 'result' not in reply:
                    return upstream
                tools = [tool for tool in reply['result']['tools'] if tool['name'] in ALLOWED]
                if len(tools) != len(ALLOWED) or {tool['name'] for tool in tools} != ALLOWED:
                    raise RuntimeError('Dedicated tool inventory did not match the pilot')
                reply['result'] = {'tools': tools}
                return _line(reply)
            return reject()

    def close_episode(self):
        """Terminal, operator-only action. A failed acknowledgement is not retried."""
        with self._lock:
            if self._state != 'open':
                raise RuntimeError('No open pilot episode')
            self._state = 'closed'
            return self._exchange(_line({'jsonrpc': '2.0', 'id': uuid4().hex,
                                         'method': 'tools/call',
                                         'params': {'name': 'sueno', 'arguments': {}}}), True)
