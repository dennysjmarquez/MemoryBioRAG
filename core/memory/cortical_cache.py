"""Process-local cortical snapshot. Only consolidation may rebuild it."""
import os
import sqlite3
from pathlib import Path

from core.memory.cortical_selector import BoundedIndex, Signals


def install_clock(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS cortical_generation_v1 (
        singleton INTEGER PRIMARY KEY CHECK(singleton=1), generation INTEGER NOT NULL)''')
    conn.execute('INSERT OR IGNORE INTO cortical_generation_v1 VALUES (1,0)')
    for name, event in (
        ('insert', 'INSERT'), ('delete', 'DELETE'),
        ('update', 'UPDATE OF id, concepto, contenido, sinonimos, sustantivos_clave, estado, categoria, creado_en')
    ):
        conn.execute(f'''CREATE TRIGGER IF NOT EXISTS cortical_generation_v1_{name}
          AFTER {event} ON largo_plazo BEGIN
            UPDATE cortical_generation_v1 SET generation=generation+1 WHERE singleton=1;
          END''')


def _version(conn):
    file = Path(next(path for _, name, path in conn.execute('PRAGMA database_list') if name == 'main'))
    stat = os.stat(file)
    generation, = conn.execute('SELECT generation FROM cortical_generation_v1 WHERE singleton=1').fetchone()
    return (str(file), stat.st_dev, stat.st_ino, generation)


class CorticalCache:
    def __init__(self):
        self._snapshot = None

    def refresh(self, conn):
        """Full scan and fitting, explicitly outside the query path."""
        self._snapshot = None
        try:
            version = _version(conn)
            signals = Signals(conn)
            weights, pairs = signals.pretrain(set())
            index = BoundedIndex(signals, hybrid=True)
            if pairs and _version(conn) == version and not conn.in_transaction:
                self._snapshot = (version, index, weights)
                return True
        except (OSError, sqlite3.Error, TypeError):
            pass
        return False

    def suggest(self, memory, query, context, excluded, category):
        state = self._snapshot
        if state is None:
            return [], {'estado': 'sin_indice', 'aportadas': 0}
        conn = memory.conn
        try:
            version, index, weights = state
            if _version(conn) != version:
                return [], {'estado': 'indice_desactualizado', 'aportadas': 0}
            if not context.strip():
                return [], {'estado': 'sin_pistas', 'aportadas': 0}
            scored = []
            _, work = index.search(dict(text=query, context=context), weights, 64, scored=scored)
            rows = []
            cat_id = memory._resolver_categoria_id(category) if category else None
            for node, score in scored:
                if score <= .30 or node in excluded:
                    continue
                row = conn.execute('''SELECT contenido FROM largo_plazo
                    WHERE concepto=? AND estado='activo' AND (? IS NULL OR categoria=?)''',
                                   (node, cat_id, cat_id)).fetchone()
                if row and row[0]:
                    rows.append(dict(concepto=node, contenido=row[0], score_cortical=round(score, 6)))
            if _version(conn) != version:
                return [], {'estado': 'indice_desactualizado', 'aportadas': 0, **work}
            return rows, {'estado': 'evaluado', 'aportadas': len(rows), **work}
        except (OSError, sqlite3.Error, TypeError):
            return [], {'estado': 'indice_no_disponible', 'aportadas': 0}
