"""Paired decision layer for the synthetic route development executor."""
from collections import Counter
from fractions import Fraction
from typing import NamedTuple

POLICIES = ('actual', 'C50', 'C67', 'R90')


class Outcomes(NamedTuple):
    hit: bool
    error: bool
    emissions: int


def paired(rows, policy):
    counts = Counter(n=len(rows), errors=0, errors_actual=0, new_errors=0,
                     hits_actual=0, retained=0, lost=0, emissions=0)
    tables = {name: dict.fromkeys(('00', '01', '10', '11'), 0) for name in ('hit', 'error')}
    for row in rows:
        baseline, candidate = row['actual'], row[policy]
        for field, table in tables.items():
            table[f'{int(getattr(baseline, field))}{int(getattr(candidate, field))}'] += 1
        counts.update(errors=int(candidate.error), errors_actual=int(baseline.error),
                      new_errors=int(candidate.error and not baseline.error),
                      hits_actual=int(baseline.hit), retained=int(baseline.hit and candidate.hit),
                      lost=int(baseline.hit and not candidate.hit), emissions=candidate.emissions)
    enough = counts['errors_actual'] >= 10 and counts['hits_actual'] >= 10
    passes = (enough and counts['errors'] * 4 <= counts['errors_actual'] * 3
              and counts['retained'] * 10 >= counts['hits_actual'] * 9 and not counts['new_errors'])
    weights = ((1, 5, 2), (1, 2, 2), (1, 10, 2), (1, 5, 1), (1, 5, 5))
    costs = {str(w): Fraction(100 * sum(a * counts[b] for a, b in zip(w, ('emissions', 'errors', 'lost'))),
                              max(1, len(rows))) for w in weights}
    return dict(counts=counts, tables=tables, enough=enough, passes=passes,
                primary_cost=costs[str(weights[0])], costs=costs)


def choose(development):
    """Do not accept the sealed partition as an argument to selection."""
    reports = {policy: paired(development, policy) for policy in POLICIES}
    candidates = [policy for policy in POLICIES[1:] if reports[policy]['passes']]
    winner = min(candidates, key=lambda p: (reports[p]['primary_cost'], POLICIES.index(p))) if candidates else None
    return winner, reports


def generate(replicas):
    from itertools import product
    from random import Random

    for cell, (overlap, position, rewrite, density) in enumerate(product(
            (25, 50, 75, 100), ('inicio', 'medio', 'final'), ('literal', 'local', 'parafrasis'), (2, 8))):
        for replica in replicas:
            rng = Random(217031 + cell * 5 + replica)
            tokens = [f'z{rng.getrandbits(56):014x}' for _ in range(26)]
            topic, trigger, alternate = tokens[:3]
            original = [topic, *tokens[3:10]]
            shared = (16 * overlap) // (100 + overlap)
            documents = []
            for index in range(density + 1):
                if not index:
                    text = original
                else:
                    text = original[:shared] + tokens[10:18-shared]
                # IDs distinguish copies without adding lexical evidence.
                documents.append((f'node_{cell}_{replica}_{index}', ' '.join(text)))
            cue = [trigger, tokens[18], tokens[19]]
            failed = ' '.join(cue)
            positive = {'literal': failed, 'local': ' '.join(cue[:2] + [tokens[20]]),
                        'parafrasis': ' '.join([alternate, tokens[20], tokens[21]])}[rewrite]
            # A negative shares the trigger but asks for a different fact.
            negative = ' '.join([trigger, tokens[18], *documents[1][1].split()[-2:]])
            yield dict(group=(cell, replica), documents=documents, target=documents[0][0], topic=topic,
                       failed=failed, success=' '.join(original[1:4]), positive=positive, negative=negative,
                       planned=(overlap, position, rewrite, density), cue=original[1])


SEED_GRADED = 217033


def coverage_grid():
    return [(length, positive, negative) for length in (4, 5, 6)
            for positive in range(length + 1) for negative in range(length + 1)]


