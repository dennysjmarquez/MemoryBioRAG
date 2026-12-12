import sqlite3
from contextlib import closing
from types import SimpleNamespace

from core.memory.cortical_cache import CorticalCache, install_clock


def test_cache_build_is_explicit_and_invalidated_by_source_changes(tmp_path, monkeypatch):
    path = tmp_path / 'memory.db'
    with closing(sqlite3.connect(path)) as conn:
        with conn:
            conn.execute('''CREATE TABLE largo_plazo (id INTEGER PRIMARY KEY, concepto, contenido,
                sinonimos, sustantivos_clave, estado, categoria, creado_en)''')
            install_clock(conn)
            conn.executemany('INSERT INTO largo_plazo VALUES (?,?,?,?,?,?,?,?)', [
                (1, 'disk', 'disk server full', '', 'server', 'activo', 1, 1),
                (2, 'other', 'other topic', '', '', 'activo', 2, 2),
            ])
        cache = CorticalCache()
        memory = SimpleNamespace(conn=conn, _resolver_categoria_id=lambda cat: cat)
        assert cache.suggest(memory, 'disk', 'server', set(), None)[1]['estado'] == 'sin_indice'
        assert cache.refresh(conn)
        _, index, _ = cache._snapshot

        def search(query, weights, budget, *, scored):
            assert budget == 64
            scored.extend([('disk', .4), ('other', .4)])
            return [], dict(probes=32, posting_reads=256, inspected=64)

        monkeypatch.setattr(index, 'search', search)
        statements = []
        conn.set_trace_callback(statements.append)
        rows, work = cache.suggest(memory, 'disk', 'server', set(), 1)
        assert [row['concepto'] for row in rows] == ['disk']
        assert work['aportadas'] == 1
        assert not any('ORDER BY concepto' in sql for sql in statements)
        assert cache.suggest(memory, 'disk', 'server', {'disk'}, 1)[0] == []
        with closing(sqlite3.connect(path)) as other, other:
            other.execute("UPDATE largo_plazo SET estado='dormido' WHERE id=1")
        rows, work = cache.suggest(memory, 'disk', 'server', set(), None)
        assert rows == []
        assert work['estado'] == 'indice_desactualizado'


def test_guard_drops_all_exact_copies_before_indexing():
    from core.memory.cortical_selector import Signals

    with closing(sqlite3.connect(':memory:')) as conn:
        conn.execute('CREATE TABLE largo_plazo(concepto, contenido, sinonimos, sustantivos_clave, estado)')
        conn.executemany("INSERT INTO largo_plazo VALUES (?,?,'','','activo')", [
            ('first', 'Servidor  agotado'), ('second', 'SERVIDOR agotado'), ('other', 'Otro tema'),
        ])
        signals = Signals(conn, guard_copies=True)
        assert signals.blocked_copies == {'first', 'second'}
        assert set(signals.text) == {'other'}
