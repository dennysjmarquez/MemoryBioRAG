"""Offline candidate ceiling: bypass SDM gate without altering production."""
import argparse
from pathlib import Path
import sqlite3
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.memory_store import SQLiteMemoryBioRAG
from core.sdm import rescatar_fallback_sdm
from scripts.test_abismo_lexico import CASOS_ABISMO_LEXICO


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    src = parser.parse_args().database.resolve()
    cases = [(c['id'], c['query'], c['nodo_esperado']) for c in CASOS_ABISMO_LEXICO]
    cases += [('negative-1', 'receta de sopa lunar', None),
              ('negative-2', 'alquiler de ballenas cuánticas', None)]
    with tempfile.TemporaryDirectory() as tmp:
        for i, (label, query, target) in enumerate(cases):
            dest = Path(tmp) / f'{i}.db'
            with sqlite3.connect(src.as_uri() + '?mode=ro', uri=True) as a, sqlite3.connect(dest) as b:
                a.backup(b)
            db = SQLiteMemoryBioRAG(str(dest))
            try:
                db.last_todos = []
                ranked, _ = db.buscar_por_frase(query, limite=5, ignore_peso_sinaptico=True)
                pool = {r[1] for r in db.last_todos}
                top = {r[0] for r in ranked}
                loose = rescatar_fallback_sdm(db, query, limite=40, sim_min=0)
                default = rescatar_fallback_sdm(db, query, limite=40, sim_min=0.22)
                rank = next((i for i, hit in enumerate(loose, 1) if hit['concepto'] == target), None)
                print(label, 'baseline_pool=', target in pool, 'baseline_top5=', target in top,
                      'sdm_rank=', rank, 'sdm_count=', len(default), 'loose_count=', len(loose),
                      'sdm_target=', any(r['concepto'] == target for r in default),
                      'indexed=', db.conn.execute('SELECT count(*) FROM nodos_sdm').fetchone()[0])
            finally:
                db.conn.close()


if __name__ == '__main__':
    main()
