"""Local shadow replay. See docs/NEURONA_CORTICAL_SOMBRA.md for the case contract."""
import argparse
from contextlib import closing, redirect_stdout
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.experimentos.medir_injerto_lexico import backup, store
from scripts.experimentos.piloto_injerto_contextual import ContextOverlay
from core.lexical_learning import ensenar_expresion

ARMS = ('modelo',)
WIDTH = 4
ALPHAS = (0., .05, .1, .25, .5, 1.)


def words(text):
    return re.findall(r'[^\W_]+', text.casefold())


def grams(text):
    return {w[i:i+3] for word in words(text) for w in [f'^{word}$'] for i in range(len(w)-2)}


def similarity(a, b):
    return len(a & b) / max(1, len(a | b))


def fit(pairs, width, initial=None, epochs=40):
    """Pairwise hinge with L2; no validation examples or target IDs as features."""
    w = np.zeros(width) if initial is None else initial.copy()
    for _ in range(epochs):
        for positive, negative in pairs:
            delta = positive[:width] - negative[:width]
            w *= .999
            if w @ delta < .2:
                w += .1 * delta
    return w


class Signals:
    def __init__(self, conn):
        rows = conn.execute("""SELECT concepto, COALESCE(contenido,''), COALESCE(sinonimos,''),
                               COALESCE(sustantivos_clave,'') FROM largo_plazo
                               WHERE estado='activo' ORDER BY concepto""")
        self.text = {}
        self.signatures = {}
        for node, content, synonyms, nouns in rows:
            self.text[node] = grams(content)
            self.signatures[node] = grams(f'{node} {synonyms} {nouns}')

    def matrix(self, query):
        q, c = grams(query['text']), grams(query.get('context', ''))
        return np.array([[similarity(q, self.signatures[n]), similarity(q, body),
                          similarity(c, self.signatures[n]), similarity(c, body)]
                         for n, body in self.text.items()])

    def pretrain(self, excluded):
        # Stable, bounded negative sampling; don't train on held-out targets or probes.
        nodes = [n for n in self.text if n not in excluded]
        pairs = []
        for i, node in enumerate(nodes):
            signature, body = self.signatures[node], self.text[node]
            if not signature or not body or len(nodes) < 2:
                continue
            candidates = [nodes[(i + j) % len(nodes)] for j in range(1, min(9, len(nodes)))]
            negative = max(candidates, key=lambda n: similarity(signature, self.text[n]))
            # Different views: no comparison of the signature with itself.
            pairs.append((np.array([similarity(signature, body), 0., 0., 0.]),
                          np.array([similarity(self.signatures[negative], body), 0., 0., 0.])))
            pairs.append((np.array([0., similarity(signature, body), 0., 0.]),
                          np.array([0., similarity(signature, self.text[negative]), 0., 0.])))
        return fit(pairs, WIDTH, epochs=5), len(pairs)


def ranked(nodes, matrix, w, floor):
    scores = matrix[:, :len(w)] @ w
    return [nodes[i] for i in np.argsort(-scores, kind='stable') if scores[i] > floor][:5]


def fuse(base_scores, cortical_scores, alpha):
    """Positive bonus, ties preserve engine order. No target labels involved."""
    return sorted(base_scores, key=lambda n: -(base_scores[n] + alpha * max(0., cortical_scores.get(n, 0.))))[:5]


