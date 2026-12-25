"""Open synthetic MCP replay of bounded reads within a declared closed corpus."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import anyio
from core.mcp_server.route_provisional import visible_concepts
from core.memory.route_target_stamp import read_active_original
from scripts.experimentos.ensayo_rutas_pistas import _seed, _session


FAMILIES = (("azahar", "guía de cedro", "guía de olmo", "volante"),
            ("grafito", "manual de jade", "manual de ópalo", "palanca"))


def connection(path):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)


def clone(source, target):
    with closing(connection(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


async def read(call, text, limit=None):
    args = {'query': text, 'sustantivos_clave': text.split()[0]}
    if limit is not None:
        args['limite'] = limit
    return await call('recordar', args)


def visible_text(payload):
    return {row['concepto']: row['contenido'] for row in payload['resultados']}


async def run_family(root, tag, a, b, clue):
    root.mkdir()
    seed = root / 'seed.db'
    source, contrast = f'bitácora {tag}', f'contraprueba {tag}'
    misses = (f'color {tag}', f'margen {tag}')
    anchor = f'índice {tag}'
    proof = f'Ensayo independiente: {a} usó {clue}.'
    rival_proof = f'Ensayo independiente: {b} no usó {clue}.'
    catalog = {a: 'Ficha del episodio confirmado.', b: 'Ficha del otro episodio.', source: proof,
               contrast: rival_proof, misses[0]: 'Preferencias de pantalla.',
               misses[1]: 'Preferencias de margen.', anchor: 'Tabla de capítulos.'}
    _seed(seed, [dict(id=k, contenido=v) for k, v in catalog.items()])
    async with _session(seed, False) as call:
        before = [await read(call, q, 1) for q in misses]
        after = await read(call, a)
        if any(a in visible_concepts(x) for x in before) or a not in visible_text(after):
            return dict(familia=tag, aprendizaje='no_elegible', originales=3)
        receipt = await call('feedback', dict(concepto=a, util=True, confirmar_ruta=True,
            intento_ruta=before[-1]['ruta_provisional']['referencia'],
            recuperacion_ruta=after['ruta_provisional']['referencia']))
        # Only retain source references actually received; do not infer from the seed.
        observed = visible_text(after)
        capture_calls = []
        for key in (source, contrast):
            if observed.get(key) != catalog[key]:
                observed.update(visible_text(await read(call, key)))
                capture_calls.append(key)
    saved = receipt.get('ruta', {}).get('estado') == 'guardada_en_observacion'
    if not saved or any(observed.get(key) != catalog[key] for key in (source, contrast)):
        return dict(familia=tag, aprendizaje='sin_respaldo', originales=3, captura=capture_calls)
    with closing(connection(seed)) as conn:
        stamps = {key: read_active_original(conn, key)[1] for key in (a, source, contrast)}
    report = []
    for case in ('empate', 'posible_ahorro', 'fuente_cambiada', 'competidor_nuevo'):
        template = root / f'{case}.db'
        clone(seed, template)
        marker = f'Control {tag}: fuente retirada.'
        newcomer = f'episodio nuevo {tag}'
        with closing(sqlite3.connect(template)) as con, con:
            if case == 'fuente_cambiada':
                changed = con.execute('UPDATE largo_plazo SET contenido=? WHERE concepto=?', (marker, source))
                assert changed.rowcount == 1
            if case == 'competidor_nuevo':
                con.execute("INSERT INTO largo_plazo(concepto,contenido,categoria,estado) VALUES (?,?,1,'activo')",
                            (newcomer, f'Ensayo independiente: {newcomer} también usó {clue}.'))
        preflight = None
        if case in ('fuente_cambiada', 'competidor_nuevo'):
            folder = root / (case + '-preflight'); folder.mkdir()
            copy = folder / 'copy.db'; clone(template, copy)
            key, text = (source, marker) if case == 'fuente_cambiada' else (newcomer, f'Ensayo independiente: {newcomer} también usó {clue}.')
            with closing(connection(copy)) as con:
                actual = read_active_original(con, key)
                assert actual and actual[0] == text and actual[1] != stamps.get(key)
            async with _session(copy, False) as call:
                reply = await read(call, key)
            preflight = visible_text(reply).get(key) == text
            if not preflight:
                report.append(dict(caso=case, error='preflight_no_confirmado', llamadas_preflight=1))
                continue
        arms = {}
        baseline = None
        for arm in ('normal', 'referencias_sombra'):
            folder = root / f'{case}-{arm}';folder.mkdir();copy = folder / 'copy.db';clone(template, copy)
            # Compare the exact logical state, independently of SQLite page layout.
            with closing(connection(copy)) as con:
                state = tuple(con.iterdump())
            if baseline is None: baseline = state
            else: assert state == baseline
            if case == 'fuente_cambiada':
                with closing(connection(copy)) as con:
                    assert read_active_original(con, source)[0] == marker
            if case == 'competidor_nuevo':
                with closing(connection(copy)) as con:
                    assert read_active_original(con, newcomer) is not None
            first_query = source if case == 'empate' else anchor
            evidence = {}; calls = []; checks = []; point_rows = 0; scope_rows = 0; scope_checks = 0; outcome = None
            def enough():
                return (a in evidence and evidence.get(source) == proof and evidence.get(contrast) == rival_proof
                        and case != 'competidor_nuevo')
            async with _session(copy, False) as call:
                first = await read(call, first_query, None if case == 'empate' else 1); calls.append(first_query)
                ordinary = {k:v for k,v in first.items() if k != 'ruta_provisional'}
                if arm == 'normal': initial = ordinary
                else: assert ordinary == initial
                evidence.update(visible_text(first))
                if (arm == 'referencias_sombra' or evidence.get(source) == proof) and not enough():
                    with closing(connection(copy)) as con:
                        con.execute('BEGIN')
                        # This full scan is deliberately restricted to the tiny closed fixture.
                        scope = {r[0] for r in con.execute("SELECT concepto FROM largo_plazo WHERE estado='activo'")}
                        scope_rows += len(scope); scope_checks += 1
                        if scope == set(catalog):
                            for key in (a, source, contrast):
                                if key in evidence and arm == 'normal':
                                    continue
                                row = read_active_original(con, key); point_rows += int(row is not None)
                                if row is None or (arm == 'referencias_sombra' and row[1] != stamps[key]):
                                    checks.append('sello_distinto_o_ausente'); break
                                evidence[key] = row[0]
                                checks.append('lectura_puntual')
                        else:
                            checks.append('ambito_distinto')
                    if enough():
                        outcome = 'correcta_lectura'
                if outcome is None and not enough():
                    for q in (source, contrast, a):
                        if enough(): break
                        if q in evidence: continue
                        evidence.update(visible_text(await read(call, q))); calls.append(q)
            if outcome is None:
                outcome = 'correcta_ordinaria' if enough() else 'abstencion'
            arms[arm] = dict(resultado=outcome, recordar=calls, lecturas_puntuales=checks.count('lectura_puntual') + checks.count('sello_distinto_o_ausente'),
                             filas_puntuales=point_rows, consultas_ambito=scope_checks, filas_ambito=scope_rows, controles=checks)
        report.append(dict(caso=case, mutacion_mcp_verificada=preflight, llamadas_preflight=int(preflight is not None), brazos=arms))
    return dict(familia=tag, aprendizaje='guardada', originales=3, captura=capture_calls, feedback=1, resultados=report)


async def main():
    with TemporaryDirectory(prefix='biorag-lector-sombra-') as temp:
        for tag, a, b, clue in FAMILIES:
            try:
                result = await run_family(Path(temp) / tag, tag, a, b, clue)
            except Exception as error:
                result = dict(familia=tag, error=type(error).__name__, detalle=str(error))
            print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    anyio.run(main)
