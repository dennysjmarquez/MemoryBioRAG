"""Paired synthetic birth measurements; no private DB and no extra engine wiring."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory.consolidation import _auto_generar_co_ocurrencia
from core.neurona_asociativa import Juez, construir


def medir(fondo=0):
    temas = ('astronomía telescopio espejo', 'jardinería semillas macetas',
             'costura agujas algodón', 'cocina sartén levadura',
             'música teclado partitura', 'biblioteca estantes novelas')
    pairs = []
    for i, tema in enumerate(temas):
        pairs.extend([((f'local_{i}_a', tema + ' archivo inventario'),
                       (f'local_{i}_b', tema + ' edición revisión')),
                      ((f'cruce_{i}_a', tema + ' archivo inventario'),
                       (f'cruce_{i}_b', temas[(i + 1) % len(temas)] + ' archivo inventario'))])
    def trial(enabled):
        with sqlite3.connect(':memory:') as db, patch.dict(os.environ, {
                'BIORAG_NEURONA_ASOCIATIVA': '1' if enabled else '0'}):
            db.executescript('''
                CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, contenido TEXT, estado TEXT, creado_en REAL);
                CREATE TABLE sinapsis(origen TEXT, destino TEXT, peso REAL, tipo TEXT, creado_en REAL,
                                     ultimo_uso REAL, PRIMARY KEY(origen,destino));
                CREATE TABLE comunicaciones(contenido TEXT, timestamp REAL);
                CREATE TABLE largo_plazo_dimensiones(concepto TEXT, dimension_id INT);
            ''')
            db.executemany("INSERT INTO largo_plazo VALUES (?, ?, 'activo', ?)",
                           [(k,t,i) for i,(k,t) in enumerate((n for p in pairs for n in p), 1)])
            db.executemany("INSERT INTO largo_plazo VALUES (?, ?, 'activo', ?)",
                           [(f'fondo_{i}', 'contexto ajeno al episodio', 1000 + i) for i in range(fondo)])
            cursor = db.cursor()
            if enabled:
                begin = perf_counter_ns()
                construir(cursor)
                build_ms = (perf_counter_ns() - begin) / 1e6
            else:
                build_ms = None
            store = SimpleNamespace(conn=db, cursor=cursor)
            begin = perf_counter_ns()
            for pair in pairs:
                _auto_generar_co_ocurrencia(store, pair)
            elapsed = (perf_counter_ns() - begin) / 1e6
            rows = {(a,b,t): w for a,b,t,w in cursor.execute('SELECT origen,destino,tipo,peso FROM sinapsis')}
            diagnostics = {}
            if enabled:
                db.execute('PRAGMA query_only=ON')
                for a,b,t in rows:
                    juez = Juez.desde_artefacto(cursor, a)
                    diagnostics[a] = juez.agujas(b)
            return rows, elapsed, build_ms, diagnostics
    old, ms_old, _, _ = trial(False)
    new, ms_new, build_ms, diagnostics = trial(True)
    if set(old) != set(new) or len(old) != len(pairs):
        raise RuntimeError('Cambió la identidad de las aristas nacidas')
    groups = {}
    for label in ('local', 'cruce'):
        keys = sorted(k for k in old if k[0].startswith(label))
        groups[label] = dict(n=len(keys), pesos_historicos=[old[k] for k in keys], pesos_asociativos=[new[k] for k in keys],
            agujas=[diagnostics[k[0]] for k in keys], en_techo=sum(new[k] == .9 for k in keys), sube_umbral=sum(old[k] < .5 <= new[k] for k in keys),
            baja_umbral=sum(new[k] < .5 <= old[k] for k in keys))
    return dict(nodos_fondo=fondo, grupos=groups, ms_consolidacion_historica=ms_old, ms_consolidacion_asociativa=ms_new,
                ms_construccion_artefacto=build_ms)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fondo', type=int, choices=(0, 24), default=0)
    print(json.dumps(medir(p.parse_args().fondo), indent=2))
