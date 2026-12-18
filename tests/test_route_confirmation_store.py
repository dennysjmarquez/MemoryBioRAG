import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest

from core.memory.route_candidate_policy import CandidateScope
from core.memory.route_confirmation_schema import TABLE, ensure_route_confirmation_schema
from core.memory.route_confirmation_store import RouteConfirmationStore
from core.memory.route_target_stamp import read_active_original

SCOPE = CandidateScope('memory', 'connection', 'episode')


@pytest.fixture
def setup_store(tmp_path):
    path = tmp_path / 'synthetic.db'
    with closing(sqlite3.connect(path)) as db:
        ensure_route_confirmation_schema(db)
        db.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        db.execute("INSERT INTO largo_plazo VALUES (1, 0, 'c', 'á', 'target', 'activo')")
        db.commit()
        now = [1000]
        yield path, db, now, RouteConfirmationStore(db, clock=lambda: now[0])


def emit(store, db, target='target'):
    return store.register_candidate(scope=SCOPE, target=target,
        stamp=read_active_original(db, 'target')[1], failed_query='q', reformulation='r', context='c', enabled=True)


def resolve(store, cid, verdict='confirmar', **kwargs):
    return store.record_verdict(candidate_id=cid, verdict=verdict,
                                **({'scope': SCOPE, 'enabled': True} | kwargs))


@pytest.mark.parametrize('pair', [('confirmar', 'confirmar'), ('descartar', 'descartar'),
                                  ('confirmar', 'descartar'), ('descartar', 'confirmar')])
def test_concurrent_verdicts(setup_store, pair):
    path, db, now, store = setup_store
    cid = emit(store, db)
    db.execute('CREATE TABLE writes (n)')
    db.execute(f'CREATE TRIGGER count_writes AFTER UPDATE ON {TABLE} BEGIN INSERT INTO writes VALUES (1); END')
    barrier = Barrier(2, timeout=5)

    def attempt(verdict):
        with closing(sqlite3.connect(path, timeout=5)) as conn:
            barrier.wait()
            return resolve(RouteConfirmationStore(conn, clock=lambda: now[0]), cid, verdict)

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(attempt, pair))
    assert sorted(results) == sorted(['registrar', 'ya_registrado' if pair[0] == pair[1] else 'conflicto'])
    assert db.execute(f'SELECT verdict FROM {TABLE}').fetchone() == (pair[results.index('registrar')],)
    assert db.execute('SELECT count(*) FROM writes').fetchone() == (1,)


def test_expiry_boundaries_and_scrub(setup_store):
    _, db, now, store = setup_store
    confirmed, pending, other = [emit(store, db, target) for target in ('target', 'pending', 'other')]
    assert resolve(store, confirmed) == 'registrar'
    now[0] = 1299
    assert store.purge_expired()['pending_expired'] == 0
    now[0] = 1300
    assert resolve(store, pending) == 'no_disponible'
    assert store.purge_expired(limit=1) == {'pending_expired': 1, 'confirmed_expired': 0}
    now[0] = 87399
    assert store.purge_expired() == {'pending_expired': 1, 'confirmed_expired': 0}
    now[0] = 87400
    assert store.purge_expired() == {'pending_expired': 0, 'confirmed_expired': 1}
    assert db.execute(f'SELECT outcome, failed_query, reformulation, context FROM {TABLE}').fetchall() == [
        ('expired', None, None, None)] * 3


def test_scope_flag_and_ttl_precede_original_lookup(setup_store):
    _, db, now, store = setup_store
    cid = emit(store, db)
    db.execute('DROP TABLE largo_plazo')
    assert resolve(store, cid, scope=CandidateScope('memory', 'other', 'episode')) == 'no_disponible'
    assert resolve(store, cid, enabled=False) == 'no_disponible'
    assert resolve(store, 'missing') == 'no_disponible'
    now[0] += 300
    assert resolve(store, cid) == 'no_disponible'


def test_rollback_after_update_and_no_nested_transaction(setup_store):
    _, db, _, store = setup_store
    cid = emit(store, db)
    before = db.execute(f'SELECT * FROM {TABLE}').fetchall()
    db.execute('BEGIN')
    with pytest.raises(ValueError, match='own transaction'):
        resolve(store, cid)
    assert db.in_transaction
    db.rollback()
    db.set_authorizer(lambda action, op, *_: sqlite3.SQLITE_DENY
                      if action == sqlite3.SQLITE_TRANSACTION and op == 'COMMIT' else sqlite3.SQLITE_OK)
    with pytest.raises(sqlite3.DatabaseError):
        resolve(store, cid, 'descartar')
    assert not db.in_transaction
    assert db.execute(f'SELECT * FROM {TABLE}').fetchall() == before


