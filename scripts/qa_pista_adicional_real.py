"""MCP real: sonda sintética con cinco vecinos protegidos, sin tocar producción."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from qa_fuerza_vinculo_mcp import build_fixture, MCPProcess, rank, obtener_asociaciones_enriquecidas
from qa_pista_reformulacion_c2 import trial


async def probe(*, context_control=False, case=None):
    root, clue, source = 'qa_torre_tevrana', 'qa_indice_faro', 'qa_registro_jadeita'
    fragment = 'Se libera girando el seguro rojo.'
    args = dict(query='¿Cómo se libera el panel de la torre Tevrana?',
                sustantivos_clave='torre,tevrana,panel', limite=1, context_window=0)
    nodes = [(root, 'Torre Tevrana: panel mecánico, control nocturno.', 'torre,tevrana,panel'),
             (clue, 'Panel mecánico: archivo auxiliar. Término de consulta: jadeíta.', 'archivo,auxiliar'),
             (source, 'Registro jadeíta. ' + fragment, 'registro,jadeíta,seguro')]
    if case:
        nodes = case['nodes']
        root, clue, source = [n[0] for n in nodes]
        fragment, args = case['fragment'], case['args']
    protected = [(f'qa_nota_{i}', 'Nota de inventario.', 'nota,inventario') for i in range(5)]
    with TemporaryDirectory(prefix='qa-pista-adicional-') as directory:
        temp = Path(directory)
        reports = {}
        for mode in (('historica', 'opcional', 'negativo', 'negativo_historico')
                     if case else ('historica', 'opcional', 'negativo')):
            path = temp / f'{mode}.db'
            data = nodes + protected
            if mode.startswith('negativo'):
                data = [(k, (case['negative'] if case else 'Registro jadeíta. Solo contiene inventario.') if k == source else t, s)
                        for k,t,s in data]
            await build_fixture(path, temp, [dict(episode_id=k, ruta_2_saltos=None, aristas_gold=[],
                nodos=[dict(concepto=k, contenido=t, sustantivos_clave=s)]) for k,t,s in data])
            with sqlite3.connect(path) as db:
                db.execute('DELETE FROM sinapsis')
                db.executemany('INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?,?,?,?)',
                    [(root,k,.7,'manual') for k,_,_ in protected] + [(root,clue,.64,'co_ocurrencia')]
                    + ([(clue, source, .64, 'co_ocurrencia')] if context_control else []))
                cursor = db.cursor()
                pool = obtener_asociaciones_enriquecidas(SimpleNamespace(cursor=cursor, conn=db),
                    [root], top_vecinos=6, estable_por_raiz=True,
                    _ordenar=lambda r, p: rank(cursor,r,p))[root]
            assert len(pool) == 6 and pool[5]['concepto'] == clue
            async with MCPProcess(path,temp) as mcp:
                if context_control:
                    _, first = await mcp.call('recordar', dict(args, context_window=2, asociados=True))
                    found = any(row['concepto'] == source and fragment in row.get('contenido', '')
                                for row in first.get('contexto_expandido', []))
                    assert found == (mode != 'negativo'), first
                    reports[mode] = dict(verificado=found, llamadas=1, recuperacion='contexto')
                    continue
                report = await trial(mcp,args,source,fragment,raiz=root,traza_detallada=True,
                                     overflow=pool[5:] if mode in ('opcional', 'negativo') else None)
            assert report['vecinos'] == [n['concepto'] for n in pool[:5]]
            assert report['llamadas'] <= 3
            if not case:
                assert report['verificado'] == (mode == 'opcional'), report
            reports[mode] = report
        return reports


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context-control', action='store_true')
    parser.add_argument('--cases', type=Path)
    args = parser.parse_args()
    if args.cases and args.context_control:
        parser.error('--cases y --context-control son contrastes separados')

    async def run():
        if args.cases:
            return {key: await probe(case=case) for key, case in json.loads(args.cases.read_text()).items()}
        return await probe(context_control=args.context_control)
    with patch.dict(os.environ, {'BIORAG_CANAL2_MODO': 'ancla_c3', 'BIORAG_NEURONA_ASOCIATIVA': '0'}):
        print(json.dumps(asyncio.run(run()), ensure_ascii=False, indent=2))
