"""Local shadow replay. See docs/NEURONA_CORTICAL_SOMBRA.md for the case contract."""
import argparse
from collections import Counter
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
MIN_SCORE = .05
SCORE_GRID = (.05, .075, .1, .15, .2, .3)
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
        self.signature_words = {}
        for node, content, synonyms, nouns in rows:
            self.text[node] = grams(content)
            signature = f'{node} {synonyms} {nouns}'
            self.signatures[node] = grams(signature)
            self.signature_words[node] = set(words(signature))

    def matrix(self, query, nodes=None):
        q, c = grams(query['text']), grams(query.get('context', ''))
        return np.array([[similarity(q, self.signatures[n]), similarity(q, body),
                          similarity(c, self.signatures[n]), similarity(c, body)]
                         for n in (self.text if nodes is None else nodes)
                         for body in [self.text[n]]], dtype=float).reshape(-1, WIDTH)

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



class BoundedIndex:
    MAX_CUES = 32
    MAX_POSTING = 8
    MAX_TEXT = 1024

    def __init__(self, signals, hybrid=False):
        self.signals = signals
        self.hybrid = hybrid
        self.postings = {}
        self.df = Counter()
        for n, body in signals.text.items():
            for field, features in enumerate((signals.signatures[n], body)):
                for gram in features:
                    key = (field, gram)
                    self.df[key] += 1
                    self.postings.setdefault(key, []).append(n)
        if hybrid:
            for node, tokens in signals.signature_words.items():
                for token in tokens:
                    key = (2, token)
                    self.df[key] += 1
                    self.postings.setdefault(key, []).append(node)
        # Favour focused fields instead of sorting the hits by ID alone.
        for (field, gram), posting in self.postings.items():
            features = (signals.signatures if field == 0 else signals.text if field == 1
                        else signals.signature_words)
            posting.sort(key=lambda n: (len(features[n]), n))
            del posting[self.MAX_POSTING:]

    def search(self, query, weights, budget, audit=None, scored=None):
        probe = {key: query.get(key, '')[:self.MAX_TEXT] for key in ('text', 'context')}
        inputs = tuple(grams(probe[key]) for key in ('text', 'context'))
        priorities = Counter()
        for i, features in enumerate(inputs):
            for gram in sorted(features):
                for field in range(2):
                    key = (field, gram)
                    weight = float(weights[2*i+field])
                    if key in self.df and weight > 0:
                        priorities[key] += weight / (1 + np.log2(self.df[key])) / max(1, len(features))
        exact = []
        if self.hybrid:
            for text in probe.values():
                for token in set(words(text)):
                    key = (2, token)
                    if key in self.df:
                        priorities[key] = 1 / (1 + np.log2(self.df[key]))
            exact = sorted((k for k in priorities if k[0] == 2), key=lambda k: (-priorities[k], k))[:8]
        cues = exact + sorted((k for k in priorities if k[0] != 2),
                              key=lambda k: (-priorities[k], k))[:self.MAX_CUES-len(exact)]
        votes = Counter()
        exact_votes = Counter()
        reads = 0
        for key in cues:
            for n in self.postings[key]:
                reads += 1
                if key[0] == 2:
                    exact_votes[n] += priorities[key]
                else:
                    votes[n] += priorities[key]
        shortlist = sorted(votes, key=lambda n: (-votes[n], n))
        if exact_votes:
            exact_order = sorted(exact_votes, key=lambda n: (-exact_votes[n], n))
            reserved = exact_order[:max(1, budget // 4)]
            shortlist = list(dict.fromkeys(reserved + shortlist + exact_order))
        nodes = sorted(shortlist[:budget])
        scores = self.signals.matrix(probe, nodes) @ weights
        ranked_scores = [(nodes[i], float(scores[i])) for i in np.argsort(-scores, kind='stable')[:5]]
        if scored is not None:
            scored.extend(ranked_scores)
        top = [node for node, score in ranked_scores if score > MIN_SCORE]
        work = dict(probes=len(cues), posting_reads=reads, inspected=len(nodes))
        if audit is not None:
            target = audit['target']
            target_fields = (self.signals.signatures.get(target, set()), self.signals.text.get(target, set()))
            if self.hybrid:
                target_fields += (self.signals.signature_words.get(target, set()),)
                audit.update(exact_probes=len(exact), exact_target_hits=sum(target in self.postings[k] for k in exact))
            eligible = [k for k in priorities if k[1] in target_fields[k[0]]]
            selected = [k for k in cues if k[1] in target_fields[k[0]]]
            rank = shortlist.index(target) + 1 if target in votes else None
            audit.update(eligible_target_probes=len(eligible), selected_target_probes=len(selected),
                         target_postings=sum(target in self.postings[k] for k in selected),
                         selected_target_df=[self.df[k] for k in selected], shortlist_rank=rank,
                         stage=('top5' if target in top else 'scorer' if rank and rank <= budget
                                else 'candidate_budget' if rank else 'posting_cap' if selected
                                else 'probe_budget' if eligible else 'no_weighted_overlap'))
        return top, work

def legacy_postings(signals):
    postings = {}
    for n, body in signals.text.items():
        for gram in body | signals.signatures[n]:
            posting = postings.setdefault(gram, [])
            if len(posting) < 8:
                posting.append(n)
    return postings


def audit_legacy(signals, postings, query, target, budget):
    q, c = (grams(query.get(k, '')[:1024]) for k in ('text', 'context'))
    cues = sorted(q | c, key=lambda g: (len(postings.get(g, ())) or 9, g))[:32]
    features = signals.text[target] | signals.signatures[target]
    selected = [g for g in cues if g in features]
    votes = Counter()
    for g in cues:
        for n in postings.get(g, ()):
            votes[n] += 1 + (g in c)
    shortlist = sorted(votes, key=lambda n: (-votes[n], n))
    rank = shortlist.index(target) + 1 if target in votes else None
    return dict(overlap=len((q | c) & features), selected_target_probes=len(selected),
                target_postings=sum(target in postings.get(g, ()) for g in selected), shortlist_rank=rank,
                stage=('scorer' if rank and rank <= budget else 'candidate_budget' if rank
                       else 'posting_cap' if selected else 'probe_budget' if (q | c) & features else 'no_overlap'))


def ranked(nodes, matrix, w, floor):
    scores = matrix[:, :len(w)] @ w
    return [nodes[i] for i in np.argsort(-scores, kind='stable') if scores[i] > floor][:5]


def fuse(base_scores, cortical_scores, alpha):
    """Positive bonus, ties preserve engine order. No target labels involved."""
    return sorted(base_scores, key=lambda n: -(base_scores[n] + alpha * max(0., cortical_scores.get(n, 0.))))[:5]


def run(source, cases, tmp, filler, budget=64, bounded_only=False, min_score=MIN_SCORE, compare_hybrid=False):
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
    index_start = perf_counter_ns()
    index = BoundedIndex(signals)
    hybrid = BoundedIndex(signals, hybrid=True) if compare_hybrid else None
    index_ms = (perf_counter_ns()-index_start)/1e6
    legacy = None if bounded_only else legacy_postings(signals)
    nodes = list(signals.text)
    idx = {n:i for i,n in enumerate(nodes)}
    pairs = []
    for case in cases:
        required = {case['target'], *case['hard_negatives']}
        if not required <= idx.keys():
            raise ValueError(f'IDs no encontrados entre recuerdos activos: {sorted(required - idx.keys())}')
        matrix = signals.matrix(case['train'], [case['target'], *case['hard_negatives']])
        pairs.extend((matrix[0], negative) for negative in matrix[1:])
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
            start = perf_counter_ns()
            scored = []
            _, work = index.search(query, weights[0], budget, scored=scored)
            bounded = [node for node, score in scored if score > min_score]
            work['ms'] = (perf_counter_ns()-start)/1e6
            # Separate replay: diagnostic target membership never affects selection or timing.
            audit = {'target': target}
            if kind == 'heldout':
                index.search(query, weights[0], budget, audit=audit)
            row = dict(kind=kind, base=base, raw_pool_hit=target in pool,
                       pool_hit=target in base_scores, bounded=bounded, bounded_scores=scored, bounded_work=work, bounded_audit=audit if kind == 'heldout' else None,
                       union=shadow_union(base[:5], bounded))
            if hybrid is not None:
                start = perf_counter_ns()
                hybrid_scores = []
                _, hybrid_work = hybrid.search(query, weights[0], budget, scored=hybrid_scores)
                hybrid_work['ms'] = (perf_counter_ns()-start)/1e6
                hybrid_top = [node for node, score in hybrid_scores if score > min_score]
                row.update(hybrid=hybrid_top, hybrid_work=hybrid_work,
                           hybrid_union=shadow_union(base[:5], hybrid_top))
                if kind == 'heldout':
                    hybrid_audit = {'target': target}
                    hybrid.search(query, weights[0], budget, audit=hybrid_audit)
                    row['hybrid_audit'] = hybrid_audit
            if not bounded_only:
                start=perf_counter_ns()
                matrix=signals.matrix(query)
                feature_ms=(perf_counter_ns()-start)/1e6
                row.update(dict(kind=kind, base=base, prepage_top5=prepage_top5, raw_pool_hit=target in pool,
                         pool_hit=target in base_scores, graft=list(seeds)[:5],
                         graft_pool_hit=target in seeds, metrics=dict(base_ms=base_ms, sql_ticks100=ticks,
                         graft_ms=graft_ms, probes=probes, graft_inspected=inspected,
                         model_feature_ms=feature_ms, model_inspected=len(nodes)), arms={}))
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
                if kind == 'heldout':
                    row['legacy_bounded_audit'] = audit_legacy(signals, legacy, query, target, budget)
                row['union_reference'] = shadow_union(base[:5], row['arms']['modelo'])
            row['target']=target
            rows.append(row)
    return dict(build_ms=build_ms, index_ms=index_ms, pretrain_pairs=pretrain_pairs, finetune_pairs=len(pairs),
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


def summarize_bounded(results):
    original = results['original']['rows']
    summary = {}
    for mode, report in results.items():
        rows = report['rows']
        work = [r['bounded_work'] for r in rows]
        rescues = dict.fromkeys(('ranked_pool', 'prepage_discard', 'outside_raw_pool'), 0)
        for r in rows:
            if r['kind'] == 'heldout' and r['target'] not in r['base'] and r['target'] in r['bounded']:
                rescues[rescue_stage(r)] += 1
        summary[mode] = dict(rescues=rescues,
            outside_raw_cases=sum(r['kind'] == 'heldout' and not r['raw_pool_hit'] for r in rows),
            target_false_positives=sum(r['kind'] == 'negative' and r['target'] not in r['base']
                                       and r['target'] in r['bounded'] for r in rows),
            top5_changes=sum(a['bounded'] != b['bounded'] for a,b in zip(original, rows)),
            work_changes=sum(any(a['bounded_work'][k] != b['bounded_work'][k]
                                 for k in ('probes', 'posting_reads', 'inspected')) for a,b in zip(original, rows)),
            max_work={k: max(w[k] for w in work) for k in ('probes', 'posting_reads', 'inspected')},
            latency_ms=dict(p50=float(np.percentile([w['ms'] for w in work], 50)),
                            p95=float(np.percentile([w['ms'] for w in work], 95))))
        if 'arms' in rows[0]:
            ref = [r for r in rows if r['kind'] == 'heldout' and r['target'] not in r['base']
                   and r['target'] in r['arms']['modelo']]
            summary[mode].update(reference_rescues=len(ref),
                                 retained_rescues=sum(r['target'] in r['bounded'] for r in ref))
    return summary


def calibrate_threshold(results):
    # Only calibration data: no search is replayed and labels never enter retrieval.
    original = results['original']['rows']
    positives = [r for r in original if r['kind'] == 'heldout' and r['target'] not in r['base']
                 and r['target'] in [n for n, score in r['bounded_scores'] if score > MIN_SCORE]]
    negatives = [dict(r['bounded_scores'])[r['target']] for r in original
                 if r['kind'] == 'negative' and r['target'] not in r['base']
                 and r['target'] in dict(r['bounded_scores'])]
    low = max([MIN_SCORE, *negatives])
    high = min((dict(r['bounded_scores'])[r['target']] for r in positives), default=None)
    thresholds = sorted(set(SCORE_GRID) | ({low} if high is not None and low < high else set()))
    grid = {}
    for floor in thresholds:
        replay = {}
        for mode, report in results.items():
            rows = []
            for row in report['rows']:
                bounded = [n for n, score in row['bounded_scores'] if score > floor]
                rows.append(dict(row, bounded=bounded, union=shadow_union(row['base'][:5], bounded)))
            replay[mode] = {'rows': rows}
        bounded = summarize_bounded(replay)
        union = summarize_union(replay)
        grid[str(floor)] = dict(bounded=bounded, union=union)
    return dict(preserved_positive_count=len(positives),
                feasible_interval=dict(min_inclusive=low, max_exclusive=high)
                if high is not None and low < high else None, grid=grid)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',required=True,type=Path)
    parser.add_argument('--cases',required=True,type=Path)
    parser.add_argument('--compare-hybrid', action='store_true')
    parser.add_argument('--min-score', type=float, default=MIN_SCORE)
    parser.add_argument('--budget', type=int, default=64)
    parser.add_argument('--bounded-only', action='store_true', help='Omitir scorer exhaustivo y fusión diagnóstica')
    args=parser.parse_args()
    if not np.isfinite(args.min_score) or args.min_score < MIN_SCORE:
        parser.error('--min-score debe ser finito y >= .05')
    if not 1 <= args.budget <= 256:
        parser.error('--budget debe estar entre 1 y 256')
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
                results[mode]=run(frozen,cases,tmp,None if mode=='original' else mode,args.budget,args.bounded_only,args.min_score,args.compare_hybrid)
    report = dict(budget=args.budget, min_score=args.min_score,
                  threshold_calibration=calibrate_threshold(results), bounded_summary=summarize_bounded(results),
                  union_summary=summarize_union(results), runs=results)
    if not args.bounded_only:
        report.update(summary=summarize(results), fusion_summary=summarize_fusion(results))
    if args.compare_hybrid:
        hybrid_results = {mode: {'rows': [dict(r, bounded=r['hybrid'], bounded_work=r['hybrid_work'],
                                               union=r['hybrid_union']) for r in run['rows']]}
                          for mode, run in results.items()}
        report.update(hybrid_summary=summarize_bounded(hybrid_results),
                      hybrid_union_summary=summarize_union(hybrid_results))
    print(json.dumps(report, ensure_ascii=False))



if __name__=='__main__':
    main()
