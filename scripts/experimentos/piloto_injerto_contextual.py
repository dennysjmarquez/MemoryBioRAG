"""Arm A: contextual graft overlay, no changes to BioRAG's normal ranking."""
from itertools import islice
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.experimentos.medir_injerto_lexico import backup, fixture, measure, store
from core.lexical_learning import ensenar_expresion, normalizar_expresion

MAX_TOKENS = 24
MAX_CANDIDATES = 8


def tokens(text):
    return normalizar_expresion(text[:512]).split()[:MAX_TOKENS]


class ContextOverlay:
    def __init__(self, db):
        # Index build is offline. Only the taught phrase is accepted in this arm.
        postings = {}
        for form, node, content in db.conn.execute('''
            SELECT e.expression_surface, e.canonical_concept, lp.contenido
            FROM lexical_learning_episode e JOIN largo_plazo lp ON lp.concepto=e.canonical_concept
            WHERE e.state IN ('explicit','consolidated') AND lp.estado='activo'
            ORDER BY e.confidence DESC, e.canonical_concept
        '''):
            alias = tuple(tokens(form))
            if not alias or len(alias) > 4:
                continue
            for cue in set(tokens(content)) - set(alias):
                if len(cue) >= 5:
                    nodes = postings.setdefault((alias, cue), [])
                    if len(nodes) < MAX_CANDIDATES and node not in nodes:
                        nodes.append(node)
        self.postings = postings

    def search(self, query, context=''):
        words = tokens(query)
        evidence = {}
        probes = inspected = 0
        external = set(tokens(context))
        for i in range(len(words)):
            for j in range(i + 1, min(i + 4, len(words)) + 1):
                alias = tuple(words[i:j])
                cues = sorted((set(words) | external) - set(alias))
                for cue in cues:
                    if len(cue) < 5:
                        continue
                    probes += 1
                    for node in islice(self.postings.get((alias, cue), ()), MAX_CANDIDATES - inspected):
                        inspected += 1
                        evidence.setdefault(node, []).append(cue)
                    if inspected == MAX_CANDIDATES:
                        return evidence, probes, inspected
        return evidence, probes, inspected


def main():
    with TemporaryDirectory(prefix='biorag-context-graft-') as directory:
        tmp = Path(directory)
        src = tmp / 'source.db'
        case = fixture(src)[0]
        target, phrase = case['target'], case['expression']
        queries = [(q['text'], '') for q in case['queries']]
        queries += [('sin capacidad', 'almacenamiento'),
                    ('el almacenamiento se quedó sin capacidad', '')]
        baselines = {}
        for i, (query, _) in enumerate(queries):
            path = tmp / f'baseline-{i}.db'
            backup(src, path)
            with store(path) as db:
                baselines[query] = measure(db, query, target)['top5']
        for collision in (0, 32):
            path = tmp / f'overlay-{collision}.db'
            backup(src, path)
            with store(path) as db:
                assert ensenar_expresion(db, phrase, target, state='explicit')['ok']
                for k in range(collision):
                    node = f'context_filler_{k:02d}'
                    db.conn.execute("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')",
                                    (node, 'batería circuito voltaje recarga'))
                    assert ensenar_expresion(db, phrase, node, state='explicit')['ok']
                overlay = ContextOverlay(db)
            for query, context in queries:
                start = perf_counter_ns()
                evidence, probes, inspected = overlay.search(query, context)
                delta = (perf_counter_ns() - start) / 1e6
                base = baselines[query]
                top5 = (base + [node for node in evidence if node not in base])[:5]
                print(json.dumps(dict(collisions=collision, query=query, context=context,
                                      target_top5=target in top5, top5=top5, probes=probes,
                                      inspected=inspected, evidence=evidence, ms=round(delta, 4)), ensure_ascii=False))


if __name__ == '__main__':
    main()
