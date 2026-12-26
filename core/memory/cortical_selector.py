"""Cortical replay selector: bounded queries on a prebuilt local snapshot.

Building the snapshot scans active rows and is intentionally separate from search.
This module does not index on demand or write routes to the memory database.
"""
from collections import Counter
import re
import hashlib
import unicodedata

import numpy as np

WIDTH = 4
MIN_SCORE = .05  # Historical replay default; the calibrated hybrid arm uses .30.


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
    def __init__(self, conn, *, guard_copies=False):
        rows = conn.execute("""SELECT concepto, COALESCE(contenido,''), COALESCE(sinonimos,''),
                               COALESCE(sustantivos_clave,'') FROM largo_plazo
                               WHERE estado='activo' ORDER BY concepto""")
        self.text = {}
        self.signatures = {}
        self.signature_words = {}
        self.body_words = {}
        fingerprints = {}
        if guard_copies:
            from core.memory.correction_routes import route_cues
        for node, content, synonyms, nouns in rows:
            if guard_copies:
                normalized = ' '.join(unicodedata.normalize('NFC', content).casefold().split())
                if normalized:
                    fingerprints[node] = hashlib.sha256(normalized.encode()).digest()
                self.body_words[node] = route_cues(content)
            self.text[node] = grams(content)
            signature = f'{node} {synonyms} {nouns}'
            self.signatures[node] = grams(signature)
            self.signature_words[node] = set(words(signature))
        frequencies = Counter(fingerprints.values())
        self.blocked_copies = {node for node, key in fingerprints.items() if frequencies[key] > 1}
        for node in self.blocked_copies:
            for mapping in (self.text, self.signatures, self.signature_words, self.body_words):
                del mapping[node]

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
    MAX_CANDIDATES = 64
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

    def search(self, query, weights, budget, audit=None, scored=None, *, context_reserve=0):
        budget = min(int(budget), self.MAX_CANDIDATES)
        if budget < 1:
            raise ValueError('Candidate budget must be positive')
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
        if context_reserve:
            # Experimental only: reserve existing probe slots, never add slots.
            context_only = grams(' '.join(sorted(set(words(probe['context'])) - set(words(probe['text']))))) - inputs[0]
            reserved_context = sorted((k for k in priorities if k[0] != 2 and k[1] in context_only),
                                      key=lambda k: (-priorities[k], k))[:min(context_reserve, self.MAX_CUES-len(exact))]
            remaining = sorted((k for k in priorities if k[0] != 2 and k not in reserved_context),
                               key=lambda k: (-priorities[k], k))
            cues = (exact + reserved_context + remaining)[:self.MAX_CUES]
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
