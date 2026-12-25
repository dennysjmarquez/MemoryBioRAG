"""Open synthetic MCP replay of first-response evidence; no reference arm."""
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import anyio
from core.mcp_server.route_provisional import visible_concepts
from scripts.experimentos.ensayo_rutas_pistas import _seed, _session

FAMILIES = (
    ('azahar', 'volante', 'guía de cedro', 'guía de olmo'),
    ('grafito', 'palanca', 'manual de jade', 'manual de ópalo'),
)
CASES = ('visible', 'referencia_visible', 'fuente_no_vinculada', 'fuera_de_respuesta', 'evidencia_insuficiente', 'fuente_cambiada')


async def read(call, phrase):
    return await call('recordar', dict(query=phrase, sustantivos_clave=phrase.split()[0]))


def results(payload):
    return {x['concepto']: x.get('contenido') for x in payload['resultados']}


async def episode(folder, family):
    key, clue, a, b = family
    source, anonymous = f'constancia {key}', f'apunte {key}'
    miss1, miss2, distractor = f'color {key}', f'margen {key}', f'índice {key}'
    proof = f'Inspección {key}: {a} usó {clue}; {b} no usó {clue}.'
    public_header = f'Registro de identidad: {a}.'
    verified_target = f'{public_header} Usó {clue}; {b} no usó {clue}.'
    notes = {a: verified_target, b: f'Registro distinto: {b}.', source: proof,
             anonymous: f'Uno de los dos usó {clue}; no identifica cuál.',
             miss1: 'Ajusta el color de pantalla.', miss2: 'Ajusta el margen.', distractor: 'Lista capítulos.'}
    folder.mkdir()
    seed = folder / 'seed.db'
    _seed(seed, [dict(id=k, contenido=v) for k, v in notes.items()])
    async with _session(seed, False) as call:
        first = await read(call, miss1)
        second = await read(call, miss2)
        recovery = await read(call, a)
        if a in (visible_concepts(first) | visible_concepts(second)) or a not in results(recovery):
            return dict(familia=key, aprendizaje='no_elegible', originales=3)
        receipt = await call('feedback', dict(concepto=a, util=True, confirmar_ruta=True,
                             intento_ruta=second['ruta_provisional']['referencia'],
                             recuperacion_ruta=recovery['ruta_provisional']['referencia']))
    if receipt.get('ruta', {}).get('estado') != 'guardada_en_observacion':
        return dict(familia=key, aprendizaje='no_guardada', originales=3, feedback=1)
    rows = []
    for case in CASES:
        template = folder / (case + '.db')
        template.write_bytes(seed.read_bytes())
        if case == 'fuente_cambiada':
            with sqlite3.connect(template) as conn:
                conn.execute('UPDATE largo_plazo SET contenido=? WHERE concepto=?',
                             (f'Corrección {key}: constancia retirada por inconsistencia.', source))
        image = template.read_bytes()
        q = {'visible': a, 'referencia_visible': source, 'fuente_no_vinculada': anonymous,
             'fuera_de_respuesta': distractor, 'evidencia_insuficiente': source, 'fuente_cambiada': source}[case]
        arms = {}
        for arm in ('normal', 'ruta_primera'):
            path = folder / f'{case}-{arm}'
            path.mkdir()
            db = path / 'copy.db'
            db.write_bytes(image)
            assert hashlib.sha256(db.read_bytes()).digest() == hashlib.sha256(image).digest()
            async with _session(db, False) as call:
                initial = await read(call, q)
                ordinary = {k: v for k, v in initial.items() if k != 'ruta_provisional'}
                if arm == 'normal':
                    first_ordinary = ordinary
                elif ordinary != first_ordinary:
                    raise ValueError('different ordinary first response')
                first_results = results(initial)
                seen = dict(first_results)
                calls = [q]
                # Evaluator rule: the exact synthetic statement must identify and
                # distinguish the episode. An anonymous mention cannot bind it.
                def enough():
                    if case == 'evidencia_insuficiente':
                        return False  # simulated user supplied no distinguishing criterion
                    # In this scenario the changed authoritative source is a veto.
                    if source in seen and seen[source] != proof:
                        return False
                    return a in seen and (seen[a] == verified_target or seen.get(source) == proof)

                if not enough() and case != 'evidencia_insuficiente':
                    # The same first response can identify the destination by name
                    # for normal search. Both pay for the same content retrieval.
                    pointer = seen.get(source) == proof
                    for continuation in ((a,) if pointer else (source, a)):
                        if enough():
                            break
                        calls.append(continuation)
                        seen.update(results(await read(call, continuation)))
                evidence = (seen.get(source) if seen.get(source) == proof else seen.get(a)) if enough() else None
                arms[arm] = dict(llamadas=calls, lecturas_por_referencia=0, interprete=0,
                                 oferta_evaluador=a if enough() else None, evidencia=evidence,
                                 primera_fuente=first_results.get(source), primera_visible=a in first_results)
        rows.append(dict(caso=case, brazos=arms))
    return dict(familia=key, aprendizaje='guardada', originales=3, feedback=1, resultados=rows)


async def main():
    with TemporaryDirectory(prefix='biorag-coste-ruta-') as name:
        for family in FAMILIES:
            report = await episode(Path(name) / family[0], family)
            print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    anyio.run(main)
