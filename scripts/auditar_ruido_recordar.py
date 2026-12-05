"""Replay reported MCP searches on disposable SQLite copies; emit no content or node names."""
import argparse
import asyncio
import json
from pathlib import Path
import sqlite3
import tempfile
from contextlib import closing

from evaluar_qa_intuicion_asociaciones_e1 import MCPProcess

CASES = {
    'vehiculos_1': dict(query='vehiculo favorito dennys coche moto auto',
        sustantivos_clave='vehiculo,dennys,gusto',
        parafrasis='carro preferido,automovil favorito,moto que le gusta,vehiculo ideal sueño,transporte personal preferencia dennys',
        forzar_rafaga=True, rafaga_palabras='vehiculo,coche,moto,carro,auto,automovil,gusto,favorito,sueño,preferencia,dennys,marca,modelo,conducir,pasión',
        asociados=True, limite=10),
    'vehiculos_2': dict(query='vehiculo que le gusta dennys carro moto',
        sustantivos_clave='vehiculo,gusta,dennys',
        parafrasis='carro favorito de dennys,marca de auto que prefiere,moto que desea,coche que le llama la atencion,transporte que sueña',
        forzar_rafaga=True, rafaga_palabras='carro,moto,coche,vehiculo,auto,marca,favorito,sueño,dennys,gusta,comprar,conducir,modelo,deportivo,camioneta',
        asociados=True, deep=True, limite=8),
    'gustos': dict(query='gustos personales hobbies dennys favoritos',
        sustantivos_clave='dennys,gustos,personal',
        parafrasis='que le gusta a dennys,aficiones preferidas,vehiculo que desea,coche soñado,moto que quiere,marca auto favorita',
        forzar_rafaga=True, rafaga_palabras='dennys,gusto,aficion,hobby,vehiculo,coche,moto,carro,auto,marca,soñado,deseo,compra,pasatiempo,fin de semana',
        asociados=True, limite=10),
    'papa_pitufo': dict(query='papa pitufo', sustantivos_clave='papa,pitufo,personaje,smurf',
        parafrasis='papa smurf,papá smurf,elfo azul,barba blanca,cartoon', asociados=True, limite=5),
}


def variants(args):
    yield 'reportado', args
    yield 'sin_asociados', args | {'asociados': False}
    yield 'sin_parafrasis', {key: value for key, value in args.items() if key != 'parafrasis'}
    if args is CASES['papa_pitufo']:
        yield 'estricto', args | {'modo_estricto': True}
        yield 'sin_inferencia', args | {'usar_inferencia': False}
    if args.get('forzar_rafaga'):
        yield 'sin_rafaga', {key: value for key, value in args.items() if key not in ('forzar_rafaga', 'rafaga_palabras')}
    if args.get('deep'):
        yield 'sin_deep', args | {'deep': False}


def clone(source, target):
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


async def replay(source, selected):
    output = {}
    pseudonyms = {}
    with tempfile.TemporaryDirectory(prefix='qa-ruido-') as directory:
        temp = Path(directory)
        baseline = temp / 'base.db'
        clone(source.resolve(strict=True), baseline)
        for case in selected:
            output[case] = {}
            for variant, params in variants(CASES[case]):
                candidate = temp / f'{case}-{variant}.db'
                clone(baseline, candidate)
                async with MCPProcess(candidate, temp) as mcp:
                    _, response = await mcp.call('recordar', params)
                rows = response.get('resultados')
                if not isinstance(rows, list):
                    raise RuntimeError(f'Respuesta sin lista de resultados: {case}/{variant}')
                output[case][variant] = dict(total=response.get('total'), trazabilidad=response.get('trazabilidad', {}), resultados=[
                    dict(id_local=pseudonyms.setdefault(row['concepto'], len(pseudonyms) + 1),
                         score=row.get('score_hibrido'), score_base=row.get('score_hibrido_base'))
                    for row in rows])
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db', type=Path)
    parser.add_argument('--caso', action='append', choices=CASES)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(replay(args.db, args.caso or CASES)), indent=2, ensure_ascii=False))
