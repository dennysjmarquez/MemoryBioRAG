"""Local synthetic JSONL runner. Standard output contains aggregated counts only."""
import argparse
import hashlib
import logging
from collections import Counter
from contextlib import asynccontextmanager, closing
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from core.mcp_server.route_provisional import visible_concepts
from scripts.experimentos.compatibilidad_nemotron import _child_environment

_CHILD = '''
import anyio
from mcp.server.stdio import stdio_server
from core.mcp_server.server import _build_server
from scripts.experimentos.piloto_rutas_stdio import private_transport
with private_transport() as (protocol, report):
    async def run():
        mcp = _build_server(corrections_stdio=True)._mcp_server
        async with stdio_server(stdout=anyio.wrap_file(protocol)) as (reader, writer):
            await mcp.run(reader, writer, mcp.create_initialization_options())
    anyio.run(run)
'''
_GROUPS = {'reformulacion', 'pista_debil', 'otra_entidad', 'negacion', 'ambiguo'}
_FIELDS = ('casos', 'no_elegibles', 'aciertos_estrictos', 'rescates_adicionales',
           'ofertas_indebidas', 'abstenciones', 'divergencias', 'errores', 'rescates_sobre_literal')


@asynccontextmanager
async def _session(db, enabled, equivalences=None, *, provenance=False):
    env = _child_environment(str(db.parent), db)
    env['BIORAG_RUTA_PISTAS_EXPERIMENTAL'] = str(int(enabled))
    env['BIORAG_RUTA_PROCEDENCIA_EXPERIMENTAL'] = str(int(provenance))
    if equivalences is not None:
        env['BIORAG_RUTA_EQUIVALENCIAS_EXPERIMENTAL'] = str(equivalences)
    params = StdioServerParameters(command=sys.executable, args=['-c', _CHILD],
                                  env=env, cwd=str(db.parent))
    with open(db.parent / 'private.log', 'w', encoding='utf-8') as log:
        async with stdio_client(params, errlog=log) as (reader, writer):
            async with ClientSession(reader, writer) as client:
                await client.initialize()

                async def call(name, args):
                    with anyio.fail_after(75):
                        result = await client.call_tool(name, args)
                    if result.isError or not result.content:
                        raise ValueError('invalid tool response')
                    text = result.content[0].text
                    data = json.loads(text[text.index('{'):])
                    if data.get('status') == 'error':
                        raise ValueError('rejected tool arguments')
                    return data

                yield call


def _seed(db, memories):
    from core.memory_store import SQLiteMemoryBioRAG
    SQLiteMemoryBioRAG(str(db)).cerrar_sistema()
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.executemany('INSERT INTO largo_plazo(concepto,contenido,categoria,estado) VALUES (?,?,1,\'activo\')',
                         ((row['id'], row['contenido']) for row in memories))


def _args(values, question=None):
    from core.mcp_server._shared import _sustantivo_valido
    from core.memory.route_cue_store import key
    args = dict(values)
    args.pop('pregunta_original', None)
    if args.get('query') and not args.get('sustantivos_clave'):
        words = list(dict.fromkeys(w for w in key(args['query']).split() if _sustantivo_valido(w)))
        if not words:
            raise ValueError('missing nouns')
        args['sustantivos_clave'] = ','.join(words[:10])
    if question is not None:
        args['pregunta_original'] = question
    return args


