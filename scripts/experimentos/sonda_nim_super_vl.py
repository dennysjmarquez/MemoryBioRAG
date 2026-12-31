#!/usr/bin/env python3
"""One opt-in hosted API request; no MCP, database, or tool execution."""
import argparse
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINT = 'https://integrate.api.nvidia.com/v1/chat/completions'
MODEL = 'nvidia/nemotron-3.5-super-vl-120b-a12b'
NAME = 'consultar_color'
LIMIT = 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def probe(key, opener):
    body = dict(model=MODEL, stream=False, max_tokens=256, reasoning_effort='none',
                messages=[{'role': 'user', 'content': 'Usa consultar_color con la figura ficticia luma.'}],
                tools=[{'type': 'function', 'function': {
                    'name': NAME, 'description': 'Consulta el color de una figura ficticia.',
                    'parameters': {'type': 'object', 'properties': {'figura': {'type': 'string'}},
                                   'required': ['figura']},
                }}], tool_choice='required')
    request = Request(ENDPOINT, data=json.dumps(body).encode(), method='POST',
                      headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json',
                               'Accept': 'application/json'})
    report = {'model': MODEL, 'api_requests': 1, 'tool_executed': False}
    try:
        with opener.open(request, timeout=40) as response:
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError('Response too large')
        message = json.loads(raw)['choices'][0]['message']
        calls = message.get('tool_calls') or []
        if not calls:
            return {**report, 'status': 'no_structured_tool_call'}
        function = calls[0]['function']
        valid = (len(calls) == 1 and calls[0].get('type') == 'function' and bool(calls[0].get('id'))
                 and function['name'] == NAME and json.loads(function['arguments']) == {'figura': 'luma'})
        return {**report, 'status': 'passed' if valid else 'unexpected_structured_tool_call'}
    except HTTPError as exc:
        exc.close()
        return {**report, 'status': 'provider_http_error', 'http_status': exc.code}
    except (URLError, TimeoutError):
        return {**report, 'status': 'connection_or_timeout'}
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return {**report, 'status': 'unexpected_response'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--enviar-una-peticion-ficticia', action='store_true', required=True)
    parser.parse_args()
    key = os.environ.get('NVIDIA_API_KEY')
    report = (probe(key, build_opener(NoRedirect())) if key else
              {'status': 'missing_local_key', 'api_requests': 0, 'tool_executed': False})
    print(json.dumps(report))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
