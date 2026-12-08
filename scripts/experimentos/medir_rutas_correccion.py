"""Shadow comparison of confirmed correction routes; see docs/RUTAS_CORRECCION.md."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing, redirect_stdout
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.experimentos.medir_neurona_cortical import (
    BoundedIndex, Signals, backup, fit, grams, shadow_union, store, words,
)

FLOOR = .30
ARMS = ('hybrid', 'alias', 'learned_unguarded', 'learned')


def overlaps(a, b):
    return {'words': sorted(set(words(a)) & set(words(b))),
            'trigrams': sorted(grams(a) & grams(b))}


class Routes:
    """Independent context gate, indexed by failed and (optionally) successful wording."""
    def __init__(self, training, learned):
        self.index = defaultdict(list)
        self.learned = learned
        owners = {}
        self.ambiguous = set()
        for case in sorted(training, key=lambda c: c['target']):
            q = case['train']
            context = frozenset(words(q.get('context', '')[:1024]))
            forms = [('failed', q['text'])]
            if learned:
                forms.append(('confirmed_success', case['success']))
            for source, text in forms:
                normalized = tuple(words(text[:1024]))
                if not normalized:
                    continue
                signature = (frozenset(normalized), context - set(normalized))
                owner = owners.setdefault(signature, case['target'])
                if owner != case['target']:
                    self.ambiguous.add(signature)
                keys = sorted(set(normalized)) if learned else [normalized]
                for key in keys:
                    posting = self.index[key]
                    if len(posting) < 8:
                        posting.append((case['target'], source, normalized, context))

    def search(self, query, guard=False, audit=None):
        terms = tuple(words(query['text'][:1024]))
        context = set(words(query.get('context', '')[:1024])) - set(terms)
        keys = sorted(set(terms), key=lambda k: (len(self.index.get(k, ())) or 9, k))[:8] if self.learned else [terms]
        votes, evidence, seen = Counter(), defaultdict(list), set()
        reads = evaluated = 0
        ambiguous = set()
        strength = defaultdict(set)
        terms_set = set(terms)
        for key in keys:
            for route in self.index.get(key, ()):
                reads += 1
                if route in seen or evaluated >= 16:
                    continue
                seen.add(route)
                evaluated += 1
                target, source, form, gate = route
                cues = terms_set & set(form)
                shared_context = context & gate - set(form)
                if not shared_context or not cues:
                    continue
                if guard and (frozenset(form), gate - set(form)) in self.ambiguous:
                    ambiguous.add(target)
                    continue
                strength[target].add((frozenset(cues), frozenset(shared_context)))
                votes[target] += len(cues)
                evidence[target].append(dict(source=source, query_words=sorted(cues),
                                             context_words=sorted(shared_context)))
        if guard:
            # A competing route must be separable by observed evidence, not by ID order
            # or by adding redundant forms of the same correction.
            signatures = defaultdict(set)
            for node, observations in strength.items():
                for observation in observations:
                    signatures[observation].add(node)
            blocked = {node for node, observations in strength.items()
                       if all(len(signatures[obs]) > 1 for obs in observations)}
            for node in blocked:
                votes.pop(node, None)
                evidence.pop(node, None)
            ambiguous.update(blocked)
        top = sorted(votes, key=lambda n: (-votes[n], n))[:5]
        if audit is not None:
            audit['ambiguous_routes'] = sorted(ambiguous)
        return top, dict(probes=len(keys), posting_reads=reads, inspected=evaluated), dict(evidence)


def combine(base, lexical, route):
    return shadow_union(base[:5], list(dict.fromkeys(route + lexical))[:5])


def measure_base(path, trial, text, target):
    backup(path, trial)
    try:
        with store(trial) as db:
            db.last_todos = []
            start = perf_counter_ns()
            ranked, _ = db.buscar_por_frase(text, limite=5)
            ms = (perf_counter_ns()-start)/1e6
            top = [r[0] for r in ranked][:5]
            return dict(top5=top, raw_pool_hit=target in top or any(r[1] == target for r in db.last_todos), ms=ms)
    finally:
        trial.unlink()


def benchmark(source, cases, root):
    reports = {}
    taught = [c for c in cases if c['split'] == 'taught']
    for mode in ('original', 'unrelated', 'collision_corpus', 'collision_routes'):
        path = root / f'{mode}.db'
        backup(source, path)
        with closing(sqlite3.connect(path)) as conn, conn:
            cohort = {n for (n,) in conn.execute("SELECT concepto FROM largo_plazo WHERE estado='activo'")}
            injected_routes = []
            if mode != 'original':
                for i in range(32):
                    node = f'qqzxvv{i}'
                    text = 'xzvq qqzx vvzz'
                    if mode.startswith('collision') and taught:
                        template = taught[i % len(taught)]
                        text = template['success']
                        if mode == 'collision_routes':
                            injected_routes.append(dict(target=node, train=template['train'], success=text))
                    conn.execute("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')", (node,text))
            signals = Signals(conn)
        excluded = (set(signals.text) - cohort) | {c['target'] for c in cases}
        initial, _ = signals.pretrain(excluded)
        pairs = []
        for c in taught:
            matrix = signals.matrix(c['train'], [c['target'], *c['hard_negatives']])
            pairs.extend((matrix[0], n) for n in matrix[1:])
        weights = fit(pairs, 4, initial=initial)
        hybrid = BoundedIndex(signals, hybrid=True)
        reduced = BoundedIndex(signals, hybrid=True)
        reduced.MAX_CUES = 24
        routes = {arm: Routes(taught + injected_routes, arm == 'learned') for arm in ('alias', 'learned')}
        rows = []
        for case in cases:
            for kind, q in [('heldout', case['heldout']), *[('negative', q) for q in case['negatives']]]:
                target = case['target']
                trial = root / 'trial.db'
                literal = measure_base(path, trial, q['text'], target)
                context = q.get('context', '').strip()
                with_context = measure_base(path, trial, f"{q['text']} {context}", target) if context else literal
                base = literal['top5']
                row = dict(target=target, split=case['split'], kind=kind,
                           raw_pool_hit=literal['raw_pool_hit'], base=base, base_ms=literal['ms'],
                           base_with_context=with_context, arms={})
                if kind == 'heldout' and case['split'] == 'taught':
                    row['overlap'] = {key: overlaps(q['text'], text) for key, text in (
                        ('failed', case['train']['text']), ('confirmed_success', case['success']))}
                    row['overlap']['context'] = overlaps(q.get('context', ''), case['train'].get('context', ''))
                for arm in ARMS:
                    start = perf_counter_ns()
                    scores = []
                    _, work = (hybrid if arm == 'hybrid' else reduced).search(
                        q, weights, 64 if arm == 'hybrid' else 48, scored=scores)
                    lexical = [n for n,s in scores if s > FLOOR]
                    extra, evidence = [], {}
                    route_audit = {}
                    if arm != 'hybrid':
                        route = routes['alias' if arm == 'alias' else 'learned']
                        extra, route_work, evidence = route.search(q, guard=arm == 'learned', audit=route_audit)
                        work = {k: work[k] + route_work[k] for k in work}
                    row['arms'][arm] = dict(**combine(base, lexical, extra), work=work,
                                            ms=(perf_counter_ns()-start)/1e6, evidence=evidence,
                                            route_top5=extra, **route_audit)
                rows.append(row)
        reports[mode] = rows
    return reports


def summarize(reports):
    summary = {}
    for mode, rows in reports.items():
        summary[mode] = {}
        for split in ('taught', 'unseen'):
            selected = [(i,r) for i,r in enumerate(rows) if r['split'] == split]
            summary[mode][split] = {}
            summary[mode][split]['base'] = dict(
                outside_raw_cases=sum(r['kind'] == 'heldout' and not r['raw_pool_hit'] for _,r in selected),
                outside_raw_pool=0,
                outside_with_context_cases=sum(r['kind'] == 'heldout' and not r.get('base_with_context', r)['raw_pool_hit']
                                               for _,r in selected),
                ordered_changes=sum(r['base'] != reports['original'][i]['base']
                                                       for i,r in selected))
            for arm in ARMS:
                if selected and arm not in selected[0][1]['arms']:
                    continue
                def proposed(r):
                    return r['arms'][arm]['supplemental']
                outside = [r for _,r in selected if r['kind'] == 'heldout' and not r['raw_pool_hit']]
                summary[mode][split][arm] = dict(outside_raw_cases=len(outside),
                    outside_raw_pool=sum(r['target'] in proposed(r) for r in outside),
                    outside_with_context_pool=sum(r['target'] in proposed(r) and not r.get('base_with_context', r)['raw_pool_hit']
                                                  for _,r in selected if r['kind'] == 'heldout'),
                    injected_suggestions=sum(n.startswith('qqzxvv') for _,r in selected for n in proposed(r))
                    if mode.startswith('collision') else 0,
                    injected_route_proposals=sum(n.startswith('qqzxvv') for _,r in selected
                                                for n in r['arms'][arm].get('route_top5', ()))
                    if mode.startswith('collision') else 0,
                    queries_with_route_abstention=sum(bool(r['arms'][arm].get('ambiguous_routes'))
                                                       for _,r in selected),
                    target_false_positives=sum(r['kind'] == 'negative' and r['target'] not in r['base']
                                               and r['target'] in proposed(r) for _,r in selected),
                    regressions=sum(r['kind'] == 'heldout' and r['target'] in r['base']
                                    and r['target'] not in r['arms'][arm]['top5'] for _,r in selected),
                    ordered_changes=sum(any(r['arms'][arm][k] != reports['original'][i]['arms'][arm][k]
                                            for k in ('top5', 'supplemental')) for i,r in selected),
                    work_changes=sum(r['arms'][arm]['work'] != reports['original'][i]['arms'][arm]['work']
                                     for i,r in selected))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', required=True, type=Path)
    parser.add_argument('--cases', required=True, type=Path)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text())
    if not cases or len({c['target'] for c in cases}) != len(cases):
        parser.error('Se requiere un ID único por caso')
    unseen = {c['target'] for c in cases if c['split'] == 'unseen'}
    for c in cases:
        if c['split'] not in ('taught', 'unseen') or not c['negatives']:
            parser.error('Cada caso necesita split taught/unseen y negativos')
        if c['split'] == 'taught' and (not c['hard_negatives'] or bool((unseen | {c['target']}) & set(c['hard_negatives']))
                or words(c['heldout']['text']) in (words(c['train']['text']), words(c['success']))):
            parser.error('Caso enseñado requiere tercera formulación y hard negatives distintos del objetivo')
    with TemporaryDirectory() as directory:
        root = Path(directory)
        frozen = root / 'source.db'
        backup(args.db, frozen)
        with redirect_stdout(sys.stderr):
            reports = benchmark(frozen, cases, root)
    print(json.dumps(dict(cortical_budget=dict(probes=32, posting_reads=256, inspected=64),
                          base_native_unbounded=True, summary=summarize(reports), runs=reports), ensure_ascii=False))


if __name__ == '__main__':
    main()
