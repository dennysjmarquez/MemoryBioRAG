from copy import deepcopy

import pytest

from scripts.experimentos.cliente_minimo_rutas import run_dialogue

TOOLS = [{'name': name, 'description': f'Tool {name}', 'inputSchema': {'type': 'object'}}
         for name in ('recordar', 'confirmar_ruta')]


def request(ident, name, args='{}'):
    return {'id': ident, 'type': 'function', 'function': {'name': name, 'arguments': args}}


def test_only_allowed_calls_cross_boundary_and_history_is_ephemeral():
    submitted, forwarded = [], []
    replies = iter([
        {'tool_calls': [request(str(i), name) for i, name in enumerate(
            ('sueno', 'consolidar', 'contexto_fin', 'feedback', 'vincular', 'operator/close'))]},
        {'tool_calls': [request('r', 'recordar', '{"query":"ficticio"}')]},
        {'tool_calls': [request('v', 'confirmar_ruta', '{"veredicto":"descartar"}')]},
        {'content': 'Respuesta de prueba.'},
        {'content': 'Otro ensayo.'},
    ])

    def complete(**kwargs):
        submitted.append(deepcopy(kwargs))
        return next(replies)

    def call_tool(name, arguments):
        forwarded.append((name, arguments))
        return {'ok': True}

    def run(prompt):
        return run_dialogue(prompt=prompt, mcp_tools=TOOLS, complete=complete, call_tool=call_tool)

    assert run('Primero') == {'text': 'Respuesta de prueba.', 'rejected_tool_calls': 6}
    assert run('Segundo') == {'text': 'Otro ensayo.', 'rejected_tool_calls': 0}
    assert forwarded == [('recordar', {'query': 'ficticio'}), ('confirmar_ruta', {'veredicto': 'descartar'})]
    assert submitted[-1]['messages'] == [{'role': 'user', 'content': 'Segundo'}]
    assert all({t['function']['name'] for t in call['tools']} == {'recordar', 'confirmar_ruta'}
               for call in submitted)


def test_inventory_with_operator_control_fails_before_completion():
    def never(*args, **kwargs):
        pytest.fail('Invalid inventory must not invoke anything')

    with pytest.raises(ValueError, match='inventory'):
        run_dialogue(prompt='Ficticio', mcp_tools=[*TOOLS, {'name': 'sueno'}], complete=never, call_tool=never)


def test_malformed_allowed_arguments_are_rejected_locally():
    replies = iter([{'tool_calls': [request('x', 'recordar', 'null')]}, {'content': 'Fin'}])

    def never(*args, **kwargs):
        pytest.fail('Malformed arguments reached MCP')

    result = run_dialogue(prompt='Ficticio', mcp_tools=TOOLS, complete=lambda **kw: next(replies), call_tool=never)
    assert result['rejected_tool_calls'] == 1
