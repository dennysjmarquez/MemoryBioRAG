"""SQLite persistence for route confirmation, with no runtime integration."""
from contextlib import contextmanager
import os
from pathlib import Path
from time import time
from uuid import uuid4

from core.memory.route_candidate_policy import CandidateScope, CandidateState, decide_verdict
from core.memory.route_confirmation_schema import CONFIRMED_FILTER, OPEN_EPISODES, PENDING_FILTER, TABLE
from core.memory.route_target_stamp import read_active_original
from core.memory.route_episode_lock import acquire_owner, database_path, try_acquire_orphan

CANDIDATE_TTL = 300
CONFIRMED_TTL = 86400
SCRUB = 'failed_query=NULL, reformulation=NULL, context=NULL'


class EpisodeInstance:
    """One in-memory identity per live instance, shared across its SQLite connections."""
    def __init__(self, database=None):
        self._owner = uuid4().hex
        self._pid = os.getpid()
        self._closed = False
        self.database = Path(database).resolve() if database is not None else None
        self._lease = acquire_owner(self.database, self._owner) if self.database is not None else None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self._closed = True
        if self._lease is not None:
            self._lease[0].close()
            self._lease = None

    def owner_for(self, conn):
        if self._closed or os.getpid() != self._pid:
            raise ValueError('Episode instance is no longer active in this process')
        if self.database is None:
            return None
        if database_path(conn) != self.database:
            raise ValueError('Episode instance belongs to a different database')
        return self._owner

    def new_episode_id(self):
        return self._owner + ':' + uuid4().hex

    def owns(self, scope):
        return not self._closed and os.getpid() == self._pid and scope.episode.startswith(self._owner + ':')


