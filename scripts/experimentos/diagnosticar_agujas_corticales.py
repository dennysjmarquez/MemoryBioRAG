#!/usr/bin/env python3
"""Synthetic development bank: locate losses, without changing production."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory.correction_routes import route_cues
from core.memory.cortical_selector import BoundedIndex, Signals, fit

OPERATIONS = ('reindexacion', 'rotacion', 'restauracion', 'compactacion', 'verificacion',
              'sincronizacion', 'calibracion', 'exportacion')


class ObservedSignals(Signals):
    def matrix(self, query, nodes=None):
        matrix = super().matrix(query, nodes)
        self.observed = (list(nodes), matrix) if nodes is not None else None
        return matrix


def fixture(conn, split, count, collisions):
    conn.execute('CREATE TABLE largo_plazo(concepto, contenido, sinonimos, sustantivos_clave, estado)')
    bank = []
    for i in range(count):
        op = OPERATIONS[i % len(OPERATIONS)]
        site = f'{split}sitio{i:03}'
        node = f'{split}objetivo{i:03}'
        distractor = f'{split}vecino{i:03}'
        text = f'{op} del registro almacenado en {site}'
        rows = [(node, text, op, site),
                (distractor, f'{op} del registro alternativo en {split}otro{i:03}', op, '')]
        if collisions:
            rows.extend((f'{split}copia{i:03}_{j}', f'{op} registro alternativo', op, '') for j in range(3))
        conn.executemany("INSERT INTO largo_plazo VALUES (?,?,?,?,'activo')", rows)
        positive = dict(text=f'{op} registro', context=site)
        negative = dict(text=f'{op} registro', context=f'{split}ausente{i:03}')
        bank.append((node, distractor, positive, negative))
    return bank


def gate(signals, node, query):
    words = route_cues(query['text'])
    context = route_cues(query['context']) - words
    body = signals.body_words[node]
    return bool(words & (signals.signature_words[node] | body) and context & body)


def evaluate(signals, index, weights, bank, *, guard_first=False):
    cuts, counts = Counter(), Counter()
    maxima = dict(probes=0, posting_reads=0, inspected=0)
    for target, distractor, query, negative in bank:
        for positive, q in ((True, query), (False, negative)):
            scored, trace = [], dict(target=target)
            _, work = index.search(q, weights, 64, scored=scored, audit=trace)
            nodes, matrix = signals.observed
            ranked = sorted(zip(nodes, matrix @ weights), key=lambda item: (-item[1], item[0]))
            allowed = lambda item: item[1] > .30 and gate(signals, item[0], q)
            emitted = {node for node, _ in list(filter(allowed, ranked if guard_first else ranked[:5]))[:5]}
            for key in maxima:
                maxima[key] = max(maxima[key], work[key])
            counts['queries'] += 1
            counts['distractor_suggestions'] += distractor in emitted
            if not positive:
                counts['negative_suggestions'] += bool(emitted)
                continue
            counts['target_in_64'] += target in nodes
            counts['rescues'] += target in emitted
            if target in emitted:
                cut = 'emitted'
            elif target not in nodes:
                cut = ('candidate_budget' if trace['target_postings'] else 'posting_cap'
                       if trace['selected_target_probes'] else 'probe_budget'
                       if trace['eligible_target_probes'] else 'no_overlap')
            elif dict(ranked)[target] <= .30:
                cut = 'score'
            elif not gate(signals, target, q):
                cut = 'independent_evidence'
            else:
                cut = 'top5'
            cuts[cut] += 1
    return dict(counts, cuts=dict(cuts), work=maxima)


def run(train_count=128, test_count=128):
    with closing(sqlite3.connect(':memory:')) as train, closing(sqlite3.connect(':memory:')) as test:
        train_bank = fixture(train, 'train', train_count, False)
        train_signals = Signals(train, guard_copies=True)
        initial, _ = train_signals.pretrain(set())
        pairs = [train_signals.matrix(query, [node, distractor])
                 for node, distractor, query, _ in train_bank]
        fitted = fit(pairs, 4, initial=initial)
        bank = fixture(test, 'blind', test_count, True)
        signals = ObservedSignals(test, guard_copies=True)
        reference, _ = signals.pretrain(set())  # Production's unsupervised preparation.
        index = BoundedIndex(signals, hybrid=True)
        return dict(synthetic=True, training_pairs=len(pairs), heldout_episodes=len(bank),
                    copied_rows_excluded=len(signals.blocked_copies),
                    current=evaluate(signals, index, reference, bank),
                    guard_before_top5=evaluate(signals, index, reference, bank, guard_first=True),
                    supervised=evaluate(signals, index, fitted, bank, guard_first=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train', type=int, default=128)
    parser.add_argument('--test', type=int, default=128)
    args = parser.parse_args()
    if min(args.train, args.test) < 2:
        parser.error('At least two episodes per split are required')
    print(json.dumps(run(args.train, args.test), indent=2))
