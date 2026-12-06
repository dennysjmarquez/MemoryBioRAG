"""Frozen retrieval smoke: FTS5, MCP without hints, C3 and random eligible hints."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import tempfile
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch

from qa_transferencia_pistas_c2 import MCPProcess, build_fixture, copy_sqlite
from core.memory.synapses import obtener_asociaciones_enriquecidas

FIXTURE = Path(__file__).resolve().parent / 'fixtures/torneo_memoria/piloto.json'
REF = re.compile(r'\b(?:expediente|bajo el nombre) ([^\W\d_]{5,})\b', re.I)


def lexical(db, query, _keywords):
    words = re.findall(r'[^\W\d_]{4,}', query.casefold())
    match = ' OR '.join(dict.fromkeys(f'"{word}"' for word in words))
    return [dict(concepto=k, contenido=t) for k,t in db.execute(
        'SELECT concepto, contenido FROM docs WHERE docs MATCH ? ORDER BY bm25(docs), concepto LIMIT 1', (match,))] if match else []


async def route(search, case):
    _, question, keywords, target, fragment = case
    queue = [(question, keywords)]
    seen = {question.casefold()}
    steps = []
    for query, terms in queue:
        if len(steps) == 3:
            break
        start = perf_counter_ns()
        rows = await search(query, terms)
        hit = target is not None and any(r['concepto'] == target and fragment in r.get('contenido', '') for r in rows)
        neighbors = [n for r in rows for n in r.get('asociaciones_enriquecidas', [])]
        steps.append(dict(consulta=query, resultados=[r['concepto'] for r in rows],
                          pistas=[n['concepto'] for n in neighbors], fuente=hit,
                          ms=(perf_counter_ns()-start)/1e6))
        if hit:
            break
        for text in [n.get('resumen', '') for n in neighbors] + [r.get('contenido', '') for r in rows]:
            for match in REF.finditer(text):
                word = match[1].casefold()
                if word not in seen:
                    seen.add(word)
                    queue.append((word, word))
    return dict(fuente=any(s['fuente'] for s in steps) if target else None,
                llamadas=len(steps), pasos=steps)


async def main():
    raw = FIXTURE.read_bytes()
    data = json.loads(raw)
    cases = data['casos']
    report = {}
    with sqlite3.connect(':memory:') as db:
        db.execute("CREATE VIRTUAL TABLE docs USING fts5(concepto UNINDEXED, contenido, tokenize='unicode61 remove_diacritics 2')")
        db.executemany('INSERT INTO docs VALUES (?,?)', [(k,t) for k,t,_ in data['documentos']])

        async def fts(query, terms):
            return lexical(db, query, terms)

        report['bm25'] = {c[0]: await route(fts, c) for c in cases}
    with tempfile.TemporaryDirectory(prefix='qa-torneo-') as directory, patch.dict(os.environ, {'BIORAG_CANAL2_MODO': 'ancla_c3'}):
        temp = Path(directory)
        base = temp / 'base.db'
        await build_fixture(base, temp, [dict(episode_id=k, ruta_2_saltos=None, aristas_gold=[],
            nodos=[dict(concepto=k, contenido=t, sustantivos_clave=s)]) for k,t,s in data['documentos']])
        with sqlite3.connect(base) as db:
            db.execute('DELETE FROM sinapsis')
            db.executemany("INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?, ?, .65, 'co_semantica')", data['enlaces'])
        for arm, seed in [('sin_canal2', None), ('c3', None)] + [(f'azar_{n}', n) for n in (11, 29, 53)]:
            path = temp / f'{arm}.db'
            copy_sqlite(base, path)
            randomizer = random.Random(seed)
            with sqlite3.connect(base.as_uri()+'?mode=ro', uri=True) as view:
                store = SimpleNamespace(cursor=view.cursor(), conn=view)

                def shuffle(_root, pool):
                    return randomizer.sample(range(len(pool)), len(pool))

                async with MCPProcess(path, temp) as mcp:
                    async def search(query, terms):
                        _, response = await mcp.call('recordar', dict(query=query, sustantivos_clave=terms,
                            asociados=arm == 'c3', completo=True, limite=1, context_window=0))
                        rows = response['resultados']
                        if seed is not None:
                            for row in rows:
                                key = row['concepto']
                                row['asociaciones_enriquecidas'] = obtener_asociaciones_enriquecidas(
                                    store, [key], estable_por_raiz=True, _ordenar=shuffle)[key]
                        return rows

                    report[arm] = {c[0]: await route(search, c) for c in cases}
        for case in cases:
            roots = [v[case[0]]['pasos'][0]['resultados'] for k,v in report.items() if k != 'bm25']
            if any(r != roots[0] for r in roots):
                raise RuntimeError(f'Cambió el canal 1 de {case[0]}: {roots}')
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), brazos=report), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
