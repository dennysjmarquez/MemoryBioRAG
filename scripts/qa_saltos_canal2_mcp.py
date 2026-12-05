"""Exploratory MCP replay, separate from official QA; only public synthetic fixtures."""
import asyncio
import json
import os
from pathlib import Path
import tempfile

from evaluar_qa_intuicion_asociaciones_e1 import MCPProcess, build_fixture, copy_sqlite, load_gold


async def replay(mcp, ep):
    root = ep['ancla']
    known = {n['concepto']: n['contenido'] for n in ep['nodos']}
    gold = ep['evidencia_pistas']
    q = ep['consultas'][0]
    _, response = await mcp.call('recordar', dict(query=q['query'], sustantivos_clave=q['sustantivos_clave'],
                                                 limite=5, asociados=True, context_window=0))
    primary = [r['concepto'] for r in response.get('resultados', [])]
    anchors = [r for r in response.get('resultados', []) if r['concepto'] == root]
    queue = [a['concepto'] for r in anchors for a in r.get('asociaciones_enriquecidas', [])]
    calls = 1
    verified = None
    seen = set(primary)
    for n in response.get('resultados', []):
        key = n['concepto']
        if key in gold and gold[key] in n.get('contenido', ''):
            verified = key
            break
    while queue and calls < 4 and verified is None:
        key = queue.pop(0)
        if key in seen:
            continue
        seen.add(key)
        # Blind follower: no gold used to formulate or prioritize follow-ups.
        _, result = await mcp.call('recordar', dict(query=key, completo=True,
                                                   limite=5, asociados=True, context_window=0))
        calls += 1
        for n in result.get('resultados', []):
            name = n['concepto']
            if name in gold and gold[name] in n.get('contenido', ''):
                verified = name
                break
            if name == key:
                queue.extend(a['concepto'] for a in n.get('asociaciones_enriquecidas', []))
    return dict(id=ep['episode_id'], primarios=primary, raiz_visible=bool(anchors),
                verificado=verified, llamadas=calls, nodos_fixture=len(known))


async def main():
    episodes = [next(e for e in load_gold() if e['stratum'] == 'pista_1_salto')]
    with tempfile.TemporaryDirectory(prefix='qa-saltos-c2-') as directory:
        temp = Path(directory)
        prior = os.environ.pop('BIORAG_CANAL2_MODO', None)
        try:
            fixture = temp / 'fixture.db'
            await build_fixture(fixture, temp, episodes)
            report = {}
            for mode in ('historico', 'manual_estable', 'ancla_c3'):
                os.environ['BIORAG_CANAL2_MODO'] = mode
                db = temp / (mode + '.db')
                copy_sqlite(fixture, db)
                async with MCPProcess(db, temp) as mcp:
                    report[mode] = [await replay(mcp, ep) for ep in episodes]
            if any([r['primarios'] for r in rows] != [r['primarios'] for r in report['historico']]
                   for rows in report.values()):
                raise RuntimeError('Los resultados primarios difieren entre brazos')
            print(json.dumps(report, ensure_ascii=False, indent=2))
        finally:
            if prior is None:
                os.environ.pop('BIORAG_CANAL2_MODO', None)
            else:
                os.environ['BIORAG_CANAL2_MODO'] = prior


if __name__ == '__main__':
    asyncio.run(main())