def run(source, cases, tmp, filler):
    path = tmp / 'corpus.db'
    backup(source,path)
    if filler:
        with closing(sqlite3.connect(path)) as conn, conn:
            for i in range(32):
                n = f'__cortical_filler_{i:02}'
                text = 'qzvxw plmzx zkvzp vwqzx' if filler == 'unrelated' else cases[i % len(cases)]['train']['text']
                conn.execute("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')", (n,text))
                if i % 2:
                    conn.execute('INSERT INTO sinapsis(origen,destino,peso) VALUES (?,?,.9)', (f'__cortical_filler_{i-1:02}',n))
    with closing(sqlite3.connect(path)) as conn:
        build_start = perf_counter_ns()
        signals = Signals(conn)
    nodes = list(signals.text)
    idx = {n:i for i,n in enumerate(nodes)}
    pairs = []
    for case in cases:
        required = {case['target'], *case['hard_negatives']}
        if not required <= idx.keys():
            raise ValueError(f'IDs no encontrados entre recuerdos activos: {sorted(required - idx.keys())}')
        matrix = signals.matrix(case['train'])
        for n in case['hard_negatives']:
            pairs.append((matrix[idx[case['target']]], matrix[idx[n]]))
    # Freeze the Phase A training cohort, not the rebuilt retrieval corpus.
    with closing(sqlite3.connect(source)) as conn:
        cohort = {n for (n,) in conn.execute("SELECT concepto FROM largo_plazo WHERE estado='activo'")}
    initial, pretrain_pairs = signals.pretrain((set(nodes) - cohort) | {case['target'] for case in cases})
    weights = [fit(pairs, WIDTH, initial=initial)]
    overlay_path = tmp / 'overlay.db'
    backup(path, overlay_path)
    with store(overlay_path) as db:
        for case in cases:
            result = ensenar_expresion(db,case['train']['text'],case['target'],state='explicit')
            if not result['ok']:
                raise ValueError(f'No se pudo enseñar un caso: {result}')
        overlay = ContextOverlay(db)
    build_ms = (perf_counter_ns()-build_start)/1e6
    rows=[]
    for case in cases:
        target = case['target']
        queries = [('train_diagnostic',case['train']), ('heldout',case['heldout'])] + [('negative',q) for q in case['negatives']]
        for kind,query in queries:
            base_path = tmp / 'base.db'
            backup(path,base_path)
            with store(base_path) as db:
                db.last_todos=[]
                pre_page = []
                db._capturar_ranking_pre_pagina = pre_page.extend
                ticks=0
                def tick():
                    nonlocal ticks
                    ticks += 1
                    return 0
                db.conn.set_progress_handler(tick,100)
                start=perf_counter_ns()
                top,_=db.buscar_por_frase(query['text'],limite=5)
                base_ms=(perf_counter_ns()-start)/1e6
                base=[r[0] for r in top]
                pool=set(base)|{r[1] for r in db.last_todos}
            base_path.unlink()
            base_scores = dict(pre_page)
            prepage_top5 = [n for n, _ in pre_page[:5]]
            start=perf_counter_ns()
            seeds,probes,inspected=overlay.search(query['text'],query.get('context',''))
            graft_ms=(perf_counter_ns()-start)/1e6
            start=perf_counter_ns()
            matrix=signals.matrix(query)
            feature_ms=(perf_counter_ns()-start)/1e6
            row=dict(kind=kind, base=base, prepage_top5=prepage_top5, raw_pool_hit=target in pool,
                     pool_hit=target in base_scores, graft=list(seeds)[:5],
                     graft_pool_hit=target in seeds, metrics=dict(base_ms=base_ms, sql_ticks100=ticks,
                     graft_ms=graft_ms, probes=probes, graft_inspected=inspected,
                     model_feature_ms=feature_ms, model_inspected=len(nodes)), arms={})
            for arm,w in zip(ARMS,weights):
                start=perf_counter_ns()
                row['arms'][arm]=ranked(nodes,matrix,w,.05)
                row['metrics'][arm+'_rank_ms']=(perf_counter_ns()-start)/1e6
            start = perf_counter_ns()
            cortical_scores = {n: float(matrix[idx[n]] @ weights[0]) for n in base_scores if n in idx}
            row['fusion'] = {str(alpha): fuse(base_scores, cortical_scores, alpha) for alpha in ALPHAS}
            row['fusion_scored_pool'] = len(base_scores)
            row['observed_pool'] = len(pool)
            row['fusion_target_scored'] = target in cortical_scores
            row['metrics'].update(fusion_ms=(perf_counter_ns()-start)/1e6)
            row['union'] = shadow_union(base[:5], row['arms']['modelo'])
            row['target']=target
            rows.append(row)
    return dict(build_ms=build_ms, pretrain_pairs=pretrain_pairs, finetune_pairs=len(pairs),
                pretrain_weights=initial.tolist(), weights=weights[0].tolist(), rows=rows)


def shadow_union(base, cortical):
    """Keep the public page intact; expose distinct cortical IDs as suggestions."""
    seen = set(base)
    extra = []
    for node in cortical[:5]:
        if node not in seen:
            seen.add(node)
            extra.append(node)
    return {'top5': (base + extra)[:5], 'supplemental': extra}


def rescue_stage(row):
    if row['pool_hit']:
        return 'ranked_pool'
    if row['raw_pool_hit']:
        return 'prepage_discard'
    return 'outside_raw_pool'


