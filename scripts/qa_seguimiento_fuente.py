"""Paired MCP shadow pilot: follow a named reference, not merely a mention."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from unittest.mock import patch

from qa_torneo_memoria import MCPProcess, build_fixture, copy_sqlite

FIXTURE = Path(__file__).resolve().parent / 'fixtures/seguimiento_fuente/casos.json'
REFERENCE = re.compile(r'\bexpediente\s+([^\W\d_]+)', re.I)
HEADING = re.compile(r'^\s*expediente\s+([^.!?]+)\.', re.I)


def normalize(text):
    return ' '.join(text.casefold().split())


def matches(row, reference):
    title = HEADING.match(row.get('contenido', ''))
    return bool(title and normalize(title[1]) == normalize(reference))


async def trial(mcp, case, mode):
    _, initial = await mcp.call('recordar', dict(query=case['query'], sustantivos_clave=case['keywords'],
        limite=1, completo=True, asociados=False, context_window=0))
    root = initial['resultados'][0]
    if root['concepto'] != case['raiz']:
        raise RuntimeError(f"La raíz prevista no abre el recorrido: {case['id']}")
    references = list(dict.fromkeys(normalize(m[1]) for m in REFERENCE.finditer(root['contenido'])))[:2]
    if not references:
        raise RuntimeError(f"Sin referencia en la raíz para {case['id']}")
    steps = []
    chosen = None
    for reference in references:
        _, response = await mcp.call('recordar', dict(query=reference, sustantivos_clave=reference,
            limite=1 if mode=='normal' else 3, completo=True, asociados=False, context_window=0))
        rows = response.get('resultados')
        if not isinstance(rows, list):
            raise RuntimeError(f'Respuesta MCP inválida para {reference}: {response}')
        exact = [r for r in rows if matches(r, reference)]
        if mode == 'verificar_titulo':
            chosen = exact[0] if len(exact) == 1 else None
        else:
            chosen = next(iter(rows), None)
            if chosen and chosen['concepto'] == root['concepto']:
                chosen = None
        steps.append(dict(referencia=reference, candidatos=[r['concepto'] for r in rows],
            exactos=[r['concepto'] for r in exact], cita=chosen['concepto'] if chosen else None))
        if chosen:
            break
    gold = case['fuente']
    verified = bool(chosen and gold and chosen['concepto'] == gold and case['fragmento'] in chosen['contenido'])
    return dict(fuente=verified if gold else None, falso_respaldo=bool(chosen and not verified),
                abstencion=chosen is None, respuesta=(f"Según {chosen['concepto']}: «{chosen['contenido']}»" if chosen else
                'No encontré un documento que respalde la respuesta.'), llamadas=1+len(steps), pasos=steps)


async def main(fixture=FIXTURE):
    raw = fixture.read_bytes()
    spec = json.loads(raw)
    with tempfile.TemporaryDirectory(prefix='qa-seguimiento-') as folder, patch.dict(os.environ, {'BIORAG_CANAL2_MODO':'ancla_c3'}):
        temp = Path(folder)
        base = temp/'base.db'
        await build_fixture(base,temp,[dict(episode_id=k,ruta_2_saltos=None,aristas_gold=[],
            nodos=[dict(concepto=k,contenido=t,sustantivos_clave=s)]) for k,t,s in spec['documentos']])
        arms = {}
        for mode in ('normal','control_top3','verificar_titulo'):
            path = temp/f'{mode}.db'
            copy_sqlite(base,path)
            async with MCPProcess(path,temp) as mcp:
                arms[mode] = {case['id']:await trial(mcp,case,mode) for case in spec['casos']}
        for case in spec['casos']:
            key = case['id']
            a,b = (arms[k][key]['pasos'][0]['candidatos'] for k in ('control_top3','verificar_titulo'))
            if a != b:
                raise RuntimeError(f'MCP no devolvió el mismo pool top‑3: {key}')
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), brazos=arms), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    asyncio.run(main(parser.parse_args().fixture))
