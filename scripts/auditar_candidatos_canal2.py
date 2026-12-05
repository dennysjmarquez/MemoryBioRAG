"""Sonda de solo lectura del comportamiento manual, sobre SQLite en memoria."""
import json
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory.synapses import obtener_asociaciones_enriquecidas


def medir(invertir=False, ruido=0, estable=False, ordenar=None):
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
            CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, estado TEXT,
                peso_sinaptico REAL, contenido TEXT);
            CREATE TABLE sinapsis(origen TEXT, destino TEXT, peso REAL, tipo TEXT);
        ''')
        nodos = ['a', 'b', 'x', 'y'] + [f'ruido{i}' for i in range(ruido)]
        db.executemany("INSERT INTO largo_plazo VALUES (?, 'activo', 1, '')", [(n,) for n in nodos])
        aristas = [('a', 'b', .9, 'manual'), ('a', 'x', .8, 'co_semantica'),
                   ('a', 'y', .8, 'co_semantica')]
        db.executemany('INSERT INTO sinapsis VALUES (?, ?, ?, ?)',
                       list(reversed(aristas)) if invertir else aristas)
        motor = SimpleNamespace(cursor=db.cursor())
        def vecinos(*raices):
            salida = obtener_asociaciones_enriquecidas(motor, list(raices), estable_por_raiz=estable, ordenar_candidatos=ordenar)
            return {r: [v['concepto'] for v in salida[r]] for r in raices}
        return {'N': len(nodos), 'lote': vecinos('a', 'b'), 'individual': vecinos('b')}


if __name__ == '__main__':
    print(json.dumps({'base': medir(), 'crecimiento': medir(ruido=1000),
                      'insercion_inversa': medir(invertir=True)}, indent=2))
    base = medir(estable=True)
    assert base['lote']['b'] == base['individual']['b'] == ['a']
    assert base['lote']['a'] == ['b', 'x', 'y']
    assert base == medir(invertir=True, estable=True)
    assert dict(base, N=1004) == medir(ruido=1000, estable=True)
    assert medir()['lote']['b'] == []  # legado preservado en esta sonda
    print('Modo experimental: aislamiento por raíz, empate y crecimiento OK')
    assert medir(ordenar=lambda _, pool: reversed(range(len(pool))))['lote']['a'] == ['y', 'x', 'b']
    assert medir(ordenar=lambda *_: [0, 0]) == medir()
    print('Ordenador experimental aplicado; permutación inválida vuelve al histórico')