def generate_graded(replicas):
    from random import Random

    for cell, (length, p, n) in enumerate(coverage_grid()):
        for replica in replicas:
            rng = Random(SEED_GRADED + 5 * cell + replica)
            tokens = [f'v{rng.getrandbits(64):016x}' for _ in range(80)]
            topic, *original_cues = tokens[:9]
            form = tokens[9:9+length]
            position = ('inicio', 'medio', 'final')[(cell + replica) % 3]
            density = (2, 8)[(cell + replica) % 2]
            shared = (cell + replica) % 5
            documents = [(f'graded_{cell}_{replica}_0', ' '.join([topic, *original_cues]))]
            for k in range(density):
                documents.append((f'graded_{cell}_{replica}_{k+1}',
                                  ' '.join([topic, *original_cues[:shared], *tokens[24+4*k:28+4*k]])))
            positive = ' '.join(form[:p] + tokens[60:60+length-p])
            negative = ' '.join(form[:n] + [tokens[24], tokens[25]])
            yield dict(group=(cell, replica), documents=documents, target=documents[0][0], topic=topic,
                       failed=' '.join(form), success=' '.join(original_cues[-3:]), positive=positive,
                       negative=negative, planned=(shared, position, p, density), cue=original_cues[0],
                       coverage_cell=(length, p, n))


def realized_coverage(case):
    from core.memory.correction_routes import route_cues

    failed, success, positive, negative = (route_cues(case[k][:1024]) for k in
                                          ('failed', 'success', 'positive', 'negative'))
    if success & (positive | negative):
        raise ValueError('unexpected coverage of successful form')
    return len(failed), len(failed & positive), len(failed & negative)


def coverage_precheck(cases, replicas):
    expected = Counter({cell: len(replicas) for cell in coverage_grid()})
    realized = Counter(realized_coverage(case) for case in cases)
    if any(case['coverage_cell'] != realized_coverage(case) for case in cases) or realized != expected:
        raise ValueError('coverage grid does not match preregistered multiplicities')
    return {str(k): v for k, v in sorted(realized.items())}


def similarity(a, b):
    if not a or not b:
        return Fraction(0)
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (x != y)))
        previous = current
    return 1 - Fraction(previous[-1], max(len(a), len(b)))


def emit(case, query, page, policy):
    from core.memory.correction_routes import Routes, route_cues, words

    routes = Routes([dict(target=case['target'], train=dict(text=case['failed'], context=case['topic']),
                          success=case['success'])], True, fail_closed=True)
    if policy == 'R90' and similarity(words(query[:1024]), words(case['failed'][:1024])) < Fraction(9, 10):
        return []
    if policy in ('C50', 'C67'):
        minimum = Fraction(1, 2) if policy == 'C50' else Fraction(2, 3)
        q = route_cues(query[:1024])
        for key, entries in routes.index.items():
            routes.index[key] = [entry for entry in entries if
                                 (form := route_cues(' '.join(entry[2]))) and
                                 Fraction(len(q & form), len(form)) >= minimum]
    nodes, _, _ = routes.search(dict(text=query, context=case['topic']), guard=True)
    return [node for node in nodes if node not in page[:5]]


