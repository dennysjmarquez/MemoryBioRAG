"""Single orchestrated run of the frozen mixed-source retrieval benchmark."""
import argparse
import asyncio
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import tempfile
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from qa_torneo_memoria import MCPProcess, build_fixture, copy_sqlite, lexical, REF
from qa_seguimiento_fuente import matches
from core.memory.anchor_c2 import rank
from core.memory.synapses import obtener_asociaciones_enriquecidas

FIXTURE = Path(__file__).resolve().parent / 'fixtures/torneo_ampliado/corpus.json'
MANUAL = {'manual', 'manual_v7'}


def tokens(s):
    return re.findall(r'[^\W\d_]{3,}', s.casefold())


def dense(docs, dimensions):
    counts = [Counter(tokens(t)) for _, t, _ in docs]
    vocab = sorted(set().union(*counts))
    idf = np.array([np.log((1+len(docs))/(1+sum(w in c for c in counts)))+1 for w in vocab])
    matrix = np.array([[c[w] for w in vocab] for c in counts]) * idf
    _, _, vt = np.linalg.svd(matrix, full_matrices=False)
    basis = vt[:dimensions].T
    vectors = matrix @ basis
    vectors /= np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)

    def search(query, _):
        count = Counter(tokens(query))
        q = (np.array([count[w] for w in vocab])*idf) @ basis
        scores = vectors @ q / max(np.linalg.norm(q), 1e-12)
        i = int(np.argmax(scores))
        return [dict(concepto=docs[i][0], contenido=docs[i][1])] if scores[i] > 0 else []

    return search


def render(store, root, rng=None, *, audit=False):
    exposed = {}

    def order(key, pool):
        if rng is None:
            indices = rank(store.cursor, key, pool)
        else:
            manual = [i for i,p in enumerate(pool) if p['tipo_sinapsis'] in MANUAL]
            rest = [i for i in range(len(pool)) if i not in manual]
            indices = manual + rng.sample(rest, len(rest))
        if audit:
            exposed.update(pool=[dict(concepto=p['concepto'], tipo=p['tipo_sinapsis']) for p in pool],
                           orden=[pool[i]['concepto'] for i in indices])
        return indices

    rows = obtener_asociaciones_enriquecidas(store, [root], estable_por_raiz=True, _ordenar=order)[root]
    return rows, exposed


def draft(case, retrieved, *, gate=None):
    question = set(tokens(case['query']))
    candidates = []
    for step, q, row in retrieved:
        text = row.get('contenido', '')
        # Strip a synthetic heading when quoting the real document body.
        heading = re.match(r'^Expediente ([^\W\d_]{5,})\.\s*', text, flags=re.I)
        if step and heading and heading[1].casefold() == q.casefold():
            body = text[heading.end():]
            quote = gate(case['query'], body) if gate else body
            if quote:
                candidates.append((100, row['concepto'], quote))
        elif not step:
            for sentence in re.split(r'(?<=[.!?])\s+', text):
                overlap = len(question & set(tokens(sentence)))
                if overlap >= 3:
                    candidates.append((overlap, row['concepto'], sentence))
    if not candidates:
        return dict(texto='No encontré evidencia suficiente.', cita=None, fragmento=None)
    _, key, quote = max(candidates, key=lambda c: c[0])
    return dict(texto=f'Según {key}: «{quote}»', cita=key, fragmento=quote)


async def route(search, case, budget, *, plan=None, gate=None):
    queue = [(case['query'], case['keywords'])]
    seen = {case['query'].casefold()}
    retrieved, steps = [], []
    for i,(q, keywords) in enumerate(queue):
        if i >= budget:
            break
        started = perf_counter_ns()
        rows, meta = await search(q, keywords, i == 0)
        retrieved.extend((i,q,r) for r in rows)
        neighbors = [p for r in rows for p in r.get('asociaciones_enriquecidas', [])]
        steps.append(dict(query=q, nodos=[r['concepto'] for r in rows],
            pistas=[(p['concepto'],p['tipo_sinapsis']) for p in neighbors], meta=meta,
            ms=(perf_counter_ns()-started)/1e6))
        if plan is not None:
            if i == 0:
                queue.extend((word, word) for word in plan(rows, case['query']))
            continue
        for text in [p['resumen'] for p in neighbors] + [r.get('contenido', '') for r in rows]:
            for match in REF.finditer(text):
                word = match[1].casefold()
                if word not in seen:
                    seen.add(word)
                    queue.append((word,word))
    answer = draft(case, retrieved, gate=gate)
    gold, fragment = case['fuente'], case['fragmento']
    success = any(r['concepto'] == gold and fragment in r.get('contenido','')
                  for _,_,r in retrieved) if gold else None
    supported = bool(gold and answer['cita'] == gold and fragment in answer['fragmento'])
    return dict(fuente=success, respaldada=supported, falso_respaldo=bool(answer['cita'] and not supported),
                abstencion=answer['cita'] is None, respuesta=answer, llamadas=len(steps), pasos=steps)


