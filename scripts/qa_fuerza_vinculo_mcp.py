"""Paired exploratory pilot: actual co-occurrence birth, frozen C3, real MCP."""
import argparse
import hashlib
import asyncio
import json
import os
import re
from collections import Counter
from pathlib import Path
import sqlite3
import tempfile
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch

from qa_transferencia_pistas_c2 import MCPProcess, build_fixture, copy_sqlite, trial
from qa_pista_reformulacion_c2 import termino_seguimiento
from core.memory.anchor_c2 import rank
from core.memory.synapses import obtener_asociaciones_enriquecidas
from core.memory.consolidation import _auto_generar_co_ocurrencia
from core.neurona_asociativa import Juez, construir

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


def birth(path, route, active, nodes, message=None):
    root, clue = (n[0] for n in nodes[:2])
    with sqlite3.connect(path) as db:
        before = graph(db)
        if route == 'comunicaciones':
            db.execute('DELETE FROM comunicaciones')
            db.execute("INSERT INTO comunicaciones(origen,contenido,timestamp) VALUES ('qa',?,1)",
                       (message or 'compuerta hidráulica estación Neravia',))
        cursor = db.cursor()
        start = perf_counter_ns()
        with patch.dict(os.environ, {'BIORAG_NEURONA_ASOCIATIVA': str(int(active))}):
            _auto_generar_co_ocurrencia(SimpleNamespace(cursor=cursor, conn=db),
                                       [n[:2] for n in nodes[:2 if route == 'sesion' else 1]])
        elapsed = (perf_counter_ns() - start) / 1e6
        after = graph(db)
        expected = (root, clue, 'co_ocurrencia')
        if after.keys() - before.keys() != {expected} or any(after.get(k) != w for k,w in before.items()):
            raise RuntimeError(f'Grafo no pareado en {route}: nuevos={after.keys() - before.keys()}')
        weight = after[expected]
        historical = .5 if route == 'sesion' else .4
        if (not active and weight != historical) or (active and not historical <= weight <= .9):
            raise RuntimeError(f'Peso inesperado en {route}: {weight}')
        judge = Juez.desde_artefacto(cursor, root)
        return dict(origen=root, destino=clue, tipo=expected[2], peso=weight, ms_nacimiento=elapsed,
                    agujas=judge.agujas(clue) if judge else None,
                    elegible=weight >= .5, tope=weight == .9)


def visible_c3(path, roots, *, detalles=False):
    """Use the frozen renderer on the existing arm, with SQLite writes disabled."""
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
        cursor = db.cursor()
        store = SimpleNamespace(cursor=cursor, conn=db)
        result = obtener_asociaciones_enriquecidas(store, roots, estable_por_raiz=True,
            _ordenar=lambda root, pool: rank(cursor, root, pool))
        return result if detalles else {root: [n['concepto'] for n in result[root]] for root in roots}


def shadow_choice(old, new):
    if not old or old.keys() != new.keys():
        raise ValueError('Se requieren ambos extremos en los dos brazos')
    exits = {root: [n for n in old[root] if n not in new[root]] for root in old}
    return ('historico' if any(exits.values()) else 'neuronal'), exits


def document_policy(fixture):
    """Shadow-only resolver: unique document titles, without using the expected source."""
    docs = r'expediente|memorando|acta|ficha|registro|informe'
    word = r'([^\W\d_]{5,})'
    heading = re.compile(rf'^\s*(?:{docs}) {word}\.', re.IGNORECASE)
    mention = re.compile(rf'\b(?:{docs}|bajo el nombre) '
                         rf'(?:(?:se archivó como|denominado|titulado) )?{word}', re.IGNORECASE)
    with sqlite3.connect(fixture.as_uri() + '?mode=ro', uri=True) as db:
        titles = Counter(match[1].casefold() for (text,) in db.execute(
            "SELECT contenido FROM largo_plazo WHERE estado='activo'")
            if (match := heading.search(text or '')))

    def resolve(summary):
        matches = {m[1].casefold() for m in mention.finditer(summary) if titles[m[1].casefold()] == 1}
        return next(iter(matches)) if len(matches) == 1 else None

    return resolve


