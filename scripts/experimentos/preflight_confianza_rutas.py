"""Synthetic base-only preflight and one-shot development; never opens sealed data."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from itertools import product
import json
import math
import os
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.memory.correction_routes import route_cues

SEED = 217034
SCENARIOS = {'favorable': (3, 1), 'neutro': (2, 2), 'adverso': (1, 3)}
CELLS = tuple(product((4, 5, 6), SCENARIOS, ('dominante', 'sin_lider')))


def masks(length, scenario, family, *, stream=Random):
    rates = SCENARIOS[scenario]
    # Disjoint RNG states; neither sign consumes the other's draw sequence.
    return tuple(draw_mask(stream(f'{SEED}:{family}:{sign}'), length, rate)
                 for sign, rate in zip(('positive', 'negative'), rates))


def draw_mask(rng, length, rate):
    return tuple(rng.randrange(4) < rate for _ in range(length))


def generate_development():
    for cell, (length, scenario, traffic) in enumerate(CELLS):
        for replica in range(30):
            family = f'{cell}:{replica}'
            rng = Random(f'{SEED}:{family}:documents')
            words = [f'x{rng.getrandbits(64):016x}' for _ in range(32)]
            topic = words[0]
            failed = words[1:1 + length]
            success = words[8:11]
            positive_mask, negative_mask = masks(length, scenario, family)
            positive = [*words[11:14], *(w for w, keep in zip(failed, positive_mask) if keep)]
            negative = [*words[14:17], *(w for w, keep in zip(failed, negative_mask) if keep)]
            target, neighbor, other, fourth, fifth = (f'mem_{cell}_{replica}_{i}' for i in range(5))
            p_leads = traffic == 'dominante' and replica % 2 == 0
            n_leads = traffic == 'dominante' and replica % 2 == 1
            # The requested fact is expressed with different cues in the original;
            # independent base hits for the same topic may therefore be mistaken.
            documents = [(target, [topic, *success, words[22]]),
                         (neighbor, [topic, *negative, words[23]]),
                         (other, [topic, *(negative[:1] if n_leads else negative), words[24]]),
                         (fourth, [topic, *positive, words[25]]),
                         (fifth, [topic, *(positive[:1] if p_leads else positive), words[26]])]
            yield dict(cell=(length, scenario, traffic), family=family, target=target, neighbor=neighbor,
                       topic=topic, failed=' '.join(failed), success=' '.join(success),
                       positive=' '.join(positive), negative=' '.join(negative),
                       masks=(positive_mask, negative_mask), documents=documents)


def high_confidence(results, query):
    if len(results) < 2:
        return False
    top, second = results[:2]
    a, b = top[4], second[4]
    q = route_cues(query[:1024])
    return bool(q and all(isinstance(x, (float, int)) and math.isfinite(x) for x in (a, b))
                and a > 0 and a - b >= a / 5 and isinstance(top[1], str)
                and len(q & route_cues(top[1][:1024])) * 5 >= len(q) * 4)


def base_preflight(path, cases):
    from scripts.experimentos.medir_injerto_lexico import store

    generated = Counter(c['cell'] for c in cases)
    expected = dict.fromkeys(CELLS, 30)
    if generated != expected or len({c['family'] for c in cases}) != len(cases):
        raise ValueError('invalid development grid')
    coverage, confidence = Counter(), Counter()
    filtered_coverage, filtered_confidence = Counter(), Counter()
    eligible, excluded = Counter(), Counter()
    valid = []
    with store(path) as memory:
        def base(text):
            return memory.buscar_por_frase(text, limite=20, usar_inferencia=False,
                                           ignore_peso_sinaptico=True)[0]

        for case in cases:
            with memory.conn:
                memory.conn.execute('DELETE FROM largo_plazo')
                memory.conn.executemany('INSERT INTO largo_plazo(concepto,contenido,creado_en) VALUES (?,?,?)',
                                        [(node, ' '.join(tokens), 1735689600) for node, tokens in case['documents']])
            failed, success, positive, negative, context = (base(case[key]) for key in
                                                          ('failed', 'success', 'positive', 'negative', 'topic'))
            length, scenario, _ = case['cell']
            hits, high = [], []
            f = route_cues(case['failed'][:1024])
            if len(f) != length:
                raise ValueError('wrong realized formulation length')
            for i, (sign, page) in enumerate((('positive', positive), ('negative', negative))):
                hits.append(len(f & route_cues(case[sign][:1024])))
                if hits[-1] != sum(case['masks'][i]):
                    raise ValueError('coverage differs from generated mask')
                high.append(high_confidence(page, case[sign]))
                coverage[scenario, sign, f'{hits[-1]}/{length}'] += 1
                confidence[scenario, sign, high[-1]] += 1
            ids = lambda page: tuple(r[0] for r in page[:5])
            reasons = []
            if case['target'] in ids(failed): reasons.append('primera_ya_encuentra')
            if case['target'] not in ids(success): reasons.append('segunda_no_encuentra')
            if case['target'] in ids(positive): reasons.append('reservada_ya_encuentra')
            if case['neighbor'] not in ids(negative) or case['neighbor'] not in {r[0] for r in context}:
                reasons.append('vecino_no_verificable')
            if reasons:
                excluded.update(reasons)
                continue
            eligible[case['cell']] += 1
            for i, sign in enumerate(('positive', 'negative')):
                filtered_coverage[scenario, sign, f'{hits[i]}/{length}'] += 1
                filtered_confidence[scenario, sign, high[i]] += 1
            valid.append((case, ids(positive), ids(negative), high))
    stops = [f'cell_below_half:{cell}' for cell in CELLS if eligible[cell] < 15]
    for sign in ('positive', 'negative'):
        fractions = {key[2] for key in filtered_coverage if key[1] == sign}
        from fractions import Fraction
        values = [Fraction(f) for f in fractions]
        if not {'1/4', '2/5'} <= fractions or not all(any(p(v) for v in values) for p in
                (lambda x: x < Fraction(1, 2), lambda x: Fraction(1, 2) <= x < Fraction(2, 3),
                 lambda x: x >= Fraction(2, 3))):
            stops.append(f'coverage_missing:{sign}')
        if not all(any(key[1:] == (sign, h) for key in filtered_confidence) for h in (False, True)):
            stops.append(f'confidence_missing:{sign}')
    def nested(data):
        return {scenario: {sign: {str(k).lower(): n for (s, g, k), n in sorted(data.items())
                                 if (s, g) == (scenario, sign)} for sign in ('positive', 'negative')}
                for scenario in SCENARIOS}
    return valid, dict(generated=len(cases), eligible=len(valid), excluded=len(cases)-len(valid),
                       excluded_reasons=excluded, stops=stops, sealed_opened=False,
                       coverage_all=nested(coverage), confidence_all=nested(confidence),
                       coverage_eligible=nested(filtered_coverage), confidence_eligible=nested(filtered_confidence),
                       eligible_by_cell={str(cell): eligible[cell] for cell in CELLS})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, required=True, help='fresh local file for frozen eligible synthetic rows')
    args = parser.parse_args()
    if args.artifact.exists():
        parser.error('artifact already exists')
    os.environ.update(BIORAG_NO_LOG='1', BIORAG_NLTK_AUTO_DOWNLOAD='0')
    with TemporaryDirectory(prefix='confianza-rutas-') as root, redirect_stdout(sys.stderr):
        valid, report = base_preflight(Path(root) / 'base.db', list(generate_development()))
    if not report['stops']:
        with args.artifact.open('x') as out:
            json.dump(valid, out, sort_keys=True)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
