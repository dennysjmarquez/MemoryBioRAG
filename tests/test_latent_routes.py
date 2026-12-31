import sqlite3
from contextlib import closing

import pytest

from core.memory.correction_routes import CorrectionStore
from core.memory.latent_routes import LatentRoutes


@pytest.mark.parametrize('scenario,expected', [
    ('action', True), ('silence', False), ('other_agent', False), ('other_topic', False),
    ('reformulation', False), ('changed', False), ('duplicate', False), ('revoked', False),
])
def test_latent_promotion_requires_guarded_action(scenario, expected):
    with closing(sqlite3.connect(':memory:')) as conn:
        with conn:
            conn.execute('CREATE TABLE largo_plazo(id, concepto, creado_en, categoria, contenido, estado)')
            conn.execute("INSERT INTO largo_plazo VALUES (1,'disk_full',1,1,'original','activo')")
            store = CorrectionStore(conn)
            store.install()
            if scenario == 'revoked':
                store.confirm(confirmation='old', scope='local', target='disk_full',
                              failed='space error', successful='disk full', context='server')
                store.revoke(confirmation='old', scope='local')
        log = LatentRoutes()
        log.observe('alice', conn, 'space error', 'server', empty=True)
        log.observe('bob' if scenario == 'other_agent' else 'alice', conn, 'disk full',
                    'project' if scenario == 'other_topic' else 'server', exact_target='disk_full')
        if scenario != 'silence':
            log.act('alice', {'disk_full', 'other'})
        if scenario == 'reformulation':
            log.observe('alice', conn, 'space search again', 'server', empty=True)
        with conn:
            if scenario == 'changed':
                conn.execute("UPDATE largo_plazo SET contenido='changed'")
            if scenario == 'duplicate':
                conn.execute("INSERT INTO largo_plazo VALUES (2,'duplicate',1,1,'original','activo')")
        assert log.consolidate('alice', conn, 'local') is expected
        assert conn.execute("SELECT count(*) FROM correction_routes_v1 WHERE revoked=0").fetchone()[0] == int(expected)


def test_nonempty_attempt_can_be_corrected_by_acting_on_new_result():
    with closing(sqlite3.connect(':memory:')) as conn:
        with conn:
            conn.execute('CREATE TABLE largo_plazo(id, concepto, creado_en, categoria, contenido, estado)')
            conn.execute("INSERT INTO largo_plazo VALUES (1,'disk_full',1,1,'original','activo')")
            CorrectionStore(conn).install()
        ledger = LatentRoutes()
        ledger.observe('alice', conn, 'space error', 'server', results=['noise'])
        ledger.observe('alice', conn, 'volume exhausted', 'server', results=['noise', 'disk_full'])
        ledger.act('alice', {'noise', 'disk_full'})
        assert ledger.consolidate('alice', conn, 'local')
        assert conn.execute('SELECT target, successful FROM correction_routes_v1').fetchone() == ('disk_full', 'volume exhausted')
