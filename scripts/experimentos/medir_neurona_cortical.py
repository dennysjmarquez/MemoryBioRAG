"""Local shadow replay. See docs/NEURONA_CORTICAL_SOMBRA.md for the case contract."""
import argparse
from collections import defaultdict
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
from core.ppmi_vectorizer import PPMISVD, _tokenizar

ARMS = ('modelo', '+ppmi', '+ejes', '+grafo')


def words(text):
    return re.findall(r'[^\W_]+', text.casefold())


def grams(text):
    return {w[i:i+3] for word in words(text) for w in [f'^{word}$'] for i in range(len(w)-2)}


def similarity(a, b):
    return len(a & b) / max(1, len(a | b))


def fit(pairs, width):
    """Pairwise hinge with L2; no validation examples or target IDs as features."""
    w = np.zeros(width)
    for _ in range(40):
        for positive, negative in pairs:
            delta = positive[:width] - negative[:width]
            w *= .999
            if w @ delta < .2:
                w += .1 * delta
    return w


class Signals:
    def __init__(self, conn):
        self.text = dict(conn.execute("SELECT concepto, COALESCE(contenido,'') FROM largo_plazo WHERE estado='activo' ORDER BY concepto"))
        self.ng = {n: grams(n + ' ' + text) for n,text in self.text.items()}
        corpus = [_tokenizar(n+' '+t) for n,t in self.text.items()]
        vocab = {w for doc in corpus for w in doc}
        self.ppmi = PPMISVD(dim=min(100, len(vocab)-1, len(corpus)-1))
        if self.ppmi.dim < 1:
            raise ValueError('Corpus insuficiente para PPMI')
        self.ppmi.entrenar(corpus)
        self.vectors = {n: self.vector(' '.join([n,t])) for n,t in self.text.items()}
        self.axes = defaultdict(set)
        for n,d in conn.execute('SELECT concepto, dimension_id FROM largo_plazo_dimensiones'):
            self.axes[n].add(d)
        self.edges = defaultdict(set)
        for a,b in conn.execute('SELECT origen,destino FROM sinapsis WHERE peso >= .8'):
            self.edges[a].add(b)
            self.edges[b].add(a)

    def vector(self, text):
        v, _, _ = self.ppmi.vector_documento(_tokenizar(text))
        return v / max(1e-12, np.linalg.norm(v))

    def matrix(self, query):
        q,c = grams(query['text']),grams(query.get('context',''))
        anchors = set(query.get('anchors', []))
        axes = set().union(*(self.axes.get(a, set()) for a in anchors))
        v = self.vector(query['text'])
        return np.array([[similarity(q,g), similarity(c,g), float(v @ self.vectors[n]),
                          similarity(axes,self.axes.get(n,set())),
                          similarity(anchors,self.edges.get(n,set()))] for n,g in self.ng.items()])


def ranked(nodes, matrix, w, floor):
    scores = matrix[:, :len(w)] @ w
    return [nodes[i] for i in np.argsort(-scores, kind='stable') if scores[i] > floor][:5]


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
    weights = [fit(pairs,i) for i in range(2,6)]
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
            start=perf_counter_ns()
            seeds,probes,inspected=overlay.search(query['text'],query.get('context',''))
            graft_ms=(perf_counter_ns()-start)/1e6
            start=perf_counter_ns()
            matrix=signals.matrix(query)
            feature_ms=(perf_counter_ns()-start)/1e6
            row=dict(kind=kind, base=base, pool_hit=target in pool, graft=list(seeds)[:5],
                     graft_pool_hit=target in seeds, metrics=dict(base_ms=base_ms, sql_ticks100=ticks,
                     graft_ms=graft_ms, probes=probes, graft_inspected=inspected,
                     model_feature_ms=feature_ms, model_inspected=len(nodes)), arms={})
            for arm,w in zip(ARMS,weights):
                start=perf_counter_ns()
                row['arms'][arm]=ranked(nodes,matrix,w,.05)
                row['metrics'][arm+'_rank_ms']=(perf_counter_ns()-start)/1e6
            row['target']=target
            rows.append(row)
    return dict(build_ms=build_ms,rows=rows)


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
    rows=results['original']['rows']
    summary={arm:dict(exclusive=sum(r['kind']=='heldout' and not r['pool_hit'] and not r['graft_pool_hit']
                                    and r['target'] in r['arms'][arm] for r in rows),
                      target_false_positives=sum(r['kind']=='negative' and r['target'] not in r['base']
                                                 and r['target'] in r['arms'][arm] for r in rows),
                      top5_changes={m:sum(a['arms'][arm]!=b['arms'][arm] for a,b in zip(rows,results[m]['rows']))
                                    for m in ('unrelated','collision')}) for arm in ARMS}
    print(json.dumps(dict(summary=summary,runs=results),ensure_ascii=False))


if __name__=='__main__':
    main()
