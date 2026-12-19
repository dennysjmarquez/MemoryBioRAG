"""Run all canonical inputs through the shadow bridge and an inert-memory stress test."""
import json
from pathlib import Path
import sqlite3
import statistics
import sys
import time
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.memory.shadow_bridge import ShadowBridge


def add_connected_filler(conn):
    nodes = [f'inerte_prueba_{i:04d}' for i in range(1000)]
    conn.executemany("INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')",
                     [(node, 'qzvxw plmzx') for node in nodes])
    conn.executemany('INSERT INTO concept_hubs(hub_id,canonical_node) VALUES (?,?)',
                     [(node, node) for node in nodes])
    conn.executemany('INSERT INTO concept_hub_bridges(hub_id,bridge_text) VALUES (?,?)',
                     [(node, 'qzvxw plmzx') for node in nodes])
    conn.executemany('INSERT INTO sinapsis(origen,destino,peso) VALUES (?,?,?)',
                     [(node, nodes[(i + 1) % len(nodes)], 0.8) for i, node in enumerate(nodes)])


def compare_overlap(src, cases):
    from core.memory_store import SQLiteMemoryBioRAG
    rows = []
    with tempfile.TemporaryDirectory(prefix='biorag-shadow-delta-') as tmp:
        for case, shadow_rank in cases:
            path = Path(tmp) / f"{case['id']}.db"
            with sqlite3.connect(src.as_uri() + '?mode=ro', uri=True) as original, sqlite3.connect(path) as copy:
                original.backup(copy)
            db = SQLiteMemoryBioRAG(str(path))
            try:
                target = case['concepto_esperado']
                depth = 'profundo' if case.get('deep') or case['categoria'] == 'dormido' else 'activos'
                db.last_todos = []
                start = time.perf_counter()
                results, _ = db.buscar_por_frase(case['query'], profundidad=depth, limite=5,
                                                  ignore_peso_sinaptico=True)
                elapsed = (time.perf_counter() - start) * 1000
                top = [r[0] for r in results]
                rows.append(dict(id=case['id'], shadow_rank=shadow_rank,
                                 baseline_pool=any(r[1] == target for r in db.last_todos),
                                 baseline_top5=target in top, baseline_ms=round(elapsed, 3)))
            finally:
                db.conn.close()
    print(json.dumps(dict(overlap_cases=rows,
                          new_pool=sum(not r['baseline_pool'] and not r['baseline_top5'] for r in rows),
                          new_top5=sum(r['shadow_rank'] <= 5 and not r['baseline_top5'] for r in rows)), indent=2))


def main():
    src = ROOT / 'snapshots/qa_escape_qcr_20260811.db'
    with sqlite3.connect(src.as_uri() + '?mode=ro', uri=True) as original, sqlite3.connect(':memory:') as copy:
        original.backup(copy)
        before = ShadowBridge(copy)
        add_connected_filler(copy)
        after = ShadowBridge(copy)
    cases = [json.loads(line) for line in (ROOT / 'scripts/casos_qa_baseline_v1.jsonl').open() if line.strip()]
    overlap = []
    timing = [[], []]
    changed = hits = top5 = no_target = no_target_hits = max_nodes = max_lists = work_changed = 0
    for i, case in enumerate(cases):
        results = [None, None]
        for j in (range(2) if i % 2 == 0 else (1, 0)):
            start = time.perf_counter_ns()
            results[j] = (before, after)[j].search(case['query'], deep=bool(case.get('deep')))
            timing[j].append((time.perf_counter_ns() - start) / 1e6)
        a, b = results
        ranks = [r['id'] for r in a['candidates']]
        changed += a['candidates'][:5] != b['candidates'][:5]
        work_changed += (a['inspected'], a['lists']) != (b['inspected'], b['lists'])
        max_nodes = max(max_nodes, a['inspected']); max_lists = max(max_lists, a['lists'])
        expected = case.get('concepto_esperado')
        if not expected:
            no_target += 1; no_target_hits += bool(ranks)
        elif isinstance(expected, str):
            hits += expected in ranks; top5 += expected in ranks[:5]
            if expected in ranks:
                overlap.append((case, ranks.index(expected) + 1))
    print(json.dumps(dict(cases=len(cases), inert_added=1000, changed_top5=changed,
                          changed_work=work_changed, max_nodes=max_nodes, max_lists=max_lists,
                          shadow_target_pool=hits, shadow_target_top5=top5,
                          unspecified_target=no_target, unspecified_target_with_candidates=no_target_hits,
                          p50_ms=[round(statistics.median(t), 5) for t in timing],
                          p95_ms=[round(sorted(t)[int(.95*len(t))-1], 5) for t in timing]), indent=2))

    if "--compare" in sys.argv:
        compare_overlap(src, overlap)


if __name__ == '__main__':
    main()
