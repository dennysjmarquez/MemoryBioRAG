"""Open synthetic foreground replay; MCP searches, simulated offer policy."""
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import anyio

from scripts.experimentos.ensayo_rutas_pistas import _args, _seed, _session
from core.mcp_server.route_provisional import visible_concepts

TARGET = 'generación autónoma de hojas'
SOURCE = TARGET + ' verificación independiente'
RIVAL = 'reintento manual de informes'
DETAIL = 'evitó reiniciar el trabajo al cortarse la conexión'
OTHER = 'solo cambió el formato de las páginas'
FIRST = dict(query='pieza brumosa', sustantivos_clave='pieza')
HISTORICAL = dict(query=TARGET, sustantivos_clave='planificación')
DIRECT = dict(query='hojas autónoma', sustantivos_clave='hojas')
NORMAL = dict(query='verificación independiente', sustantivos_clave='verificación')
ARMS = ('normal', 'directo', 'salto', 'aclaracion')


def synthetic_memories(source_target, source_detail):
    rows = [(TARGET, 'El turno de mantenimiento registró una forma de exportar hojas.'),
            (RIVAL, 'El turno de mantenimiento registró otra forma de exportar informes.'),
            ('cristal nebuloso inusual', 'Pantalla de ajustes, sin relación con la exportación.')]
    if source_target:
        rows.append((SOURCE, f'Prueba independiente: «{source_target}» {source_detail}.'))
    return [dict(id=key, contenido=value) for key, value in rows]


async def trial(root, name, source_target, source_detail, ask_detail):
    root.mkdir()
    seed = root / 'seed.db'
    _seed(seed, synthetic_memories(source_target, source_detail))
    async with _session(seed, False) as call:
        miss = await call('recordar', _args(dict(query='cristal nebuloso inusual', sustantivos_clave='cristal')))
        hit = await call('recordar', _args(HISTORICAL))
        if TARGET in visible_concepts(miss) or TARGET not in {r['concepto'] for r in hit.get('resultados', [])}:
            raise ValueError('learning not eligible')
        feedback = await call('feedback', dict(concepto=TARGET, util=True, confirmar_ruta=True,
                              intento_ruta=miss['ruta_provisional']['referencia'],
                              recuperacion_ruta=hit['ruta_provisional']['referencia']))
        if feedback.get('ruta', {}).get('estado') != 'guardada_en_observacion':
            raise ValueError('route not saved')

    # Assert every copy before starting any evaluation child.
    fingerprint = hashlib.sha256(seed.read_bytes()).digest()
    copies = {}
    for arm in ARMS:
        folder = root / arm
        folder.mkdir()
        copies[arm] = folder / 'case.db'
        shutil.copyfile(seed, copies[arm])
        if hashlib.sha256(copies[arm].read_bytes()).digest() != fingerprint:
            raise ValueError('copy mismatch')

    report, initial = {}, None
    for arm in ARMS:
        calls, evidence, offer = [], None, None
        async with _session(copies[arm], False) as call:
            for step, args in [('inicial', FIRST)] + (
                [('lectura_directa', DIRECT)] if arm == 'directo' else
                [('consulta_historica', HISTORICAL)] if arm == 'salto' else []
            ) + [('continuacion_ordinaria', NORMAL)]:
                payload = await call('recordar', _args(args))
                rows = [(row['concepto'], row.get('contenido')) for row in payload.get('resultados', [])]
                calls.append({'paso': step, 'resultados': rows})
                if step == 'inicial':
                    ordinary = {key: value for key, value in payload.items() if key != 'ruta_provisional'}
                    if initial is None:
                        initial = ordinary
                    elif initial != ordinary:
                        raise ValueError('ordinary payload divergence')
                # Same scripted assessor for every arm. No credit for a route offer.
                for key, text in rows:
                    for candidate in (TARGET, RIVAL):
                        if key == SOURCE and ask_detail and text == f'Prueba independiente: «{candidate}» {DETAIL}.':
                            offer, evidence = candidate, text
                if offer:
                    break
        report[arm] = dict(oferta_simulada=offer, evidencia_mcp=evidence, llamadas=calls, preguntas=0)
    return dict(caso=name, copias_identicas=True, solicitud=DETAIL if ask_detail else 'lo de aquel turno', brazos=report)


async def main():
    with TemporaryDirectory(prefix='biorag-salto-mcp-') as directory:
        for name, source_target, source_detail, ask_detail in (
            ('fuente_apoya_ruta', TARGET, DETAIL, True), ('fuente_apoya_competidor', RIVAL, DETAIL, True),
            ('fuente_no_verifica', TARGET, OTHER, True), ('pregunta_indeterminada', TARGET, DETAIL, False),
        ):
            try:
                report = await trial(Path(directory) / name, name, source_target, source_detail, ask_detail)
            except Exception as error:
                report = dict(caso=name, error=type(error).__name__, detalle=str(error))
            print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    anyio.run(main)