def summarize_union(results):
    summary = {}
    original = results['original']['rows']
    for mode, report in results.items():
        rows = report['rows']
        stats = {}
        for view in ('top5', 'supplemental'):
            counts = dict.fromkeys(('ranked_pool', 'prepage_discard', 'outside_raw_pool'), 0)
            contamination = 0
            for row in rows:
                if row['target'] in row['base'] or row['target'] not in row['union'][view]:
                    continue
                if row['kind'] == 'heldout':
                    counts[rescue_stage(row)] += 1
                elif row['kind'] == 'negative':
                    contamination += 1
            stats[view] = dict(rescues=counts, target_false_positives=contamination,
                               ordered_changes=sum(a['union'][view] != b['union'][view]
                                                   for a, b in zip(original, rows)))
        stats['regressions'] = sum(r['kind'] == 'heldout' and r['target'] in r['base']
                                  and r['target'] not in r['union']['top5'] for r in rows)
        summary[mode] = stats
    return summary


def summarize(results):
    rows = results['original']['rows']
    return {arm: dict(
        prepage_discard_rescue=sum(r['kind'] == 'heldout' and r.get('raw_pool_hit', False)
                                   and not r['pool_hit'] and r['target'] not in r['base']
                                   and r['target'] in r['arms'][arm] for r in rows),
        exclusive=sum(r['kind'] == 'heldout' and not r.get('raw_pool_hit', r['pool_hit']) and not r['graft_pool_hit']
                      and r['target'] in r['arms'][arm] for r in rows),
        top5_rescue=sum(r['kind'] == 'heldout' and r['pool_hit'] and r['target'] not in r['base']
                        and r['target'] in r['arms'][arm] for r in rows),
        target_false_positives=sum(r['kind'] == 'negative' and r['target'] not in r['base']
                                   and r['target'] in r['arms'][arm] for r in rows),
        top5_changes={m: sum(a['arms'][arm] != b['arms'][arm]
                             for a,b in zip(rows, results[m]['rows']))
                      for m in ('unrelated','collision')}) for arm in ARMS}


def summarize_fusion(results):
    summary = {}
    for mode, report in results.items():
        rows = report['rows']
        summary[mode] = {}
        for alpha in ALPHAS:
            key = str(alpha)
            summary[mode][key] = dict(
                zero_bonus_drift=sum(r['prepage_top5'] != r['fusion']['0.0'] for r in rows),
                public_page_drift=sum(r['base'] != r['prepage_top5'] for r in rows),
                top5_rescue=sum(r['kind']=='heldout' and r['pool_hit'] and r['target'] not in r['base']
                                and r['target'] in r['fusion'][key] for r in rows),
                regressions=sum(r['kind']=='heldout' and r['target'] in r['base']
                                and r['target'] not in r['fusion'][key] for r in rows),
                target_false_positives=sum(r['kind']=='negative' and r['target'] not in r['base']
                                           and r['target'] in r['fusion'][key] for r in rows),
                top5_changes=sum(a['fusion'][key]!=b['fusion'][key]
                                 for a,b in zip(results['original']['rows'], rows)))
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',required=True,type=Path)
    parser.add_argument('--cases',required=True,type=Path)
    args=parser.parse_args()
    cases=json.loads(args.cases.read_text())
    if not cases:
        parser.error('Se requiere al menos un caso')
    for case in cases:
        queries = [case['train'], case['heldout'], *case['negatives']]
        if (any(case['target'] in q.get('anchors', []) for q in queries)
                or not case['hard_negatives'] or case['target'] in case['hard_negatives'] or not case['negatives']
                or words(case['train']['text']) == words(case['heldout']['text'])):
            parser.error('Cada caso exige consulta reservada distinta y negativos confirmados')
    with TemporaryDirectory(prefix='cortical-shadow-') as directory:
        root=Path(directory)
        frozen=root/'source.db'
        backup(args.db,frozen)
        results={}
        for mode in ('original','unrelated','collision'):
            tmp=root/mode
            tmp.mkdir()
            with redirect_stdout(sys.stderr):
                results[mode]=run(frozen,cases,tmp,None if mode=='original' else mode)
    summary = summarize(results)
    print(json.dumps(dict(summary=summary, fusion_summary=summarize_fusion(results),
                          union_summary=summarize_union(results), runs=results),ensure_ascii=False))


if __name__=='__main__':
    main()