def actionable(pool, *, natural=False):
    return [(n['concepto'], term) for n in pool
            if (term := termino_seguimiento(n, natural=natural))][:2]


async def incremental(fixture, temp, route, nodes, case, args, evidence, natural):
    """Speculate only on disposable copies, carrying the chosen state forward."""
    root, clue, source = (n[0] for n in nodes[:3])
    steps = [dict(destino=clue, message=case.get('message'))] + case.get('nacimientos_extra', [])
    roots = list(dict.fromkeys([root] + [step['destino'] for step in steps]))
    by_name = {n[0]: n for n in nodes}
    chosen = fixture
    history = []
    for index, step in enumerate(steps):
        started = perf_counter_ns()
        candidates, edges, pools = {}, {}, {}
        for active, name in [(False, 'historico'), (True, 'neuronal')]:
            path = temp / f'{route}-incr-{index}-{name}.db'
            copy_sqlite(chosen, path)
            candidates[name] = path
            edges[name] = birth(path, route, active, [nodes[0], by_name[step['destino']]], step['message'])
            pools[name] = visible_c3(path, roots, detalles=True)
        old, new = (pools[key] for key in ('historico', 'neuronal'))
        members = lambda data: {k: [n['concepto'] for n in v] for k,v in data.items()}
        _, exits = shadow_choice(members(old), members(new))
        prefix_losses = {k: [hit for hit in actionable(old[k], natural=natural) if hit not in actionable(new[k], natural=natural)] for k in roots}
        selected = 'historico' if any(exits.values()) or any(prefix_losses.values()) else 'neuronal'
        chosen = candidates[selected]
        history.append(dict(brazo=selected, peso=edges[selected]['peso'], propuestas=edges,
            salidas_evitadas=exits, seguimientos_fuera_de_presupuesto=prefix_losses,
            ms_simulacion_copias=(perf_counter_ns() - started) / 1e6))
    final = visible_c3(chosen, roots, detalles=True)[root]
    async with MCPProcess(chosen, temp) as mcp:
        trace = await trial(mcp, args, source, evidence, raiz=root, traza_detallada=True, natural=natural)
    plan = actionable(final, natural=natural)
    followed = [(hit['pista'], hit['consulta']) for hit in trace['seguimientos']]
    if ([n['concepto'] for n in final] != trace['vecinos'] or followed != plan[:len(followed)]
            or (not trace['verificado'] and followed != plan)):
        raise RuntimeError('El plan de seguimiento no coincide con MCP')
    return dict(pasos=history, recorrido=trace)