def evaluate_partition(path, replicas, *, graded=False):
    from core.memory.correction_routes import route_cues
    from scripts.experimentos.medir_injerto_lexico import store

    cases = list((generate_graded if graded else generate)(replicas))
    planned_coverage = coverage_precheck(cases, replicas) if graded else None
    eligible_coverage = Counter()
    eligible = []
    rows, factors = [], []
    exclusions, cells = Counter(), Counter()
    with store(path) as memory:
        def seed(case):
            memory.conn.execute("DELETE FROM largo_plazo")
            _, pos, _, _ = case['planned']
            filler = ' '.join(['registro rutinario'] * 35)
            formatted_texts = {}
            for node, text in case['documents']:
                formatted = {'inicio': f'{text} {filler}', 'medio': f'{filler} {text} {filler}',
                             'final': f'{filler} {text}'}[pos]
                formatted_texts[node] = formatted
                memory.conn.execute("INSERT INTO largo_plazo(concepto, contenido, creado_en) VALUES (?, ?, ?)",
                                    (node, formatted, 1735689600))
            memory.conn.commit()
            return formatted_texts

        def base(text):
            result, _ = memory.buscar_por_frase(text, limite=20, usar_inferencia=False,
                                                ignore_peso_sinaptico=True)
            return [r[0] for r in result]

        for case in cases:
            texts = seed(case)
            target = case['target']
            planned = case['planned']
            first, second, held, neg, nearby = (base(case[k]) for k in
                                                ('failed', 'success', 'positive', 'negative', 'topic'))
            local_ids = {node for node, _ in case['documents']}
            neighbors = [n for n in dict.fromkeys(nearby) if n != target and n in local_ids][:planned[3]]
            original = route_cues(texts[target])
            other = route_cues(texts[neighbors[0]]) if neighbors else set()
            overlap = Fraction(len(original & other), len(original | other)) if neighbors else None
            offset = texts[target].index(case['cue'])
            realized_position = min(2, offset * 3 // len(texts[target]))
            cell = str((*planned, str(overlap), realized_position, len(neighbors),
                        similarity(case['positive'].split(), case['failed'].split())))
            cells[cell] += 1
            reasons = []
            if target in first[:5]: reasons.append('primera_ya_encuentra')
            if target not in second[:5]: reasons.append('segunda_no_encuentra')
            if target in held[:5]: reasons.append('reservada_ya_encuentra')
            if len(neighbors) < planned[3]: reasons.append('vecinos_insuficientes')
            if len(case['documents']) < 2 or case['documents'][1][0] not in neighbors:
                reasons.append('sin_negativo_plausible')
            if reasons:
                exclusions.update(reasons)
                continue
            if graded:
                eligible_coverage[case['coverage_cell']] += 1
            eligible.append((case, held, neg))
    missing = sorted(set(coverage_grid()) - eligible_coverage.keys()) if graded else []
    for case, held, neg in (() if missing else eligible):
            target, planned = case['target'], case['planned']
            row = {}
            for policy in POLICIES:
                hits = emit(case, case['positive'], held, policy)
                errors = emit(case, case['negative'], neg, policy)
                row[policy] = Outcomes(target in hits, bool(errors), len(hits) + len(errors))
            rows.append(row)
            factors.append((*planned, '6-10' if target in held[5:10] else
                            '11-20' if target in held[10:20] else 'fuera_20'))
    curves = {}
    for index, name in enumerate(('solape_planeado', 'posicion', 'reformulacion', 'densidad', 'rango_base')):
        curves[name] = {str(level): {p: paired([r for r, f in zip(rows, factors) if f[index] == level], p)['counts']
                                    for p in POLICIES} for level in sorted({f[index] for f in factors})}
    if graded and not missing:
        for index, name in enumerate(('formulation_length', 'positive_coverage', 'negative_coverage')):
            values = [case['coverage_cell'][index] for case, _, _ in eligible]
            curves[name] = {str(level): {p: paired([r for r, v in zip(rows, values) if v == level], p)['counts']
                                         for p in POLICIES} for level in sorted(set(values))}
    return rows, dict(generated=len(cases), eligible=len(eligible), excluded=len(cases)-len(eligible),
                      exclusion_reasons=exclusions, planned_and_realized=cells, curves=curves,
                      coverage_precheck=planned_coverage, coverage_eligible={str(k): v for k, v in sorted(eligible_coverage.items())},
                      missing_coverage_cells=missing, aborted=bool(missing))


def main():
    from contextlib import redirect_stdout
    import json
    import os
    from pathlib import Path
    import sys
    from tempfile import TemporaryDirectory

    if sys.argv[1:] not in ([], ['--graded']):
        raise SystemExit('usage: evaluar_banco_desarrollo_rutas.py [--graded]')
    graded = sys.argv[1:] == ['--graded']
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    os.environ.update(BIORAG_NO_LOG='1', BIORAG_NLTK_AUTO_DOWNLOAD='0')
    with TemporaryDirectory(prefix='ruta-desarrollo-') as root, redirect_stdout(sys.stderr):
        development, summary = evaluate_partition(Path(root) / 'development.db', range(3), graded=graded)
        winner, reports = (None, {}) if summary['aborted'] else choose(development)
        report = dict(seed=SEED_GRADED if graded else 217031, synthetic_only=True, planned=550 if graded else 360,
                      development=summary, comparison=reports, candidate=winner, sealed=None)
        if winner:
            holdout, summary = evaluate_partition(Path(root) / 'sealed.db', range(3, 5), graded=graded)
            report['sealed'] = dict(summary=summary, comparison={} if summary['aborted'] else {p: paired(holdout, p) for p in POLICIES})
            report['sealed']['candidate_passes'] = None if summary['aborted'] else report['sealed']['comparison'][winner]['passes']
    print(json.dumps(report, sort_keys=True, default=str))


if __name__ == '__main__':
    main()
