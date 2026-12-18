"""SQLite persistence for route confirmation, with no runtime integration."""
from contextlib import contextmanager
from time import time
from uuid import uuid4

from core.memory.route_candidate_policy import CandidateScope, CandidateState, decide_verdict
from core.memory.route_confirmation_schema import CONFIRMED_FILTER, PENDING_FILTER, TABLE
from core.memory.route_target_stamp import read_active_original

CANDIDATE_TTL = 300
CONFIRMED_TTL = 86400
SCRUB = 'failed_query=NULL, reformulation=NULL, context=NULL'


class RouteConfirmationStore:
    def __init__(self, connection, *, clock=time):
        self.connection = connection
        self.clock = clock

    @contextmanager
    def _write(self):
        conn = self.connection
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

    def register_candidate(self, *, scope, target, stamp, failed_query, reformulation, context, enabled):
        """Return a new ID, or None when disabled or already emitted for this scope."""
        if not enabled:
            return None
        with self._write() as conn:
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

        The caller must fence off new registrations for this scope before cleanup.
        This store does not track session liveness or infer closure from inactivity.
        """
        if type(limit) is not int or limit <= 0:
            raise ValueError('limit must be a positive integer')
        with self._write() as conn:
            return conn.execute(f'''DELETE FROM {TABLE} WHERE candidate_id IN (
                SELECT candidate_id FROM {TABLE} WHERE memory_identity=?
                AND connection_id=? AND episode_id=? AND expires_at <= ?
                AND (verdict = 'descartar' OR outcome IS NOT NULL)
                ORDER BY expires_at, candidate_id LIMIT ?)''',
                (scope.memory, scope.connection, scope.episode, self.clock(), limit)).rowcount