class RouteConfirmationStore:
    def __init__(self, connection, *, instance, clock=time):
        self.connection = connection
        self.clock = clock
        self.instance = instance

    @contextmanager
    def _write(self):
        conn = self.connection
        self.instance.owner_for(conn)
        if conn.in_transaction:
            raise ValueError('Route confirmation requires its own transaction')
        conn.execute('BEGIN IMMEDIATE')
        try:
            yield conn
            conn.execute('COMMIT')
        except BaseException:
            if conn.in_transaction:
                conn.execute('ROLLBACK')
            raise

    @staticmethod
    def _scope_params(scope):
        return scope.episode, scope.memory, scope.connection

    def _is_open(self, conn, scope):
        return self.instance.owns(scope) and conn.execute(f'''SELECT 1 FROM {OPEN_EPISODES}
            WHERE episode_id=? AND memory_identity=? AND connection_id=?''',
            self._scope_params(scope)).fetchone() is not None

    def open_episode(self, *, memory, connection):
        scope = CandidateScope(memory, connection, self.instance.new_episode_id())
        with self._write() as conn:
            conn.execute(f'''INSERT INTO {OPEN_EPISODES}
                (episode_id, memory_identity, connection_id, opened_at, lock_owner) VALUES (?, ?, ?, ?, ?)''',
                (*self._scope_params(scope), self.clock(), self.instance.owner_for(conn)))
        return scope

    def recover_orphan_permits(self, conn, *, memory, locks, limit):
        """Called inside the processor's write transaction; retain locks through commit."""
        own = self.instance.owner_for(conn)
        if own is None:
            return
        owners = conn.execute(f'''SELECT DISTINCT lock_owner FROM {OPEN_EPISODES}
            WHERE memory_identity=? AND lock_owner IS NOT NULL AND lock_owner<>?''', (memory, own))
        recovered = 0
        for (owner,) in owners.fetchall():
            lease = try_acquire_orphan(self.instance.database, owner)
            if lease is None:
                continue
            locks.callback(lambda held=lease: held[0].close())
            conn.execute(f'''DELETE FROM {OPEN_EPISODES} WHERE memory_identity=? AND lock_owner=?
                AND substr(episode_id, 1, 33)=?''', (memory, owner, owner + ':'))
            recovered += 1
            if recovered >= limit:
                break

    def close_episode(self, *, scope):
        """Revoke the open permit; there is no operation to reopen a supplied ID."""
        if not self.instance.owns(scope):
            return False
        with self._write() as conn:
            return conn.execute(f'''DELETE FROM {OPEN_EPISODES}
                WHERE episode_id=? AND memory_identity=? AND connection_id=?''',
                self._scope_params(scope)).rowcount == 1

    def register_candidate(self, *, scope, target, stamp, failed_query, reformulation, context, enabled):
        """Return a new ID, or None when disabled or already emitted for this scope."""
        if not enabled:
            return None
        with self._write() as conn:
            if not self._is_open(conn, scope):
                return None
            if conn.execute(f'''SELECT 1 FROM {TABLE} WHERE memory_identity=?
                AND connection_id=? AND episode_id=? AND target=? LIMIT 1''',
                (scope.memory, scope.connection, scope.episode, target)).fetchone() is not None:
                return None
            now = self.clock()
            candidate_id = uuid4().hex
            conn.execute(f'''INSERT INTO {TABLE} (
                candidate_id, memory_identity, connection_id, episode_id, target, stamp,
                failed_query, reformulation, context, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (candidate_id, scope.memory, scope.connection, scope.episode, target, stamp,
                 failed_query, reformulation, context, now, now + CANDIDATE_TTL))
        return candidate_id

    def record_verdict(self, *, candidate_id, scope, verdict, enabled):
        if not enabled:
            return 'no_disponible'
        with self._write() as conn:
            if not self._is_open(conn, scope):
                return 'no_disponible'
            now = self.clock()
            row = conn.execute(f'''SELECT memory_identity, connection_id, episode_id,
                expires_at, stamp, verdict, target, outcome
                FROM {TABLE} WHERE candidate_id=?''', (candidate_id,)).fetchone()
            candidate = None
            if row is not None and row[7] != 'expired' and not (row[5] is None and row[7] is not None):
                candidate = CandidateState(CandidateScope(*row[:3]), row[3], row[4], row[5])

            def active_stamp():
                original = read_active_original(conn, row[6])
                return original[1] if original is not None else None

            decision = decide_verdict(enabled=True, candidate=candidate, scope=scope,
                                      now=now, verdict=verdict, active_stamp=active_stamp)
            if decision == 'registrar':
                if verdict == 'confirmar':
                    assignment, params = "verdict='confirmar', confirmed_at=?", (now,)
                else:
                    assignment, params = f"verdict='descartar', {SCRUB}", ()
                changed = conn.execute(f'''UPDATE {TABLE} SET {assignment}
                    WHERE candidate_id=? AND {PENDING_FILTER}''', (*params, candidate_id))
                if changed.rowcount != 1:
                    raise RuntimeError('Route confirmation did not update exactly one row')
            return decision

    def purge_expired(self, *, limit=100):
        """Expire up to limit rows of each kind, oldest first, regardless of the flag."""
        if type(limit) is not int or limit <= 0:
            raise ValueError('limit must be a positive integer')
        with self._write() as conn:
            now = self.clock()
            return self._purge_expired(conn, now, limit)

    @staticmethod
    def _purge_expired(conn, now, limit):
        counts = {}
        for key, predicate, column, cutoff in (
            ('pending_expired', PENDING_FILTER, 'expires_at', now),
            ('confirmed_expired', CONFIRMED_FILTER, 'confirmed_at', now - CONFIRMED_TTL),
        ):
            counts[key] = conn.execute(f'''UPDATE {TABLE} SET outcome='expired', {SCRUB}
                WHERE candidate_id IN (SELECT candidate_id FROM {TABLE}
                WHERE {predicate} AND {column} <= ? ORDER BY {column}, candidate_id LIMIT ?)''',
                (cutoff, limit)).rowcount
        return counts

    def delete_closed_episode_terminal(self, *, scope, limit=100):
        """Delete a bounded batch for an episode the caller has irrevocably closed.

        An open permit prevents cleanup; foreign instances cannot delete rows here.
        """
        if type(limit) is not int or limit <= 0:
            raise ValueError('limit must be a positive integer')
        with self._write() as conn:
            if not self.instance.owns(scope) or self._is_open(conn, scope):
                return 0
            return conn.execute(f'''DELETE FROM {TABLE} WHERE candidate_id IN (
                SELECT candidate_id FROM {TABLE} WHERE memory_identity=?
                AND connection_id=? AND episode_id=? AND expires_at <= ?
                AND (verdict = 'descartar' OR outcome IS NOT NULL)
                ORDER BY expires_at, candidate_id LIMIT ?)''',
                (scope.memory, scope.connection, scope.episode, self.clock(), limit)).rowcount
