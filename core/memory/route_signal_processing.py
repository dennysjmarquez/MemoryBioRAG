"""Atomic processing of closed route episodes, invoked only by sleep entry points."""
from contextlib import ExitStack
from time import time
from uuid import uuid4

from core.memory.correction_routes import CorrectionStore, route_cues
from core.memory.route_confirmation_schema import CONFIRMED_FILTER, OPEN_EPISODES, TABLE
from core.memory.route_confirmation_store import CONFIRMED_TTL, SCRUB, RouteConfirmationStore


def _eligible(conn, original, target, stamp, failed, reformulation, context, route_scope):
    if not original or original[1] != stamp or not all(
        isinstance(value, str) and value.strip() for value in (failed, reformulation, context)
    ):
        return False
    if conn.execute('''SELECT 1 FROM largo_plazo WHERE concepto<>? AND estado='activo'
                       AND contenido=? LIMIT 1''', (target, original[0])).fetchone():
        return False
    evidence = route_cues(failed) | route_cues(reformulation)
    for other, old_failed, old_successful, old_context, revoked in conn.execute(
        'SELECT target,failed,successful,context,revoked FROM correction_routes_v1 WHERE scope=?',
        (route_scope,),
    ):
        overlap = (route_cues(old_failed) | route_cues(old_successful)) & evidence
        if overlap and ((revoked and other == target) or route_cues(old_context) & route_cues(context)):
            return False
    return True


class RouteSignalProcessing:
    def __init__(self, *, scope, instance, route_scope, clock=time):
        self.scope = scope
        self.instance = instance
        self.route_scope = route_scope
        self.clock = clock

    def __call__(self, connection, *, enabled, limit=20):
        store = RouteConfirmationStore(connection, instance=self.instance, clock=self.clock)
        counts = dict(promoted=0, abstained=0, expired=0)
        if type(limit) is not int or limit <= 0:
            raise ValueError('limit must be a positive integer')
        with ExitStack() as locks, store._write() as conn:
            routes = CorrectionStore(conn)
            if routes._identity() != self.scope.memory or not self.instance.owns(self.scope):
                return counts
            now = self.clock()
            conn.execute(f'''DELETE FROM {OPEN_EPISODES} WHERE episode_id=?
                AND memory_identity=? AND connection_id=?''', store._scope_params(self.scope))
            store.recover_orphan_permits(conn, memory=self.scope.memory, locks=locks, limit=limit)
            counts['expired'] = store._purge_expired(conn, now, limit)['confirmed_expired']
            if not enabled:
                return counts
            rows = conn.execute(f'''SELECT candidate_id,target,stamp,failed_query,reformulation,context,confirmed_at
                FROM {TABLE} AS signal WHERE {CONFIRMED_FILTER} AND memory_identity=?
                AND NOT EXISTS (SELECT 1 FROM {OPEN_EPISODES} AS permit WHERE permit.episode_id=signal.episode_id)
                ORDER BY confirmed_at, candidate_id LIMIT ?''', (self.scope.memory, limit)).fetchall()
            for candidate, target, stamp, failed, reformulation, context, confirmed_at in rows:
                if confirmed_at <= now - CONFIRMED_TTL:
                    outcome = 'expired'
                elif _eligible(conn, routes._original(target), target, stamp, failed, reformulation,
                               context, self.route_scope):
                    routes.confirm(confirmation='ruta-explicita-' + uuid4().hex, scope=self.route_scope,
                                   target=target, failed=failed, successful=reformulation, context=context)
                    outcome = 'promoted'
                else:
                    outcome = 'abstained'
                conn.execute(f'UPDATE {TABLE} SET outcome=?, {SCRUB} WHERE candidate_id=?', (outcome, candidate))
                counts[outcome] += 1
        return counts
