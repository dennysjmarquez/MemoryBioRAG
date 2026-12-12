"""Pilot on the three existing EXP-Q cases; no training or production writes."""
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.test_abismo_lexico import CASOS_ABISMO_LEXICO, SQLiteMemoryBioRAG


def tokens(text):
    return set(re.findall(r'[^\W\d_]{4,}', text.casefold()))


def run(db, case):
    query = case['query']
    expected = case['nodo_esperado']
    start = time.perf_counter()
    roots, _ = db.buscar_por_frase(query, context_window=0, limite=10)
    _, pool = db.expandir_contexto_vecinos(roots, depth=2)
    assert db.conn.execute('SELECT 1 FROM largo_plazo WHERE concepto=?', (expected,)).fetchone()
    start_selector = time.perf_counter()
    q = tokens(query)
    annotations = [(row, tokens(row[0]) | tokens(str(row[1]))) for row in pool]
    df = {word: sum(word in terms for _, terms in annotations) for word in q}

    def unit(item):
        row, terms = item
        coverage = sum(math.log1p(len(pool) / (1 + df[word])) for word in q & terms)
        # Linear neuron before sigmoid (monotone); weights fixed, not fitted.
        return float(row[4]) + 0.15 * coverage / max(1, len(q))

    rescues = [row for row, _ in sorted(annotations, key=unit, reverse=True)]
    rank = lambda rows: next((i for i, row in enumerate(rows, 1) if row[0] == expected), None)
    print(case['id'], 'primaria=', rank(roots), 'BFS=', rank(pool), 'neurona=', rank(rescues),
          'pool=', len(pool), 'motor_ms=', round((start_selector-start)*1000, 2),
          'selector_ms=', round((time.perf_counter()-start_selector)*1000, 2))


if __name__ == '__main__':
    os.environ['BIORAG_NO_LOG'] = '1'
    with tempfile.TemporaryDirectory(prefix='biorag-puentes-') as tmp:
        for i, case in enumerate(CASOS_ABISMO_LEXICO):
            path = Path(tmp) / f'{i}.db'
            with sqlite3.connect((ROOT / 'snapshots/qa_escape_qcr_20260811.db').as_uri()+'?mode=ro', uri=True) as src:
                with sqlite3.connect(path) as dest:
                    src.backup(dest)
            db = SQLiteMemoryBioRAG(str(path))
            try:
                run(db, case)
            finally:
                db.conn.close()
