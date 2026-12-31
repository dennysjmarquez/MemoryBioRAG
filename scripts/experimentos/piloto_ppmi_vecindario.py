"""Arm B: positive PMI across strong graph edges, without lexical aliases or SVD."""
from collections import Counter, defaultdict
from contextlib import closing
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.experimentos.medir_injerto_lexico import backup

MIN_WEIGHT = .8
MAX_TERMS = 20
MAX_NEIGHBORS = 8


def terms(text):
    return tuple(dict.fromkeys(re.findall(r'[^\W\d_]{4,}', text[:512].casefold())))[:MAX_TERMS]


class Index:
    def __init__(self, conn):
        nodes = {n: (terms(t or ''), s) for n, t, s in conn.execute(
            'SELECT concepto,contenido,estado FROM largo_plazo')}
        pairs = defaultdict(Counter)
        left = Counter(); right = Counter(); total = 0
        for a,b in conn.execute('SELECT DISTINCT origen,destino FROM sinapsis WHERE peso>=?', (MIN_WEIGHT,)):
            if a not in nodes or b not in nodes or a == b:
                continue
            for src,dst in ((a,b),(b,a)):
                x,y = nodes[src][0],nodes[dst][0]
                total += len(x)*len(y)
                for term in x:
                    left[term] += len(y)
                    pairs[term].update(y)
                for term in y:
                    right[term] += len(x)
        postings = defaultdict(list)
        for node,(words,state) in sorted(nodes.items()):
            for word in words:
                if len(postings[word]) < MAX_NEIGHBORS:
                    postings[word].append((node,state))
        self.routes = {}
        for a, counts in pairs.items():
            weights = [(math.log(count*total/(left[a]*right[b])), b) for b,count in counts.items()
                       if a != b and count >= 2 and count*total > left[a]*right[b]]
            self.routes[a] = sorted(weights, key=lambda p:(-p[0],p[1]))[:MAX_NEIGHBORS]
        self.postings = postings

    def search(self, query, deep=False):
        cues = terms(query)[:8]
        support = defaultdict(dict)
        inspected = 0
        for a in cues:
            for weight,b in self.routes.get(a, ()):
                if b in cues:
                    continue
                for node,state in self.postings.get(b, ()):
                    inspected += 1
                    if deep or state == 'activo':
                        support[node][a] = max(support[node].get(a,0),weight)
        return sorted(support,key=lambda n:(-len(support[n]),-sum(support[n].values()),n)), inspected


def inject(conn):
    for i in range(100):
        a,b = f'fill_a_{i}', f'fill_b_{i}'
        conn.executemany("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')",
                         [(a,'qzvxw plmzx'),(b,'zkvzp vwqzx')])
        conn.execute('INSERT INTO sinapsis(origen,destino,peso) VALUES (?,?,?)',(a,b,.9))


def main():
    src = ROOT/'snapshots/qa_escape_qcr_20260811.db'
    cases = [json.loads(line) for line in (ROOT/'scripts/casos_qa_baseline_v1.jsonl').read_text().splitlines() if line.strip()]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'snapshot.db'; backup(src,path)
        with closing(sqlite3.connect(path)) as conn:
            original=Index(conn); inject(conn); augmented=Index(conn)
        overlaps=[]; changes=work=max_work=negative=0; samples=[[],[]]
        for case in cases:
            ranks=[]; counts=[]
            for j,idx in enumerate((original,augmented)):
                start=perf_counter_ns(); r,w=idx.search(case['query'],bool(case.get('deep')))
                samples[j].append((perf_counter_ns()-start)/1e6); ranks.append(r); counts.append(w)
            changes += ranks[0][:5]!=ranks[1][:5]; work += counts[0]!=counts[1]; max_work=max(max_work,*counts)
            target=case.get('concepto_esperado')
            if isinstance(target,str) and target in ranks[0]:
                overlaps.append((case,ranks[0].index(target)+1))
            if not target:
                negative+=bool(ranks[0])
        print(json.dumps(dict(cases=len(cases),top5_changed=changes,work_changed=work,
            max_inspections=max_work,p95_ms=[round(sorted(s)[int(.95*len(s))-1],4) for s in samples],
            shadow_hits=len(overlaps),shadow_top5=sum(rank<=5 for _,rank in overlaps), negatives_with_hits=negative)),flush=True)
        exclusive=exclusive_top5=0
        with ProcessPoolExecutor(max_workers=4) as executor:
            for i,(miss,new_top) in enumerate(executor.map(compare, ((src,case,rank) for case,rank in overlaps)),1):
                exclusive+=miss
                exclusive_top5+=new_top
                if i%10==0:
                    print('compared',i,'exclusive_pool',exclusive,'new_top5',exclusive_top5,flush=True)
        print(json.dumps(dict(compared=len(overlaps),exclusive_pool=exclusive,new_top5=exclusive_top5)))


def compare(args):
    from core.memory_store import SQLiteMemoryBioRAG
    src,case,rank=args
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'case.db'; backup(src,path)
        db=SQLiteMemoryBioRAG(str(path))
        try:
            db.last_todos=[]
            top,_=db.buscar_por_frase(case['query'],limite=5,ignore_peso_sinaptico=True,
                                     profundidad='profundo' if case.get('deep') else 'activos')
            target=case['concepto_esperado']; in_top=any(r[0]==target for r in top)
            return (not in_top and not any(r[1]==target for r in db.last_todos),rank<=5 and not in_top)
        finally:
            db.conn.close()


if __name__=='__main__':
    main()