def intervals(runs, cases, config):
    positive = [c['id'] for c in cases if c['fuente']]
    comparisons = [('c3', 'sin_canal2'), ('c3','azar'), ('c3','bm25'), ('c3','denso')]
    rng = np.random.default_rng(config['bootstrap_semilla'])
    samples = rng.integers(len(positive), size=(config['bootstrap_n'],len(positive)))
    result = {}
    for a,b in comparisons:
        values = np.array([np.mean([int(r[a][k]['fuente'])-int(r[b][k]['fuente']) for r in runs]) for k in positive])
        result[f'{a}-{b}'] = dict(delta=float(values.mean()), ic95=np.quantile(values[samples].mean(axis=1), [.025,.975]).tolist())
    return result


async def main(*, auditar_gzip=False, pista_opcional=False, pertinencia=False):
    raw = FIXTURE.read_bytes()
    conf = json.loads(raw)
    docs, cases = conf['documentos'], conf['casos']
    out = []
    with tempfile.TemporaryDirectory(prefix='qa-torneo-ampliado-') as folder, patch.dict(os.environ, {'BIORAG_CANAL2_MODO':'ancla_c3'}):
        root = Path(folder)
        base = root/'base.db'
        started = perf_counter_ns()
        # Initialize a disposable real schema, then load the frozen corpus exactly.
        # Using learn/consolidate refused some clustered distractors during setup.
        await build_fixture(base, root, [dict(episode_id='bootstrap_schema', ruta_2_saltos=None, aristas_gold=[],
            nodos=[dict(concepto='qa_bootstrap_schema', contenido='Temporary schema bootstrap only.',
                        sustantivos_clave='temporary,schema,bootstrap')])])
        with sqlite3.connect(base) as db:
            db.execute('DELETE FROM largo_plazo')
            db.execute('DELETE FROM sinapsis')
            db.executemany("""INSERT INTO largo_plazo(concepto,categoria,contenido,peso_sinaptico,
                estado,asociaciones,ultimo_acceso,sinonimos,creado_en,sustantivos_clave,sustantivos_clave_exactos)
                VALUES (?,'General',?,1,'activo','',1793059200,'',1793059200,?,?)""",
                [(key,text,kw,kw) for key,text,kw in docs])
            actual = db.execute("SELECT count(*) FROM largo_plazo WHERE estado='activo'").fetchone()[0]
            if actual != len(docs):
                raise RuntimeError('El corpus activo no coincide con el manifiesto')
            db.executemany('INSERT INTO sinapsis(origen,destino,peso,tipo) VALUES (?,?,?,?)',conf['aristas'])
        if pista_opcional:
            from qa_pista_adicional import reserve_followups

            def resolve(node):
                terms = {m[1].casefold() for m in REF.finditer(node['resumen'])}
                return next(iter(terms)) if len(terms) == 1 else None

            if pertinencia:
                from qa_pertinencia import relevant_fragment

            results = {}
            for enabled in (False, True):
                label = 'opcional' if enabled else 'control'
                results[label] = {}
                for case in cases:
                    path = root / f"{label}-{case['id']}.db"
                    copy_sqlite(base, path)
                    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
                        cursor = db.cursor()
                        async with MCPProcess(path, root) as mcp:
                            async def search(q, keywords, first):
                                _, result = await mcp.call('recordar', dict(query=q,
                                    sustantivos_clave=keywords, completo=True, context_window=0,
                                    asociados=first, limite=1 if first else 3))
                                return result['resultados'], None

                            def plan(rows, query):
                                if not rows:
                                    return []
                                primary = rows[0]
                                top = primary.get('asociaciones_enriquecidas', [])
                                extra = []
                                if enabled and len(top) == 5:
                                    key = primary['concepto']
                                    pool = obtener_asociaciones_enriquecidas(
                                        SimpleNamespace(cursor=cursor, conn=db), [key],
                                        top_vecinos=7, estable_por_raiz=True,
                                        _ordenar=lambda r, p: rank(cursor, r, p))[key]
                                    if [n['concepto'] for n in pool[:5]] != [n['concepto'] for n in top]:
                                        raise RuntimeError('El top-5 local no coincide con MCP')
                                    extra = pool[5:]
                                visible = top + [dict(concepto=primary['concepto'], resumen=primary['contenido'])]
                                return reserve_followups(query, visible, extra, resolve)

                            results[label][case['id']] = await route(search, case, conf['presupuesto'], plan=plan,
                                    gate=relevant_fragment if pertinencia else None)
            for case in cases:
                a, b = (results[k][case['id']]['pasos'][0] for k in ('control', 'opcional'))
                if (a['nodos'], a['pistas']) != (b['nodos'], b['pistas']):
                    raise RuntimeError('Cambió la recuperación inicial entre brazos')
            return dict(sha256=hashlib.sha256(raw).hexdigest(), brazos=results)
        if auditar_gzip:
            case = next(c for c in cases if c['id'] == 'gzip')
            arms = {}
            for limit in (1, 3, 5, 10):
                path = root / f'gzip-{limit}.db'
                copy_sqlite(base, path)
                async with MCPProcess(path, root) as mcp:
                    _, first = await mcp.call('recordar', dict(query=case['query'],
                        sustantivos_clave=case['keywords'], limite=1, completo=True,
                        context_window=0, asociados=True))
                    primary, = first['resultados']
                    if primary['concepto'] != case['raiz']:
                        raise RuntimeError('No se reprodujo la raíz de gzip')
                    clue, = [n for n in primary['asociaciones_enriquecidas']
                             if n['concepto'] == case['pista']]
                    term = REF.search(clue['resumen'])[1].casefold()
                    _, follow = await mcp.call('recordar', dict(query=term,
                        sustantivos_clave=term, limite=limit, completo=True,
                        context_window=0, asociados=True))
                    rows = follow['resultados']
                    exact = [r for r in rows if matches(r, term)]
                    selected = exact[0] if len(exact) == 1 else None
                    arms[limit] = dict(raiz=primary['concepto'], pista=clue['concepto'], consulta=term,
                        total=follow.get('total'), trazabilidad=follow.get('trazabilidad'),
                        seleccion_sombra=selected['concepto'] if selected else None,
                        fuente_sombra=bool(selected and selected['concepto'] == case['fuente'] and
                            case['fragmento'] in selected['contenido']),
                        candidatos=[dict(concepto=r['concepto'], score=r['score_hibrido'],
                            fragmento_verificado=r['concepto'] == case['fuente'] and
                                case['fragmento'] in r['contenido']) for r in rows])
            print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), brazos=arms),
                ensure_ascii=False, indent=2))
            return
        build = dict(biorag=(perf_counter_ns()-started)/1e6)
        with sqlite3.connect(':memory:') as fts, sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as view:
            store = SimpleNamespace(cursor=view.cursor(),conn=view)
            started = perf_counter_ns()
            fts.execute("CREATE VIRTUAL TABLE docs USING fts5(concepto UNINDEXED, contenido, tokenize='unicode61 remove_diacritics 2')")
            fts.executemany('INSERT INTO docs VALUES (?,?)', [(k,t) for k,t,_ in docs])
            build['bm25'] = (perf_counter_ns()-started)/1e6
            started = perf_counter_ns()
            dense_search = dense(docs,conf['dimension_densa'])
            build['denso'] = (perf_counter_ns()-started)/1e6
            audits = {}
            for c in cases:
                if 'pista' not in c:
                    continue
                visible, meta = render(store,c['raiz'],audit=True)
                pool = {x['concepto']:x['tipo'] for x in meta.get('pool',[])}
                shown = [p['concepto'] for p in visible]
                clue = c['pista']
                without_manual = [k for k in meta.get('orden',[]) if pool[k] not in MANUAL][:5]
                reason = ('visible' if clue in shown else 'no_candidata' if clue not in pool else
                          'prioridad_manual' if clue in without_manual else 'fuera_por_orden')
                audits[c['id']] = dict(**meta, visible=shown, sin_manuales=without_manual, estado=reason)
            for seed in conf['semillas']:
                run = {}
                for arm, fetch in [('bm25',lambda q,t:lexical(fts,q,t)),('denso',dense_search)]:
                    async def local(q,t,_):
                        return fetch(q,t), {}
                    run[arm] = {c['id']:await route(local,c,conf['presupuesto']) for c in cases}
                for arm in ('sin_canal2','c3','azar'):
                    path = root/f'{seed}-{arm}.db'
                    copy_sqlite(base,path)
                    rng = random.Random(seed)
                    async with MCPProcess(path,root) as mcp:
                        async def mcp_search(q,t,_):
                            _, response = await mcp.call('recordar',dict(query=q,sustantivos_clave=t,limite=1,
                                completo=True,context_window=0,asociados=arm=='c3'))
                            rows = response['resultados']
                            if arm=='azar':
                                for row in rows:
                                    row['asociaciones_enriquecidas'] = render(store,row['concepto'],rng)[0]
                            return rows, {}
                        run[arm] = {c['id']:await route(mcp_search,c,conf['presupuesto']) for c in cases}
                for c in cases:
                    k = c['id']
                    primary = [run[a][k]['pasos'][0]['nodos'] for a in ('sin_canal2','c3','azar')]
                    if any(x!=primary[0] for x in primary):
                        raise RuntimeError(f'Canal 1 no pareado para {k}: {primary}')
                out.append(run)
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), semillas=conf['semillas'],
        ms_indexacion=build, auditoria_pistas=audits, corridas=out, comparaciones=intervals(out,cases,conf)),
        indent=2,ensure_ascii=False))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auditar-gzip", action="store_true")
    parser.add_argument("--pista-opcional", action="store_true")
    parser.add_argument("--pertinencia", action="store_true")
    args = parser.parse_args()
    if args.pertinencia and not args.pista_opcional:
        parser.error("--pertinencia requiere --pista-opcional")
    if args.auditar_gzip and args.pista_opcional:
        parser.error("Son dos contrastes separados")
    result = asyncio.run(main(auditar_gzip=args.auditar_gzip, pista_opcional=args.pista_opcional, pertinencia=args.pertinencia))
    if args.pista_opcional:
        print(json.dumps(result, indent=2, ensure_ascii=False))
