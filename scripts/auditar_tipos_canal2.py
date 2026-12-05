"""Audit graph type counts read-only and exercise manual priority on synthetic data."""
import argparse
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

from qa_orden_canal2 import obtener_asociaciones_enriquecidas


def sonda_prioridad():
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
            CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, estado TEXT,
                peso_sinaptico REAL, contenido TEXT);
            CREATE TABLE sinapsis(origen TEXT,destino TEXT,peso REAL,tipo TEXT);
        ''')
        keys = ['raiz', 'pista', 'ensayo', 'desconocido'] + [f'm{i}' for i in range(5)]
        db.executemany("INSERT INTO largo_plazo VALUES (?, 'activo', 1, '')", [(k,) for k in keys])
        db.executemany("INSERT INTO sinapsis VALUES ('raiz', ?, .8, ?)",
                       [('pista','co_semantica'), ('ensayo','test'), ('desconocido','tipo_nuevo')])
        store = SimpleNamespace(cursor=db.cursor())
        def visibles(**options):
            rows = obtener_asociaciones_enriquecidas(store, ['raiz'], **options)['raiz']
            return [dict(concepto=r['concepto'], tipo=r['tipo_sinapsis']) for r in rows]
        sin_manual = visibles(estable_por_raiz=True)
        db.executemany("INSERT INTO sinapsis VALUES ('raiz', ?, .8, 'manual')", [(f'm{i}',) for i in range(5)])
        # Controlled scoring surrogate puts the clue first among all edges;
        # inserting the manual priority is the only change between callbacks.
        def orden(prioridad):
            return lambda _, pool: sorted(range(len(pool)), key=lambda i: (
                prioridad and pool[i]['tipo_sinapsis'] not in ('manual', 'manual_v7'),
                pool[i]['concepto'] != 'pista', i))
        return dict(tipos_visibles=sin_manual, sin_prioridad=visibles(ordenar_candidatos=orden(False)),
                    con_prioridad=visibles(ordenar_candidatos=orden(True)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, default=Path(__file__).resolve().parents[1] /
                   'snapshots/qa_escape_qcr_20260811.db')
    args = p.parse_args()
    with sqlite3.connect(args.snapshot.resolve().as_uri() + '?mode=ro', uri=True) as db:
        counts = dict(db.execute('''
            SELECT s.tipo, count(*) FROM sinapsis s WHERE s.peso >= .5
            AND s.origen <> s.destino AND EXISTS (SELECT 1 FROM largo_plazo l
                WHERE l.concepto IN (s.origen,s.destino) AND l.estado='activo')
            GROUP BY s.tipo ORDER BY count(*) DESC
        '''))
    print(json.dumps(dict(filas_arista_antes_de_deduplicar=counts, sonda_sintetica=sonda_prioridad()), indent=2))


if __name__ == '__main__':
    main()
