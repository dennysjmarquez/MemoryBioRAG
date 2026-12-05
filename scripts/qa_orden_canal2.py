"""Separate synthetic check: rank gold edge destinations, with no private DB or sealed exams."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path
from time import perf_counter_ns
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory.anchor_c2 import _load, rank
from core.memory.synapses import obtener_asociaciones_enriquecidas
from comparar_qa_canal2 import comparar


def ejecutar(*, distractores=False, invertir=False, omitir_aguja=None):
    episodes = [json.loads(line) for line in Path(__file__).with_name(
        'casos_qa_intuicion_asociaciones_e1.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    _load()  # Exclude artifact import from warm timing.
    cases, timing = [], []
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
            CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, estado TEXT,
                peso_sinaptico REAL, contenido TEXT, sinonimos TEXT,
                sustantivos_clave_exactos TEXT, sustantivos_clave TEXT);
            CREATE TABLE sinapsis(origen TEXT,destino TEXT,peso REAL,tipo TEXT);
            CREATE INDEX sin_o ON sinapsis(origen);
            CREATE INDEX sin_d ON sinapsis(destino);
            CREATE TABLE largo_plazo_dimensiones(concepto TEXT,dimension_id INT);
            CREATE TABLE dimensiones_semanticas(id INT,name TEXT,tipo_id INT,auto_generada INT);
            CREATE TABLE tipos_dimension(id INT,nombre TEXT);
            CREATE TABLE concept_hub_bridges(hub_id TEXT,bridge_text TEXT);
        ''')
        store = SimpleNamespace(cursor=db.cursor())
        for ep in episodes:
            if not ep['positivo'] or not ep['aristas_gold']:
                continue
            db.execute('DELETE FROM sinapsis')
            db.execute('DELETE FROM largo_plazo')
            db.executemany("INSERT INTO largo_plazo VALUES (?, 'activo', 1, ?, '', NULL, ?)",
                           [(n['concepto'], n['contenido'], n['sustantivos_clave']) for n in ep['nodos']])
            # Equal weights isolate the effect of ordering rather than edge strength.
            edges = list(ep['aristas_gold'])
            if distractores:
                roots = list(dict.fromkeys(a for a, _ in edges))
                for j, root in enumerate(roots):
                    for k in range(6):
                        key = f'distractor_{j}_{k}'
                        text = ep['consultas'][0]['query'] + (
                            ' Nota de coordinación: queda pendiente confirmar el procedimiento.'
                            if ep['consultas'][0]['idioma'] == 'es' else
                            ' Coordination note: the procedure still needs confirmation.')
                        db.execute("INSERT INTO largo_plazo VALUES (?, 'activo', 1, ?, '', NULL, ?)",
                                   (key, text, ep['consultas'][0]['sustantivos_clave']))
                        edges.append((root, key))
            db.executemany("INSERT INTO sinapsis VALUES (?, ?, .8, 'co_semantica')",
                           reversed(edges) if invertir else edges)
            for i, (root, target) in enumerate(ep['aristas_gold']):
                captured = []
                def ordenar(root, pool):
                    order = rank(store.cursor, root, pool, omitir_aguja=omitir_aguja)
                    captured.extend(row['concepto'] for row in pool)
                    return order

                def medir(**options):
                    t = perf_counter_ns()
                    out = obtener_asociaciones_enriquecidas(store, [root], **options)
                    return [r['concepto'] for r in out[root]], (perf_counter_ns() - t) / 1e6

                h, th = medir()
                e, te = medir(estable_por_raiz=True)
                a, ta = medir(ordenar_candidatos=ordenar)
                if not captured:
                    raise RuntimeError('No se observó inferencia del ancla para una raíz con aristas')
                case_id = f"{ep['episode_id']}:{i}"
                incident = db.execute('SELECT count(*) FROM sinapsis WHERE origen=? OR destino=?', (root, root)).fetchone()[0]
                cases.append(dict(id=case_id, idioma=ep['consultas'][0]['idioma'], objetivo=target,
                                  elegibles=captured, historico=h, estable=e, ancla=a))
                timing.append(dict(id=case_id, raices=1, aristas_incidentes=incident,
                                   historico_ms=th, estable_ms=te, ancla_ms=ta))
    return dict(alcance='Motor SQLite sintético; aristas gold; no mide MCP ni promoción',
                distractores=distractores, insercion_inversa=invertir, omitir_aguja=omitir_aguja,
                metricas=comparar(cases), capturas=cases, latencia=timing)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--distractores', action='store_true')
    p.add_argument('--invertir', action='store_true')
    args = p.parse_args()
    print(json.dumps(ejecutar(distractores=args.distractores, invertir=args.invertir),
                     ensure_ascii=False, indent=2))
