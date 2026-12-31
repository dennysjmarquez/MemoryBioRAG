"""Synthetic-only manual routes pilot; no real-reference or model argument."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from core.memory.route_confirmation_schema import TABLE
from scripts.experimentos.compatibilidad_nemotron import _child_environment
from scripts.experimentos.conductor_super_vl import CONTROL, _session
from scripts.experimentos.control_host_rutas import FIRST, SECOND, HINT
from scripts.experimentos.pantalla_piloto_humano import Journal, show


def search_gateway(rpc):
    """Expose only retrieval, independently of the trusted upstream inventory."""
    def call(method, params):
        if method == 'tools/list' and params == {}:
            tools = [tool for tool in rpc(method, params)['tools'] if tool['name'] == 'recordar']
            if len(tools) != 1:
                raise RuntimeError('Unexpected pilot tool inventory')
            return {'tools': tools}
        if (method == 'tools/call' and isinstance(params, dict) and set(params) == {'name', 'arguments'}
                and params['name'] == 'recordar' and isinstance(params['arguments'], dict)
                and set(params['arguments']) == {'query', 'sustantivos_clave'}
                and all(isinstance(v, str) for v in params['arguments'].values())):
            return rpc(method, params)
        raise PermissionError('Unavailable in this pilot')
    return call


def _retrieve(call, query, hint):
    result = call('tools/call', dict(name='recordar', arguments=dict(query=query, sustantivos_clave=hint)))
    if result.get('isError'):
        raise RuntimeError('Pilot retrieval failed')
    text = result['content'][0]['text']
    return json.loads(text[text.index('{'):])


def _counts(db):
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
        return conn.execute(f"SELECT count(verdict), count(CASE WHEN outcome='promoted' THEN 1 END) FROM {TABLE}").fetchone()


def synthetic_trial(*, read, display, probe=None):
    with TemporaryDirectory(prefix='biorag-human-synthetic-') as temp:
        root = Path(temp)
        source = root / 'source.db'
        subprocess.run([sys.executable, str(CONTROL), 'fixture', str(source)], cwd=root,
                       env=_child_environment(temp, source), capture_output=True, check=True, timeout=40)
        with _session(source, 'json-only') as (proc, bridge, rpc, _):
            call = search_gateway(rpc)
            call('tools/list', {})
            if probe is not None:
                probe(call)
            first = _retrieve(call, FIRST, HINT)
            second = _retrieve(call, SECOND, HINT)
            if first.get('candidatas_ruta'):
                raise RuntimeError('Unexpected initial candidate')
            candidate, = second['candidatas_ruta']
            workspace, = root.glob('biorag-route-trial-*/memory.db')
            with closing(sqlite3.connect(workspace.as_uri() + '?mode=ro', uri=True)) as db:
                evidence, = db.execute('SELECT contenido FROM largo_plazo WHERE concepto=? AND estado=?',
                                       (candidate['concepto'], 'activo')).fetchone()
            if _counts(workspace) != (0, 0):
                raise RuntimeError('Unexpected prior memory effect')
            with Journal(root / 'journal.jsonl') as journal:
                show(journal, FIRST, SECOND, evidence, read=read, display=display)
                corrected = journal.stopped
            close = json.loads(bridge.close_episode())['result']
            if close.get('isError'):
                raise RuntimeError('Pilot close failed')
            verdicts, promotions = _counts(workspace)
            proc.stdin.close()
            if proc.wait(timeout=30) or json.loads(proc.stderr.read()) != dict(
                    status='ok', skipped_concurrent=0, error_procesamiento_rutas=0):
                raise RuntimeError('Unexpected MCP process status')
            return dict(status='stopped' if corrected or verdicts or promotions else 'completed',
                        candidates=1, human_records=1, corrections=int(corrected),
                        native_verdicts=verdicts, promotions=promotions)


def main():
    if len(sys.argv) != 1 or not sys.stdin.isatty():
        return 2
    try:
        report = synthetic_trial(read=input, display=lambda text: print(text, file=sys.stderr))
    except (Exception, KeyboardInterrupt):
        report = {'status': 'stopped'}
    print(json.dumps(report))
    return 0 if report['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
