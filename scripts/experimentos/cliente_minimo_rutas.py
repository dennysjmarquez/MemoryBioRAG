"""One ephemeral tool dialogue; no provider, credentials, or persistence here.

The operator injects a completion callable and a *filtered* MCP client. Its
operator-only closure is intentionally not part of this interface.
"""
import json

from scripts.experimentos.puente_rutas_exploratorio import ALLOWED


def _function_tools(mcp_tools):
    tools = list(mcp_tools)
    if len(tools) != len(ALLOWED) or {tool['name'] for tool in tools} != ALLOWED:
        raise ValueError('Unexpected MCP inventory')
    return [{'type': 'function', 'function': {
        'name': tool['name'], 'description': tool.get('description') or '',
        'parameters': tool['inputSchema'],
    }} for tool in tools]


def run_dialogue(*, prompt, mcp_tools, complete, call_tool, max_turns=8):
    """Return the final text and a count of rejected tool calls, never a transcript.

    ``complete`` takes OpenAI-style keyword arguments and returns one assistant
    message as a dict. It is the only provider-facing boundary. ``call_tool``
    must already be bound to the restricted client transport for this trial.
    """
    if type(max_turns) is not int or not 1 <= max_turns <= 16:
        raise ValueError('Invalid dialogue limit')
    tools = _function_tools(mcp_tools)
    messages = [{'role': 'user', 'content': prompt}]
    rejected = 0
    seen_ids = set()
    for _ in range(max_turns):
        response = complete(messages=messages, tools=tools, tool_choice='auto')
        if not isinstance(response, dict):
            raise ValueError('Invalid completion message')
        calls = response.get('tool_calls') or []
        content = response.get('content')
        if not calls:
            if not isinstance(content, str):
                raise ValueError('Invalid final message')
            return {'text': content, 'rejected_tool_calls': rejected}
        if not isinstance(calls, list) or len(calls) > 8:
            raise ValueError('Invalid tool call list')
        batch = []
        for call in calls:
            function = call.get('function') if isinstance(call, dict) else None
            ident = call.get('id') if isinstance(call, dict) else None
            if (not isinstance(function, dict) or not isinstance(ident, str)
                    or not ident or ident in seen_ids or call.get('type') != 'function'):
                raise ValueError('Invalid or repeated tool call')
            name, raw = function.get('name'), function.get('arguments')
            if not isinstance(name, str) or not isinstance(raw, str):
                raise ValueError('Invalid tool call fields')
            seen_ids.add(ident)
            batch.append({'id': ident, 'type': 'function', 'function': {'name': name, 'arguments': raw}})
        assistant = {'role': 'assistant', 'content': content, 'tool_calls': batch}
        if isinstance(response.get('reasoning_content'), str):
            assistant['reasoning_content'] = response['reasoning_content']
        messages.append(assistant)
        for call in batch:
            name, raw = call['function']['name'], call['function']['arguments']
            if name not in ALLOWED:
                rejected += 1
                result = {'error': 'Tool unavailable in this session'}
            else:
                try:
                    arguments = json.loads(raw)
                except ValueError:
                    arguments = None
                if not isinstance(arguments, dict):
                    rejected += 1
                    result = {'error': 'Invalid tool arguments'}
                else:
                    result = call_tool(name, arguments)
            messages.append({'role': 'tool', 'tool_call_id': call['id'],
                             'content': result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)})
    raise RuntimeError('Dialogue limit reached without a final response')