async def pilot(case=None, *, sombra=False, enlace_a_enlace=False):
    case = case or {}
    nodes = case.get('nodes', NODES + DECOYS)
    root, clue, source = (n[0] for n in nodes[:3])
    gold = case.get('gold', clue)
    evidence = case.get('evidence', EVIDENCE)
    args = ARGS | case.get('args', {})
    competitors = case.get('competidores', [(n[0], 'co_semantica') for n in DECOYS])
    with tempfile.TemporaryDirectory(prefix='qa-fuerza-mcp-') as directory:
        temp = Path(directory)
        fixture = temp / 'fixture.db'
        with patch.dict(os.environ, {'BIORAG_CANAL2_MODO': 'ancla_c3', 'BIORAG_NEURONA_ASOCIATIVA': '0'}):
            await build_fixture(fixture, temp, [dict(episode_id=k, ruta_2_saltos=None, aristas_gold=[],
                nodos=[dict(concepto=k, contenido=t, sustantivos_clave=s)]) for k,t,s in nodes])
            with sqlite3.connect(fixture) as db:
                db.execute('DELETE FROM comunicaciones')
                db.execute('DELETE FROM sinapsis')
                db.executemany("INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?, ?, .65, ?)",
                               [(root, neighbor, kind) for neighbor, kind in competitors])
                if construir(db.cursor()) is None:
                    raise RuntimeError('Falta artefacto neuronal')
            natural = case.get("natural", False)
            catalog_ms = None
            if natural == "documentos":
                started = perf_counter_ns()
                natural = document_policy(fixture)
                catalog_ms = (perf_counter_ns() - started) / 1e6
            report = {}
            for route in case.get('routes', ('sesion', 'comunicaciones')):
                arms = {}
                pools = {}
                extra = case.get("nacimientos_extra", [])
                roots = list(dict.fromkeys([root, clue] + [step["destino"] for step in extra]))
                for active, name in [(False, 'historico'), (True, 'neuronal')]:
                    path = temp / f'{route}-{name}.db'
                    copy_sqlite(fixture, path)
                    edge = birth(path, route, active, nodes, case.get("message"))
                    sequence = [edge]
                    by_name = {n[0]: n for n in nodes}
                    for step in extra:
                        sequence.append(birth(path, route, active, [nodes[0], by_name[step['destino']]], step['message']))
                    if sombra:
                        started = perf_counter_ns()
                        pools[name] = visible_c3(path, roots)
                        render_ms = (perf_counter_ns() - started) / 1e6

                    async with MCPProcess(path, temp) as mcp:
                        trace = await trial(mcp, args, source, evidence, raiz=root, traza_detallada=True, natural=natural)
                    if sombra and pools[name][root] != trace['vecinos']:
                        raise RuntimeError(f'C3 local y MCP discrepan en {route}/{name}')
                    edge['visible'] = clue in trace['vecinos']
                    arms[name] = dict(nacimiento=edge, recorrido=trace)
                    if extra:
                        arms[name]['secuencia'] = sequence
                    if sombra:
                        arms[name]['ms_render_sombra'] = render_ms
                old, new = (arms[n]['recorrido'] for n in ('historico', 'neuronal'))
                report[route] = dict(**arms, fuente_esperada=source, evidencia_esperada=evidence, pista_gold=gold,
                    rank_gold=[r['vecinos'].index(gold) + 1 if gold in r['vecinos'] else None for r in (old, new)], entradas=[n for n in new['vecinos'] if n not in old['vecinos']],
                    salidas=[n for n in old['vecinos'] if n not in new['vecinos']],
                    perdida_top5_protegida=gold in old['vecinos'] and gold not in new['vecinos'],
                    delta_llamadas=new['llamadas'] - old['llamadas'])
                if catalog_ms is not None:
                    report[route]['ms_catalogo_fixture'] = catalog_ms
                if sombra:
                    selected, exits = shadow_choice(pools['historico'], pools['neuronal'])
                    chosen = arms[selected]['recorrido']
                    report[route]['sombra'] = dict(brazo=selected, top5_por_extremo=pools,
                        salidas_evitadas=exits, peso=arms[selected]['nacimiento']['peso'],
                        fuente_recuperada=chosen['verificado'], llamadas=chosen['llamadas'],
                        puesto_gold=chosen['vecinos'].index(gold) + 1 if gold in chosen['vecinos'] else None)
                if enlace_a_enlace:
                    report[route]['enlace_a_enlace'] = await incremental(fixture, temp, route, nodes, case, args, evidence, natural)
            return report


async def frozen(path, *, sombra=False, enlace_a_enlace=False):
    raw = path.read_bytes()
    cases = json.loads(raw)
    return dict(sha256=hashlib.sha256(raw).hexdigest(), casos={key: await pilot(case, sombra=sombra, enlace_a_enlace=enlace_a_enlace) for key, case in cases.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', type=Path, help='Guardar trazas en este archivo')
    parser.add_argument('--fixture', type=Path)
    parser.add_argument('--sombra', action='store_true')
    parser.add_argument('--enlace-a-enlace', action='store_true')
    args = parser.parse_args()
    text = json.dumps(asyncio.run(frozen(args.fixture, sombra=args.sombra, enlace_a_enlace=args.enlace_a_enlace) if args.fixture else pilot(sombra=args.sombra, enlace_a_enlace=args.enlace_a_enlace)), ensure_ascii=False, indent=2)
    if args.json:
        args.json.write_text(text + '\n', encoding='utf-8')
    print(text)
