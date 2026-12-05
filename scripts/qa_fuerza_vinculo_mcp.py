"""Paired exploratory pilot: actual co-occurrence birth, frozen C3, real MCP."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from qa_transferencia_pistas_c2 import MCPProcess, build_fixture, copy_sqlite, trial
from core.memory.consolidation import _auto_generar_co_ocurrencia
from core.neurona_asociativa import construir

ROOT = 'qa_estacion_neravia'
CLUE = 'qa_indice_neravia'
SOURCE = 'qa_registro_dolomita'
EVIDENCE = 'La compuerta se abre con la palanca verde.'
NODES = [
    (ROOT, 'Estación Neravia: compuerta hidráulica cerrada.', 'estación,neravia,compuerta'),
    (CLUE, 'Índice de la compuerta hidráulica. Término de consulta: dolomita.', 'índice,compuerta,hidráulica'),
    (SOURCE, 'Registro dolomita. ' + EVIDENCE, 'registro,dolomita,palanca'),
]
DECOYS = [(f'qa_nota_neravia_{i}', f'Nota de archivo. Término de consulta: {term}.',
           f'nota,archivo,{term}') for i, term in enumerate(
               ('feldespato', 'aragonita', 'malaquita', 'pirita', 'calcita'))]
ARGS = dict(query='¿Cómo se abre la compuerta de la estación Neravia?', limite=1,
            context_window=0, sustantivos_clave='estación,neravia,compuerta')


def graph(db):
    return {(a,b,t): w for a,b,t,w in db.execute('SELECT origen,destino,tipo,peso FROM sinapsis')}


def birth(path, route, active):
    with sqlite3.connect(path) as db:
        before = graph(db)
        if route == 'comunicaciones':
            db.execute("INSERT INTO comunicaciones(origen,contenido,timestamp) VALUES ('qa',?,1)",
                       ('compuerta hidráulica estación Neravia',))
        cursor = db.cursor()
        with patch.dict(os.environ, {'BIORAG_NEURONA_ASOCIATIVA': str(int(active))}):
            _auto_generar_co_ocurrencia(SimpleNamespace(cursor=cursor, conn=db),
                                       [n[:2] for n in NODES[:2 if route == 'sesion' else 1]])
        after = graph(db)
        expected = (ROOT, CLUE, 'co_ocurrencia')
        if after.keys() - before.keys() != {expected} or any(after.get(k) != w for k,w in before.items()):
            raise RuntimeError(f'Grafo no pareado en {route}: nuevos={after.keys() - before.keys()}')
        weight = after[expected]
        historical = .5 if route == 'sesion' else .4
        if (not active and weight != historical) or (active and not historical < weight <= .9):
            raise RuntimeError(f'Peso inesperado en {route}: {weight}')
        return dict(origen=ROOT, destino=CLUE, tipo=expected[2], peso=weight,
                    elegible=weight >= .5, tope=weight == .9)


async def pilot():
    with tempfile.TemporaryDirectory(prefix='qa-fuerza-mcp-') as directory:
        temp = Path(directory)
        fixture = temp / 'fixture.db'
        with patch.dict(os.environ, {'BIORAG_CANAL2_MODO': 'ancla_c3', 'BIORAG_NEURONA_ASOCIATIVA': '0'}):
            await build_fixture(fixture, temp, [dict(episode_id=k, ruta_2_saltos=None, aristas_gold=[],
                nodos=[dict(concepto=k, contenido=t, sustantivos_clave=s)]) for k,t,s in NODES + DECOYS])
            with sqlite3.connect(fixture) as db:
                db.execute('DELETE FROM comunicaciones')
                db.execute('DELETE FROM sinapsis')
                db.executemany("INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?, ?, .65, 'co_semantica')",
                               [(ROOT, n[0]) for n in DECOYS])
                if construir(db.cursor()) is None:
                    raise RuntimeError('Falta artefacto neuronal')
            report = {}
            for route in ('sesion', 'comunicaciones'):
                arms = {}
                for active, name in [(False, 'historico'), (True, 'neuronal')]:
                    path = temp / f'{route}-{name}.db'
                    copy_sqlite(fixture, path)
                    edge = birth(path, route, active)
                    async with MCPProcess(path, temp) as mcp:
                        trace = await trial(mcp, ARGS, SOURCE, EVIDENCE, raiz=ROOT, traza_detallada=True)
                    edge['visible'] = CLUE in trace['vecinos']
                    arms[name] = dict(nacimiento=edge, recorrido=trace)
                old, new = (arms[n]['recorrido'] for n in ('historico', 'neuronal'))
                report[route] = dict(**arms, fuente_esperada=SOURCE, evidencia_esperada=EVIDENCE, entradas=[n for n in new['vecinos'] if n not in old['vecinos']],
                    salidas=[n for n in old['vecinos'] if n not in new['vecinos']],
                    perdida_top5_protegida=CLUE in old['vecinos'] and CLUE not in new['vecinos'],
                    delta_llamadas=new['llamadas'] - old['llamadas'])
            return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', type=Path, help='Guardar trazas en este archivo')
    args = parser.parse_args()
    text = json.dumps(asyncio.run(pilot()), ensure_ascii=False, indent=2)
    if args.json:
        args.json.write_text(text + '\n', encoding='utf-8')
    print(text)