async def _episode(episode, root, counts, totals, snapshot=None, equivalences=None):
    db = root / 'seed.db'
    if snapshot is None:
        _seed(db, episode['recuerdos'])
    else:
        with closing(sqlite3.connect(snapshot.as_uri() + '?mode=ro', uri=True)) as src, \
             closing(sqlite3.connect(db)) as dst:
            src.backup(dst)
    learned = set()
    provenance = any('pista_intermedia' in item for item in episode['aprendizajes'])
    async with _session(db, True, equivalences, provenance=provenance) as call:
        for item in episode['aprendizajes']:
            target = item['destino_confirmado']
            try:
                first = await call('recordar', _args(item['intento'], item['pregunta_original']))
                clue = item.get('pista_intermedia')
                declaration = {}
                if clue is not None:
                    middle = await call('recordar', _args(clue['busqueda']))
                    declaration = dict(pista_ruta=middle['ruta_provisional']['referencia'],
                                       pista_recuerdo=clue['recuerdo'], pista_fragmento=clue['fragmento'])
                hit = await call('recordar', _args(item['recuperacion']))
                shown = {x['concepto'] for field in ('resultados', 'sugerencias_corticales')
                         for x in hit.get(field, [])}
                if target in visible_concepts(first) or target not in shown:
                    totals['aprendizajes_invalidos'] += 1
                    continue
                receipt = await call('feedback', dict(concepto=target, util=True, confirmar_ruta=True,
                    intento_ruta=first['ruta_provisional']['referencia'],
                    recuperacion_ruta=hit['ruta_provisional']['referencia'], **declaration))
                if receipt.get('ruta', {}).get('estado') != 'guardada_en_observacion':
                    totals['aprendizajes_invalidos'] += 1
                    continue
                if declaration:
                    if receipt['ruta'].get('pista_intermedia') == 'guardada':
                        totals['pistas_intermedias_guardadas'] += 1
                    else:
                        totals['pistas_intermedias_no_guardadas'] += 1
                learned.add(target)
                totals['aprendizajes_guardados'] += 1
            except Exception:
                totals['errores_aprendizaje'] += 1
    # Every arm of every case starts from the same post-learning snapshot.
    for i, case in enumerate(episode['pruebas']):
        group = case['grupo']
        if group not in _GROUPS:
            totals['entradas_invalidas'] += 1
            continue
        arms = ('control', 'pistas', 'equivalencias') if equivalences else ('control', 'pistas')
        pair = [counts[group][arm] for arm in arms]
        for c in pair:
            c['casos'] += 1
        expected = case['destino_esperado']
        if expected is not None and expected not in learned:
            for c in pair:
                c['no_elegibles'] += 1
            continue
        answers = []
        try:
            for arm in arms:
                scratch = root / f'{i}-{arm}'
                scratch.mkdir()
                copy = scratch / 'copy.db'
                with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as src, \
                     closing(sqlite3.connect(copy)) as dst:
                    src.backup(dst)
                async with _session(copy, arm != 'control', equivalences if arm == 'equivalencias' else None) as call:
                    answers.append(await call('recordar', _args(case['argumentos_recordar'], case['pregunta_nueva'])))
        except Exception:
            for c in pair:
                c['errores'] += 1
            continue
        normal = [{k: v for k, v in a.items() if k not in ('aporte_ruta', 'ruta_provisional')} for a in answers]
        if any(n != normal[0] for n in normal[1:]):
            for c in pair:
                c['divergencias'] += 1
        normal_visible = visible_concepts(normal[0])
        strict_hit = any(a.get('concepto') == expected for a in answers[0].get('aporte_ruta', []))
        literal_hit = any(a.get('concepto') == expected for a in answers[1].get('aporte_ruta', []))
        for arm, c, answer, ordinary in zip(arms, pair, answers, normal):
            if expected is not None and expected in normal_visible:
                c['no_elegibles'] += 1
            offers = answer.get('aporte_ruta', [])
            if not offers:
                c['abstenciones'] += 1
            for a in offers:
                if a.get('concepto') != expected:
                    c['ofertas_indebidas'] += 1
                elif a.get('coincidencia') not in ('pistas', 'pistas_equivalencia'):
                    c['aciertos_estrictos'] += 1
                elif expected not in normal_visible and not strict_hit and normal[0] == ordinary:
                    c['rescates_adicionales'] += 1
                    if arm == 'equivalencias' and not literal_hit:
                        c['rescates_sobre_literal'] += 1


async def run(path, snapshot=None, equivalences=None):
    totals = Counter(dict.fromkeys(('episodios', 'entradas_invalidas', 'errores_episodio',
        'errores_aprendizaje', 'aprendizajes_invalidos', 'aprendizajes_guardados',
        'pistas_intermedias_guardadas', 'pistas_intermedias_no_guardadas'), 0))
    counts = {g: {a: Counter(dict.fromkeys(_FIELDS, 0)) for a in (('control', 'pistas', 'equivalencias') if equivalences else ('control', 'pistas'))}
              for g in sorted(_GROUPS)}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            episode = json.loads(line)
        except ValueError:
            totals['entradas_invalidas'] += 1
            continue
        totals['episodios'] += 1
        try:
            with TemporaryDirectory(prefix='biorag-synthetic-') as tmp:
                await _episode(episode, Path(tmp), counts, totals, snapshot, equivalences)
        except Exception:
            totals['errores_episodio'] += 1
    return {'version': 1, 'totales': totals, 'grupos': counts}


def _verified_copy(source, target, expected, *, limit):
    with source.open('rb') as handle:
        data = handle.read(limit + 1)
    if len(data) > limit or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('sealed input mismatch')
    target.write_bytes(data)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jsonl', type=Path)
    parser.add_argument('--snapshot', type=Path, help='Optional operator-approved offline SQLite copy; opened read-only')
    parser.add_argument('--equivalencias', type=Path, help='Optional frozen local directed phrase map')
    parser.add_argument('--sello-equivalencias', help='Pre-registered SHA-256 of the lexical resource')
    parser.add_argument('--sello-juego', help='Pre-registered SHA-256 of the evaluation JSONL')
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    # Prevent library initialization logs from leaking record text on stdout.
    from contextlib import redirect_stderr, redirect_stdout
    import io
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        try:
            snapshot = args.snapshot.resolve(strict=True) if args.snapshot else None
            equivalences = args.equivalencias.resolve(strict=True) if args.equivalencias else None
            if args.sello_equivalencias and equivalences is None:
                raise ValueError('missing sealed resource')
            with TemporaryDirectory(prefix='biorag-sealed-') as temporary:
                root = Path(temporary)
                game = args.jsonl
                if args.sello_juego:
                    game = _verified_copy(game, root / 'game.jsonl', args.sello_juego, limit=16 * 1024 * 1024)
                if equivalences:
                    from core.memory.route_cue_equivalences import load_equivalences
                    if args.sello_equivalencias:
                        equivalences = _verified_copy(equivalences, root / 'map.json',
                                                      args.sello_equivalencias, limit=65536)
                    load_equivalences(equivalences)
                report = anyio.run(run, game, snapshot, equivalences)
        except (OSError, ValueError):
            report = {'version': 1, 'errores_entrada': 1}
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
