"""Frozen C3 adapter through the channel-2 engine, without private memories."""
import sqlite3
from types import SimpleNamespace

from core.memory.anchor_c2 import rank
from core.memory.synapses import obtener_asociaciones_enriquecidas


def test_ancla_pre_corte_y_fallback():
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
            CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, estado TEXT,
                peso_sinaptico REAL, contenido TEXT, sinonimos TEXT,
                sustantivos_clave_exactos TEXT, sustantivos_clave TEXT);
            CREATE TABLE sinapsis(origen TEXT,destino TEXT,peso REAL,tipo TEXT);
            CREATE TABLE largo_plazo_dimensiones(concepto TEXT,dimension_id INT);
            CREATE TABLE dimensiones_semanticas(id INT,name TEXT,tipo_id INT,auto_generada INT);
            CREATE TABLE tipos_dimension(id INT,nombre TEXT);
            CREATE TABLE concept_hub_bridges(hub_id TEXT,bridge_text TEXT);
        ''')
        db.executemany("INSERT INTO largo_plazo VALUES (?, 'activo', 1, ?, '', NULL, '')",
                       [('root', 'memoria simbólica persistente')] + [
                           (f'v{i}', 'huerta jardín' if i < 5 else 'memoria simbólica persistente')
                           for i in range(6)])
        db.executemany("INSERT INTO sinapsis VALUES ('root', ?, .8, 'co_semantica')",
                       [(f'v{i}',) for i in range(6)])
        store = SimpleNamespace(cursor=db.cursor())

        def consultar(**opciones):
            return obtener_asociaciones_enriquecidas(store, ['root'], **opciones)

        def ancla(root, pool):
            return rank(store.cursor, root, pool)

        historico = consultar()
        assert historico == consultar(estable_por_raiz=True)
        assert [a['concepto'] for a in historico['root']] == ['v0', 'v1', 'v2', 'v3', 'v4']
        cambios = db.total_changes
        nuevo = consultar(ordenar_candidatos=ancla)['root']
        assert [a['concepto'] for a in nuevo] == ['v5', 'v0', 'v1', 'v2', 'v3']
        assert all('peso_crudo' not in a for a in nuevo)
        assert db.total_changes == cambios
        db.execute('DROP TABLE concept_hub_bridges')
        assert consultar(ordenar_candidatos=ancla) == historico
