"""New synthetic episode; run the unchanged development selector over real MCP."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from evaluar_qa_intuicion_asociaciones_e1 import MCPProcess, build_fixture, copy_sqlite
from qa_pista_reformulacion_c2 import trial

ROOT = 'qa_observatorio_zeltoria'
NODES = [
    (ROOT, 'Inventario del observatorio Zeltoria: el telescopio fue entregado con el espejo cubierto.', 'inventario,observatorio,zeltoria,telescopio'),
    ('qa_indice_manivela', 'El índice describe la apertura de la cubierta. Término de consulta: cinabrio.', 'índice,cubierta'),
    ('qa_indice_origen', 'El índice describe la fabricación del telescopio. Término de consulta: obsidiana.', 'índice,telescopio'),
    ('qa_indice_turnos', 'El índice describe el turno nocturno. Término de consulta: turmalina.', 'índice,turno'),
    ('qa_manual_cinabrio', 'Manual cinabrio. Hay que girar la manivela dos veces.', 'manual,cinabrio,manivela'),
    ('qa_registro_obsidiana', 'Registro obsidiana. El fabricante fue el taller de Lesmara.', 'registro,obsidiana,lesmara'),
]
CASES = {
    'procedimiento': ('¿Cómo se retira la cubierta del telescopio del observatorio Zeltoria?', NODES[4][0], 'Hay que girar la manivela dos veces.'),
    'origen': ('¿Quién construyó el telescopio del observatorio Zeltoria?', NODES[5][0], 'El fabricante fue el taller de Lesmara.'),
}


async def main(*, resumen=False):
    previous = os.environ.pop('BIORAG_CANAL2_MODO', None)
    try:
        with tempfile.TemporaryDirectory(prefix='qa-transfer-c2-') as directory:
            temp = Path(directory)
            fixture = temp / 'fixture.db'
            await build_fixture(fixture, temp, [dict(episode_id='observatorio', ruta_2_saltos=None,
                aristas_gold=[], nodos=[dict(concepto=k, contenido=t, sustantivos_clave=s) for k,t,s in NODES])])
            with sqlite3.connect(fixture) as db:
                db.execute('DELETE FROM sinapsis WHERE origen=? OR destino=?', (ROOT, ROOT))
                db.executemany("INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?, ?, ?, 'co_semantica')",
                               [(ROOT, NODES[i][0], weight) for i, weight in ((3,.85),(1,.81),(2,.80))])
            report = {}
            for name, mode, choose in [('historico','historico',False), ('ancla','ancla_c3',False),
                                       ('selector','ancla_c3',True)]:
                os.environ['BIORAG_CANAL2_MODO'] = mode
                copy = temp / f'{name}.db'
                copy_sqlite(fixture, copy)
                async with MCPProcess(copy, temp) as mcp:
                    report[name] = {key: await trial(mcp, dict(query=q, limite=1, context_window=0,
                        sustantivos_clave='observatorio,zeltoria,telescopio'), target, evidence,
                        raiz=ROOT, elegir=choose, variantes=choose) for key,(q,target,evidence) in CASES.items()}
            for case in CASES:
                if report['ancla'][case]['vecinos'] != report['selector'][case]['vecinos']:
                    raise RuntimeError('Los brazos C3 no recibieron idénticos vecinos')
            if resumen:
                print('Prueba extra: ¿Estrella C3 ayuda a encontrar la fuente al ordenar las conexiones entre recuerdos?')
                print('Estrella C3 trabaja en el Canal 2; no reordena los resultados finales de búsqueda.')
                print('Fuentes verificadas = casos donde se encontró la fuente esperada. Llamadas = peticiones al servidor MCP.')
                print(f'{"Modo":<38} {"Fuentes verificadas":<24} Llamadas totales')
                for name, rows in report.items():
                    ok = sum(r['verificado'] for r in rows.values())
                    calls = sum(r['llamadas'] for r in rows.values())
                    label = {'historico': 'Histórico (sin C3)', 'ancla': '🧠 Estrella C3 (ancla)',
                             'selector': '🧠 Estrella C3 + selector de pistas'}[name]
                    print(f'{label:<38} {f"{ok}/{len(rows)}":<24} {calls}')
                print('Prueba pequeña con casos inventados; no cuenta para la evaluación principal.')
            else:
                print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        if previous is None:
            os.environ.pop('BIORAG_CANAL2_MODO', None)
        else:
            os.environ['BIORAG_CANAL2_MODO'] = previous


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resumen", action="store_true")
    asyncio.run(main(resumen=parser.parse_args().resumen))
