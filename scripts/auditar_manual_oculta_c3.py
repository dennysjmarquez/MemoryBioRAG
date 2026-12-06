"""Exploratory comparison of masked manual edges; prints aggregates only."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory.anchor_c2 import rank
from core.memory.synapses import obtener_asociaciones_enriquecidas
from comparar_qa_canal2 import comparar


def auditar(path):
    with sqlite3.connect(':memory:') as db:
        source = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        try:
            source.backup(db)
        finally:
            source.close()
        store = SimpleNamespace(cursor=db.cursor())
        by_root = {}
        for root, a, b, w, kind in db.execute('''
            SELECT l.concepto,s.origen,s.destino,s.peso,s.tipo FROM sinapsis s
            JOIN largo_plazo l ON l.concepto IN (s.origen,s.destino)
            JOIN largo_plazo v ON v.concepto=CASE WHEN l.concepto=s.origen THEN s.destino ELSE s.origen END
            WHERE l.estado='activo' AND v.estado='activo' AND s.origen<>s.destino AND s.peso>=.5
            ORDER BY l.concepto,s.origen,s.destino
        '''):
            by_root.setdefault(root, []).append((a,b,w,kind))
        results = []
        for kind in ('co_ocurrencia','co_semantica','pmi_hebbiano'):
            for neutral in (False, True):
                cases = []
                for root, edges in by_root.items():
                    manual = [e for e in edges if e[3] in ('manual','manual_v7')]
                    if len(manual) != 1 or len({b if a == root else a for a,b,_,_ in edges}) < 8:
                        continue
                    a,b,w,_ = manual[0]
                    target = b if a == root else a
                    if neutral:
                        w = sorted(e[2] for e in edges)[len(edges)//2]
                    db.execute('SAVEPOINT mask')
                    try:
                        db.execute('UPDATE sinapsis SET tipo=?,peso=? WHERE origen=? AND destino=?',(kind,w,a,b))
                        pool = []
                        def scorer(r, candidates):
                            order = rank(store.cursor,r,candidates)
                            pool.extend(c['concepto'] for c in candidates)
                            return order
                        def top(**kwargs):
                            return [x['concepto'] for x in obtener_asociaciones_enriquecidas(store,[root],**kwargs)[root]]
                        h, s, c = top(), top(estable_por_raiz=True), top(ordenar_candidatos=scorer)
                        if not pool or target not in pool:
                            raise RuntimeError('No se verificó inferencia o elegibilidad del objetivo')
                        cases.append(dict(id=str(len(cases)),idioma='no_etiquetado',objetivo=target,
                                          elegibles=pool,historico=h,estable=s,ancla=c))
                    finally:
                        db.execute('ROLLBACK TO mask')
                        db.execute('RELEASE mask')
                summary = comparar(cases)['no_etiquetado']
                summary.pop('casos')
                summary['cambios'] = {k:{name:len(ids) for name,ids in v.items()} for k,v in summary['cambios'].items()}
                results.append(dict(tipo=kind, peso_neutral=neutral, **summary))
        return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('db', type=Path)
    print(json.dumps(auditar(parser.parse_args().db), indent=2))
