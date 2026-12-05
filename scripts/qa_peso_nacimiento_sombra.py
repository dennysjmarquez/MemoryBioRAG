"""Run actual co-occurrence birth on synthetic data; never apply the neural proposal."""
import json
import os
from unittest.mock import patch
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.memory.anchor_c2 import rank
from core.memory.synapses import obtener_asociaciones_enriquecidas
from core.memory.consolidation import _auto_generar_co_ocurrencia
from core.neurona_asociativa import Juez, construir, peso_desde_fuerza


def ejecutar(*, activo=False, falla=False, medir_c3=False):
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
            CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, contenido TEXT, estado TEXT, creado_en REAL,
                peso_sinaptico REAL DEFAULT 1, sinonimos TEXT, sustantivos_clave_exactos TEXT, sustantivos_clave TEXT);
            CREATE TABLE sinapsis(origen TEXT, destino TEXT, peso REAL, tipo TEXT,
                                 creado_en REAL, ultimo_uso REAL, PRIMARY KEY(origen,destino));
            CREATE TABLE comunicaciones(contenido TEXT, timestamp REAL);
            CREATE TABLE largo_plazo_dimensiones(concepto TEXT, dimension_id INT);
            CREATE TABLE dimensiones_semanticas(id INT, name TEXT, tipo_id INT, auto_generada INT);
            CREATE TABLE tipos_dimension(id INT, nombre TEXT);
            CREATE TABLE concept_hub_bridges(hub_id TEXT, bridge_text TEXT);
        ''')
        nodos = [('optica', 'telescopio espejo lente'), ('instrumento', 'telescopio espejo observación'),
                 ('huerta', 'jardín semillas riego'), ('vivero', 'jardín semillas macetas')]
        db.executemany("INSERT INTO largo_plazo(concepto,contenido,estado,creado_en) VALUES (?, ?, 'activo', ?)",
                       [(k, v, i + 1) for i, (k,v) in enumerate(nodos)])
        db.execute("INSERT INTO comunicaciones VALUES ('jardín semillas macetas riego', 1)")
        cursor = db.cursor()
        if construir(cursor) is None:
            raise RuntimeError('No se construyó el artefacto sintético')
        with patch.dict(os.environ, {"BIORAG_NEURONA_ASOCIATIVA": "1" if activo else "0"}):
            store = SimpleNamespace(cursor=cursor, conn=db)
            if falla:
                with patch.object(Juez, 'peso', side_effect=RuntimeError('fallo sintético')):
                    _auto_generar_co_ocurrencia(store, nodos[:2])
            else:
                _auto_generar_co_ocurrencia(store, nodos[:2])
        query = 'SELECT origen,destino,peso,tipo FROM sinapsis ORDER BY origen,destino'
        guardadas = cursor.execute(query).fetchall()
        if sorted(row[2] for row in guardadas) != ([.9, .9] if activo and not falla else [.4, .5]):
            raise RuntimeError(f'No nacieron los dos enlaces esperados: {guardadas}')
        with patch.dict(os.environ, {"BIORAG_NEURONA_ASOCIATIVA": "1"}), patch(
            'core.neurona_asociativa.Juez', wraps=Juez
        ) as juez:
            db.execute("UPDATE sinapsis SET tipo='manual' WHERE origen='huerta'")
            _auto_generar_co_ocurrencia(store, nodos[:2])
            juez.assert_not_called()
            repeat = cursor.execute(query).fetchall()
            assert repeat[0][2:4] == (guardadas[0][2], 'manual')
            assert repeat[1][2] == min(.9, guardadas[1][2] + .1)
            db.executemany('UPDATE sinapsis SET peso=?,tipo=? WHERE origen=? AND destino=?',
                           [(peso,tipo,a,b) for a,b,peso,tipo in guardadas])
        db.execute('PRAGMA query_only=ON')
        changes = db.total_changes
        report = []
        for a,b,base,tipo in guardadas:
            judge = Juez.desde_artefacto(cursor, a)
            fuerza = judge.fuerza(b) if judge else None
            proposed = peso_desde_fuerza(fuerza) if fuerza is not None else None
            report.append(dict(origen=a, destino=b, tipo=tipo, historico=base, propuesta=proposed,
                               pasa_peso_min_historico=base >= .5,
                               pasa_peso_min_propuesta=proposed >= .5 if proposed is not None else None))
        if medir_c3:
            for row in report:
                pool = []
                def scorer(root, candidates):
                    order = rank(cursor, root, candidates)
                    pool.extend(c['concepto'] for c in candidates)
                    return order
                root = row['origen']
                visible = obtener_asociaciones_enriquecidas(store, [root], ordenar_candidatos=scorer)[root]
                row['visible_c3'] = any(n['concepto'] == row['destino'] for n in visible)
                if (row['destino'] in pool) != row['pasa_peso_min_historico']:
                    raise RuntimeError('No se pudo comprobar la elegibilidad e inferencia de C3')
        assert cursor.execute(query).fetchall() == guardadas and db.total_changes == changes
        return dict(aristas=report, propuestas_persistidas=len(guardadas) if activo and not falla else 0)


if __name__ == '__main__':
    print(json.dumps(ejecutar(), ensure_ascii=False, indent=2))
