import sqlite3

from core.memory.correction_routes import CorrectionStore


def test_explicit_lifecycle_backup_scope_and_revocation(tmp_path):
    query = dict(text='volumen saturado', context='servidor')
    with sqlite3.connect(tmp_path / 'source.db') as conn:
        conn.execute('CREATE TABLE largo_plazo(concepto PRIMARY KEY, contenido, estado)')
        conn.execute("INSERT INTO largo_plazo VALUES ('disk','original','activo')")
        store = CorrectionStore(conn)
        assert store.suggest(scope='one', snapshot=None, query=query) == []
        store.install()
        store.install()
        event = dict(confirmation='event', scope='one', target='disk', failed='no cabía',
                     successful='volumen colmado', context='servidor')
        assert store.confirm(**event)
        assert not store.confirm(**event)
        conn.commit()
        before = store.snapshot(scope='one')
        assert store.suggest(scope='another', snapshot=before, query=query, enabled=True) == []
        with sqlite3.connect(tmp_path / 'backup.db') as backup:
            conn.backup(backup)
        conn.execute("UPDATE largo_plazo SET estado='dormido' WHERE concepto='disk'")
        assert store.suggest(scope='one', snapshot=before, query=query, enabled=True) == []
        conn.execute("DELETE FROM largo_plazo WHERE concepto='disk'")
        assert store.suggest(scope='one', snapshot=before, query=query, enabled=True) == []
    with sqlite3.connect(tmp_path / 'backup.db') as conn:
        store = CorrectionStore(conn)
        snapshot = store.snapshot(scope='one')
        hit, = store.suggest(scope='one', snapshot=snapshot, query=query, enabled=True)
        assert hit['content'] == 'original' and hit['evidence'][0]['confirmation'] == 'event'
        assert not store.revoke(confirmation='event', scope='another')
        assert store.revoke(confirmation='event', scope='one')
        assert not store.confirm(**event)
        assert store.suggest(scope='one', snapshot=snapshot, query=query, enabled=True) == []
        conn.commit()
        assert store.suggest(scope='one', snapshot=store.snapshot(scope='one'), query=query, enabled=True) == []