def test_confirmation_racing_purge_at_deadline(setup_store):
    path, db, now, store = setup_store
    cid = emit(store, db)
    now[0] += 300
    barrier = Barrier(2, timeout=5)

    def attempt(purge):
        with closing(sqlite3.connect(path, timeout=5)) as conn:
            local = RouteConfirmationStore(conn, clock=lambda: now[0])
            barrier.wait()
            return local.purge_expired() if purge else resolve(local, cid)

    with ThreadPoolExecutor(2) as pool:
        verdict, expired = pool.map(attempt, (False, True))
    assert verdict == 'no_disponible'
    assert expired == {'pending_expired': 1, 'confirmed_expired': 0}
    assert db.execute(f'SELECT verdict, outcome, failed_query FROM {TABLE}').fetchone() == (
        None, 'expired', None)


@pytest.mark.parametrize('change', ["contenido='nuevo'", "estado='dormido'"])
def test_changed_or_inactive_target_does_not_mutate_candidate(setup_store, change):
    _, db, _, store = setup_store
    cid = emit(store, db)
    db.execute(f'UPDATE largo_plazo SET {change}')
    db.commit()
    before = list(db.iterdump())
    assert resolve(store, cid) == 'no_disponible'
    assert list(db.iterdump()) == before


def test_last_second_before_candidate_deadline(setup_store):
    _, db, now, store = setup_store
    cid = emit(store, db)
    now[0] = 1299
    assert resolve(store, cid) == 'registrar'
    assert db.execute(f'SELECT confirmed_at FROM {TABLE}').fetchone() == (1299,)


def test_flag_and_concurrent_registration(setup_store):
    path, db, now, store = setup_store
    params = dict(scope=SCOPE, target='target', stamp=read_active_original(db, 'target')[1],
                  failed_query='q', reformulation='r', context='c')
    db.execute('BEGIN IMMEDIATE')
    assert store.register_candidate(**params, enabled=False) is None
    assert db.in_transaction
    db.rollback()
    barrier = Barrier(2, timeout=5)

    def register(_):
        with closing(sqlite3.connect(path, timeout=5)) as conn:
            barrier.wait()
            return RouteConfirmationStore(conn, clock=lambda: now[0]).register_candidate(
                **params, enabled=True)

    with ThreadPoolExecutor(2) as pool:
        ids = list(pool.map(register, range(2)))
    assert ids.count(None) == 1
    now[0] += 300
    assert store.register_candidate(**params, enabled=True) is None
    assert db.execute(f'SELECT candidate_id, expires_at FROM {TABLE}').fetchall() == [
        (next(cid for cid in ids if cid is not None), 1300)]
    for scope in (CandidateScope('other', 'connection', 'episode'),
                  CandidateScope('memory', 'other', 'episode'),
                  CandidateScope('memory', 'connection', 'other')):
        assert store.register_candidate(**(params | {'scope': scope}), enabled=True)
    assert store.register_candidate(**(params | {'target': 'other'}), enabled=True)


def test_closed_episode_cleanup_preserves_pending_confirmed_and_other_scopes(setup_store):
    _, db, now, store = setup_store
    def register(target, scope=SCOPE):
        return store.register_candidate(scope=scope, target=target, enabled=True,
            stamp=read_active_original(db, 'target')[1], failed_query='q', reformulation='r', context='c')

    discarded = register('target')
    assert resolve(store, discarded, 'descartar') == 'registrar'
    expired = register('expired')
    other = register('other', CandidateScope('memory', 'connection', 'other'))
    db.execute("INSERT INTO largo_plazo VALUES (1, 0, 'c', 'á', 'confirmed', 'activo')")
    db.commit()
    signal = register('confirmed')
    assert resolve(store, signal) == 'registrar'
    now[0] = 1299
    assert store.delete_closed_episode_terminal(scope=SCOPE) == 0
    now[0] = 1300
    assert store.purge_expired()['pending_expired'] == 2
    assert store.delete_closed_episode_terminal(scope=SCOPE, limit=1) == 1
    assert store.delete_closed_episode_terminal(scope=SCOPE, limit=1) == 1
    assert store.delete_closed_episode_terminal(scope=SCOPE, limit=1) == 0
    assert set(db.execute(f'SELECT candidate_id, outcome FROM {TABLE}')) == {
        (signal, None), (other, 'expired')}
