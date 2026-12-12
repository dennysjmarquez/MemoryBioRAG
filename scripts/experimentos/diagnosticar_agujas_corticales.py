#!/usr/bin/env python3
"""Synthetic development bank: locate losses, without changing production."""
import argparse
from collections import Counter
from contextlib import closing
import json
import re
from pathlib import Path
import sqlite3
from statistics import median
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory.correction_routes import route_cues
from core.memory.cortical_selector import BoundedIndex, Signals, fit, grams, similarity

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


def evaluate(signals, index, weights, bank, *, guard_first=False, context_reserve=0):
    cuts, counts = Counter(), Counter()
    maxima = dict(probes=0, posting_reads=0, inspected=0)
    for target, distractor, query, negative in bank:
        for positive, q in ((True, query), (False, negative)):
            scored, trace = [], dict(target=target)
            _, work = index.search(q, weights, 64, scored=scored, audit=trace, context_reserve=context_reserve)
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


DOC_CASES = (
    ('ACTUALIZACIONES_Y_CICLO_DE_VIDA', 'Integridad y política de backups', 'Secuencia de aplicación',
     'qué copias se conservan cuando una actualización falla', 'backup', 'cómo recuperar mensajes eliminados'),
    ('ACTUALIZACIONES_Y_CICLO_DE_VIDA', 'Identidad aplicada y chequeo read-only', 'MCP y notificación',
     'distinguir el commit instalado del aplicado a la base', 'esquema', 'cómo se resuelve una dirección DNS'),
    ('ACTUALIZACIONES_Y_CICLO_DE_VIDA', 'MCP y notificación', 'Ayuda del updater',
     'cómo se entera un agente de una actualización disponible', 'MCP', 'cómo revocar una sugerencia ya aprendida'),
    ('RUTAS_CORRECCION', 'Abrir secciones y comprobar cobertura declarada', 'Cobertura fijada por el operador',
     'qué se comprueba antes de dar por respaldado un fragmento', 'evidencia', 'cómo aplicar un parche binario'),
    ('RUTAS_CORRECCION', 'Preparación opcional mediante lifecycle', 'Entrada CLI instalada',
     'cómo se inicializan las tablas experimentales sin tocar la base viva', 'respaldo', 'cómo rotar un certificado TLS'),
    ('RUTAS_CORRECCION', 'Episodios latentes en MCP local', 'Guardia de ambigüedad (sombra)',
     'cuándo puede aprender de una reformulación y una vinculación', 'agente', 'qué convierte una correlación en causalidad'),
)


def margin_table(signals, weights, bank, bodies, *, passages=False):
    """Exhaustive diagnostic ceiling; unlabeled competitors aren't known negatives."""
    nodes = list(signals.text)
    windows = {}
    if passages:
        for node in nodes:
            tokens = bodies[node].split()
            starts = range(0, max(1, len(tokens) - 40), 40)
            windows[node] = [grams(' '.join(tokens[i:i+80])) for i in starts]

    def scores(query):
        matrix = signals.matrix(query, nodes)
        if passages:
            q, c = grams(query['text']), grams(query['context'])
            # Both body signals must be supported by the same passage.
            for i, node in enumerate(nodes):
                candidates = [(similarity(q, part), similarity(c, part)) for part in windows[node]]
                matrix[i, 1], matrix[i, 3] = max(candidates, key=lambda x: weights[1]*x[0] + weights[3]*x[1])
        return dict(zip(nodes, map(float, matrix @ weights)))

    distributions = {key: [] for key in ('target', 'labeled_distractor', 'best_other', 'negative_best',
                                          'margin_labeled', 'margin_best_other')}
    rows = []
    for i, (node, distractor, query, negative) in enumerate(bank, 1):
        p, n = scores(query), scores(negative)
        if node not in p or distractor not in p:
            rows.append(dict(case=i, excluded_by_copy_guard=True))
            continue
        target, decoy = p[node], p[distractor]
        best = max(value for key, value in p.items() if key != node)
        values = dict(target=target, labeled_distractor=decoy, best_other=best, negative_best=max(n.values()),
                      margin_labeled=target-decoy, margin_best_other=target-best)
        for key, value in values.items():
            distributions[key].append(value)
        rows.append(dict(case=i, **values))
    return dict(rows=rows, groups={k: dict(n=len(v), min=min(v), median=median(v), max=max(v), values=sorted(v))
                                  for k, v in distributions.items() if v})


def run_docs():
    """Developer-authored queries on checked-in docs, not a blind real benchmark."""
    root = Path(__file__).resolve().parents[2] / 'docs'
    with closing(sqlite3.connect(':memory:')) as conn:
        conn.execute('CREATE TABLE largo_plazo(concepto, contenido, sinonimos, sustantivos_clave, estado)')
        ids = {}
        for name in sorted({case[0] for case in DOC_CASES} | {'PROTOTIPO_PERSPECTIVA_TEMPORAL', 'NEURONA_CORTICAL_SOMBRA'}):
            text = (root / f'{name}.md').read_text(encoding='utf-8')
            sections = re.split(r'^#{2,6} (.+)$', text, flags=re.M)
            for title, content in zip(sections[1::2], sections[2::2]):
                node = f'seccion_{len(ids):03}'
                ids[name, title.strip()] = node
                conn.execute("INSERT INTO largo_plazo VALUES (?,?,?,?,'activo')", (node, content.strip(), title, ''))
        bank = [(ids[name, title], ids[name, distractor], dict(text=query, context=context),
                 dict(text=negative, context=context)) for name, title, distractor, query, context, negative in DOC_CASES]
        bodies = dict(conn.execute('SELECT concepto, contenido FROM largo_plazo'))
        signals = ObservedSignals(conn, guard_copies=True)
        weights, _ = signals.pretrain(set())
        index = BoundedIndex(signals, hybrid=True)
        # Offline ceiling: what would happen if the correct ID reached the scorer?
        oracle = Counter()
        for node, _, query, _ in bank:
            if node not in signals.text:
                oracle['excluded_copy'] += 1
                continue
            score = float((signals.matrix(query, [node]) @ weights)[0])
            evidence = gate(signals, node, query)
            oracle['passes_score'] += score > .30
            oracle['passes_independent_evidence'] += evidence
            oracle['passes_both'] += score > .30 and evidence
        return dict(margins=dict(full=margin_table(signals, weights, bank, bodies),
                                 passages=margin_table(signals, weights, bank, bodies, passages=True)),
                    oracle_target_checks=dict(oracle), bank='public_docs_development', episodes=len(bank), sections=len(ids),
                    current=evaluate(signals, index, weights, bank),
                    guard_before_top5=evaluate(signals, index, weights, bank, guard_first=True),
                    reserved_context=evaluate(signals, index, weights, bank, guard_first=True, context_reserve=8))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train', type=int, default=128)
    parser.add_argument('--test', type=int, default=128)
    parser.add_argument('--docs', action='store_true', help='Evaluate varied questions on checked-in documentation')
    args = parser.parse_args()
    if min(args.train, args.test) < 2:
        parser.error('At least two episodes per split are required')
    print(json.dumps(run_docs() if args.docs else run(args.train, args.test), indent=2))
