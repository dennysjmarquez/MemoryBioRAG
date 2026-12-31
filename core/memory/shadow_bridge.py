"""Offline-built, bounded Concept Hub / graph retrieval. Not called by the engine."""
from collections import defaultdict
from itertools import islice
import re

MAX_CUES = 8
MAX_CHARS = 512
MAX_PER_LIST = 8
MAX_LISTS = 16
MAX_INSPECTED = 128


def cues(text):
    return tuple(dict.fromkeys(re.findall(r'[^\W\d_]{3,}', text[:MAX_CHARS].casefold())))[:MAX_CUES]


class ShadowBridge:
    def __init__(self, conn):
        # Offline build can read O(N + E + H) rows; never run it per query.
        self.states = dict(conn.execute('SELECT concepto, estado FROM largo_plazo'))
        postings = defaultdict(set)
        for text, node in conn.execute('''SELECT b.bridge_text, h.canonical_node
                FROM concept_hub_bridges b JOIN concept_hubs h USING (hub_id)'''):
            if node in self.states:
                for cue in cues(text):
                    postings[cue].add(node)
        self.postings = {cue: tuple(sorted(nodes)[:MAX_PER_LIST]) for cue, nodes in postings.items()}
        edges = defaultdict(list)
        for src, dst, weight in conn.execute('SELECT origen,destino,peso FROM sinapsis'):
            if src in self.states and dst in self.states and src != dst:
                edges[src].append((float(weight or 0), dst))
        self.edges = {src: tuple(dst for _, dst in sorted(rows, key=lambda row: (-row[0], row[1]))[:MAX_PER_LIST])
                      for src, rows in edges.items()}

    def search(self, query, *, deep=False):
        terms = cues(query)
        evidence = defaultdict(lambda: defaultdict(set))
        lists = inspected = 0
        seeds = []

        def add(node, cue, route):
            if deep or self.states[node] == 'activo':
                evidence[node][cue].add(route)

        for cue in terms:
            lists += 1
            for node in self.postings.get(cue, ()):
                inspected += 1
                add(node, cue, 'hub')
                seeds.append((cue, node))
        # Round-robin by posting rank, then cue, so one cue cannot consume all lists.
        seeds.sort(key=lambda pair: (self.postings[pair[0]].index(pair[1]), terms.index(pair[0])))
        for cue, seed in islice(seeds, MAX_LISTS - lists):
            lists += 1
            for node in self.edges.get(seed, ()):
                inspected += 1
                add(node, cue, 'hub→' + seed + '→grafo')
        assert inspected <= MAX_INSPECTED
        ordered = sorted(evidence, key=lambda n: (-len(evidence[n]),
                         -sum('hub' in routes for routes in evidence[n].values()), n))
        return {'candidates': [{'id': n, 'supports': {k: sorted(v) for k, v in evidence[n].items()},
                                'missing': [k for k in terms if k not in evidence[n]]} for n in ordered],
                'lists': lists, 'inspected': inspected}
