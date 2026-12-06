"""MCP smoke for reformulation: consume a keyword from a visible neighbor."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

from evaluar_qa_intuicion_asociaciones_e1 import MCPProcess, build_fixture, copy_sqlite

ROOT = 'qa_mapa_faro_umbrelia'
CLUE = 'qa_cuaderno_mapa_umbrelia'
TARGET = 'qa_registro_nacarita'
EVIDENCE = 'La tapa se abre con una llave triangular.'
QUESTION = '¿Qué registro explica cómo abrir el cofre del faro Umbrelia?'
ARGS = dict(query=QUESTION, sustantivos_clave='cofre,faro,umbrelia', limite=1, context_window=0)
FIXTURE = dict(episode_id='reformulacion', ruta_2_saltos=None, aristas_gold=[(ROOT, CLUE)], nodos=[
    dict(concepto=ROOT, contenido='Mapa del faro Umbrelia. El mapa señala dónde está el cofre, pero no explica cómo abrirlo.', sustantivos_clave='mapa,faro,umbrelia,cofre'),
    dict(concepto=CLUE, contenido='Cuaderno del mapa del faro Umbrelia. Término de consulta: nacarita.', sustantivos_clave='cuaderno,mapa,faro'),
    dict(concepto=TARGET, contenido='Registro de conservación nacarita. ' + EVIDENCE, sustantivos_clave='registro,conservación,nacarita'),
])


def por_intencion(query, neighbors, *, variantes=False):
    """Transparent baseline: prefer visible scope labels matching the question."""
    scopes = ((r'\b(abr[ei]\w*)\b', 'apertura'), (r'\bfabric\w+\b', 'fabricación'))
    if variantes:
        scopes += ((r'\blevantar la tapa\b', 'apertura'),
                   (r'\b(?:en qu[eé]|de qu[eé]) taller\b', 'fabricación'))
    scope = next((label for pattern, label in scopes if re.search(pattern, query.lower())), None)
    if not scope:
        return neighbors
    return sorted(neighbors, key=lambda n: not re.search(
        rf'\b{scope}\b', n.get('resumen', '').lower()))


def termino_seguimiento(neighbor, *, natural=False):
    summary = neighbor.get('resumen', '')
    if callable(natural):
        return natural(summary)
    if natural == 'referencia':
        # Shadow-only: recognize explicit named document references, not arbitrary tails.
        match = re.search(r'\b(?:expediente|memorando|acta|ficha|registro) '
                          r'(?:(?:se archivó como|denominado|titulado) )?([^\W\d_]{5,})[.!?]\s*$',
                          summary, flags=re.IGNORECASE)
        return match[1].lower() if match else None
    if natural:
        # Baseline intentionally simple: last long word of the visible summary.
        words = re.findall(r'[^\W\d_]{5,}', summary)
        return words[-1].lower() if words else None
    match = re.search(r'Término de consulta: (\w+)', summary)
    return match[1] if match else None


async def trial(mcp, args=ARGS, target=TARGET, evidence=EVIDENCE, *, elegir=False, pista_oraculo=None, variantes=False, raiz=ROOT, traza_detallada=False, natural=False, overflow=None):
    _, first = await mcp.call('recordar', dict(args, asociados=True))
    hits = first.get('resultados', [])
    if len(hits) != 1 or hits[0]['concepto'] != raiz or evidence in hits[0].get('contenido', ''):
        raise RuntimeError('La consulta inicial no aísla la raíz sin evidencia')
    calls = 1
    neighbors = hits[0].get('asociaciones_enriquecidas', [])
    recorrido = dict(raiz=hits[0]['concepto'], vecinos=[n['concepto'] for n in neighbors], consultas_extra=[])
    if traza_detallada:
        recorrido["seguimientos"] = []
    if elegir:
        neighbors = por_intencion(args['query'], neighbors, variantes=variantes)
    if pista_oraculo is not None:
        # Diagnostic upper bound: may move a visible gold clue, never inject it.
        neighbors = sorted(neighbors, key=lambda n: n['concepto'] != pista_oraculo)
    def resolve(neighbor):
        return termino_seguimiento(neighbor, natural=natural)

    planned = [(n, resolve(n)) for n in neighbors]
    if overflow is not None:
        from qa_pista_adicional import reserve_followups

        extra = tuple(overflow)
        terms = reserve_followups(args['query'], neighbors, extra, resolve)
        by_term = {}
        for neighbor, term in planned + [(n, resolve(n)) for n in extra]:
            if term:
                by_term.setdefault(term.casefold(), neighbor)
        planned = [(by_term[t.casefold()], t) for t in terms]
    for pos, (neighbor, keyword) in enumerate(planned, 1):
        if not keyword or calls >= 3:
            continue
        recorrido['consultas_extra'].append(keyword)
        _, result = await mcp.call('recordar', dict(query=keyword, sustantivos_clave=keyword,
                                                    completo=True, asociados=False, limite=3, context_window=0))
        calls += 1
        returned = result.get('resultados', [])
        verified = any(n['concepto'] == target and evidence in n.get('contenido', '') for n in returned)
        if traza_detallada:
            recorrido['seguimientos'].append(dict(pista=neighbor['concepto'], consulta=keyword,
                devueltos=[n['concepto'] for n in returned], fuente_verificada=target if verified else None))
        if verified:
            return dict(verificado=True, llamadas=calls, posicion_pista=pos, **recorrido)
    return dict(verificado=False, llamadas=calls, posicion_pista=None, **recorrido)


async def main(competing=False, dos_intenciones=False, selector=False, techo=False, pistas_naturales=False, parafrasis=False, variantes=False, transferencia=False):
    apertura = dict(ARGS, query='¿Qué hay que hacer para levantar la tapa del cofre del faro Umbrelia?') if parafrasis else ARGS
    fabricacion = dict(ARGS, query=('¿En qué taller hicieron el cofre del faro Umbrelia?' if parafrasis
                                    else '¿Dónde fabricaron el cofre del faro Umbrelia?'))
    if transferencia:
        apertura = dict(ARGS, query='¿Cómo se destraba el cofre del faro Umbrelia?')
        fabricacion = dict(ARGS, query='¿De qué lugar salió el cofre del faro Umbrelia?')
    prior = os.environ.pop('BIORAG_CANAL2_MODO', None)
    try:
        with tempfile.TemporaryDirectory(prefix='qa-pista-c2-') as directory:
            temp = Path(directory)
            fixture = temp / 'fixture.db'
            episode = {**FIXTURE, 'nodos': list(FIXTURE['nodos'])}
            decoys = [(f'qa_alternativa_{i}_umbrelia', word) for i, word in enumerate(
                ('brumelia', 'coralita', 'velarita', 'marmolina', 'luminaria', 'salinita'))]
            if pistas_naturales:
                # Four neighbors fit in the visible pool: isolate selection from truncation.
                decoys = decoys[:3]
            if competing:
                episode['nodos'].extend(dict(concepto=key, contenido=(
                    f'Nota  de archivo del faro Umbrelia. Término de consulta: {word}.'),
                    sustantivos_clave=f'archivo,nota,{word}') for key, word in decoys)
            evidence2 = 'El cofre se fabricó en el taller de Orzalia.'
            target2 = 'qa_registro_coralita'
            if dos_intenciones:
                episode['nodos'].append(dict(concepto=target2, contenido='Registro coralita. ' + evidence2,
                                            sustantivos_clave='registro,coralita,taller'))
            if pistas_naturales:
                scopes = {CLUE: 'El índice describe el mecanismo de apertura.',
                          decoys[1][0]: 'El índice describe el lugar de fabricación.'}
                episode['nodos'] = [dict(n, contenido=scopes[n['concepto']] + ' ' + n['contenido'])
                                     if n['concepto'] in scopes else n for n in episode['nodos']]
            elif selector:
                labels = {CLUE: 'apertura', decoys[1][0]: 'fabricación'}
                episode['nodos'] = [dict(n, contenido=n['contenido'] + ' Índice: ' + labels[n['concepto']] + '.')
                                     if n['concepto'] in labels else n for n in episode['nodos']]
            await build_fixture(fixture, temp, [episode])
            if competing:
                # Controlled incident pool: keep other fixture edges untouched.
                with sqlite3.connect(fixture) as conn:
                    conn.execute('DELETE FROM sinapsis WHERE origen=? OR destino=?', (ROOT, ROOT))
                    conn.executemany("INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?, ?, ?, 'co_semantica')",
                                     [(ROOT, key, .81) for key, _ in decoys] + [(ROOT, CLUE, .8)])
            report = {}
            for mode in ('historico', 'manual_estable', 'ancla_c3', 'predeterminado'):
                if mode == 'predeterminado':
                    os.environ.pop('BIORAG_CANAL2_MODO', None)
                else:
                    os.environ['BIORAG_CANAL2_MODO'] = mode
                db = temp / (mode + '.db')
                copy_sqlite(fixture, db)
                async with MCPProcess(db, temp) as mcp:
                    report[mode] = await trial(mcp, apertura)
                    if dos_intenciones:
                        report[mode] = {'apertura': report[mode], 'fabricacion': await trial(
                            mcp, fabricacion,
                            target2, evidence2)}
                if (selector or techo) and mode == 'ancla_c3':
                    brazo = 'ancla_c3_techo' if techo else 'ancla_c3_selector'
                    db2 = temp / 'selector.db'
                    copy_sqlite(fixture, db2)
                    async with MCPProcess(db2, temp) as mcp:
                        report[brazo] = {'apertura': await trial(mcp, apertura, elegir=selector, variantes=variantes, pista_oraculo=CLUE if techo else None),
                            'fabricacion': await trial(mcp, fabricacion,
                                                       target2, evidence2, elegir=selector, variantes=variantes, pista_oraculo=decoys[1][0] if techo else None)}
                    for intent, row in report[brazo].items():
                        if row['vecinos'] != report['ancla_c3'][intent]['vecinos']:
                            raise RuntimeError('El selector no recibió los mismos vecinos')
            if report['predeterminado'] != report['ancla_c3']:
                raise RuntimeError('El modo predeterminado no coincide con C3 explícito')
            print(json.dumps(report, indent=2))
    finally:
        if prior is None:
            os.environ.pop('BIORAG_CANAL2_MODO', None)
        else:
            os.environ['BIORAG_CANAL2_MODO'] = prior


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--competencia', action='store_true')
    parser.add_argument('--dos-intenciones', action='store_true', help='Agrega una segunda pregunta y su evidencia')
    parser.add_argument('--selector', action='store_true', help='Compara selección local sobre los mismos cinco vecinos; añade etiquetas visibles')
    parser.add_argument('--techo-visible', action='store_true', help='Cota con etiquetas gold; no mide un agente')
    parser.add_argument('--pistas-naturales', action='store_true', help='Prueba selección por texto visible sin etiquetas gold en el selector')
    parser.add_argument('--parafrasis', action='store_true', help='Cambia solo las preguntas; conserva las pistas visibles')
    parser.add_argument('--variantes', action='store_true', help='Reglas exploratorias para paráfrasis conocidas')
    parser.add_argument('--transferencia', action='store_true', help='Paráfrasis nuevas sobre el mismo episodio, sin ajustar el selector')
    args = parser.parse_args()
    if args.transferencia and (not args.pistas_naturales or args.parafrasis):
        parser.error('--transferencia requiere --pistas-naturales y no combina con --parafrasis')
    if args.variantes and not args.pistas_naturales:
        parser.error('--variantes requiere --pistas-naturales')
    if args.parafrasis and not args.pistas_naturales:
        parser.error('--parafrasis requiere --pistas-naturales')
    selector = args.selector or args.pistas_naturales
    if selector and args.techo_visible:
        parser.error('--techo-visible conserva el corpus sin etiquetas; no combina con --selector')
    dos = args.dos_intenciones or selector or args.techo_visible
    asyncio.run(main(args.competencia or dos, dos, selector, args.techo_visible, args.pistas_naturales, args.parafrasis, args.variantes, args.transferencia))
