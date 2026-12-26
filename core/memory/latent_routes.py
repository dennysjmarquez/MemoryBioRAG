"""Bounded observations for one trusted stdio stream, not global query logs."""
from dataclasses import dataclass, field
from threading import RLock
from time import monotonic
from uuid import uuid4

from core.memory.correction_routes import CorrectionStore, route_cues


@dataclass
class Episode:
    failed: str
    topic: frozenset
    target: str = ''
    successful: str = ''
    context: str = ''
    stamp: str = ''
    acted: bool = False
    seen_at: float = 0.0
    identity: str = ''
    shown: frozenset = frozenset()
    candidates: dict = field(default_factory=dict)


class LatentRoutes:
    """Conservative: one chain per agent; action is required, silence is not proof."""
    def __init__(self):
        self.pending = {}
        self.lock = RLock()

    def observe(self, agent, conn, query, topic, *, empty=False, exact_target=None, results=None):
        if not agent:
            return
        query = query[:500]
        cues = frozenset(route_cues(topic[:500]))
        shown = frozenset(results[:5] if results is not None else ([exact_target] if exact_target else ()))
        with self.lock:
            previous = self.pending.pop(agent, None)
            if not cues or not route_cues(query):
                return
            store = CorrectionStore(conn)
            identity = store._identity()
            if (previous and not previous.candidates and previous.failed != query
                    and previous.identity == identity and monotonic() - previous.seen_at <= 300):
                shared = previous.topic & cues
                independent = shared - route_cues(query) - route_cues(previous.failed)
                if independent and len(shared) * 2 >= len(previous.topic | cues):
                    for node in shown - previous.shown:
                        original = store._original(node)
                        if original:
                            previous.candidates[node] = original[1]
                    if previous.candidates:
                        previous.successful = query
                        previous.context = ' '.join(sorted(independent))
                        self.pending[agent] = previous
                        return
            # Observation is not a failure label. A later explicit new link
            # must identify a newly recovered candidate before learning.
            if len(self.pending) < 32:
                self.pending[agent] = Episode(query, cues, seen_at=monotonic(), identity=identity, shown=shown)

    def act(self, agent, nodes):
        with self.lock:
            episode = self.pending.get(agent)
            if not episode:
                return
            matched = episode.candidates.keys() & nodes
            if len(matched) > 1 or (episode.acted and matched and episode.target not in matched):
                self.pending.pop(agent, None)
            elif len(matched) == 1:
                episode.target = next(iter(matched))
                episode.stamp = episode.candidates[episode.target]
                episode.acted = True

    def consolidate(self, agent, conn, scope):
        with self.lock:
            episode = self.pending.pop(agent, None)
        if not episode or not episode.acted or conn.in_transaction or monotonic() - episode.seen_at > 300:
            return False
        store = CorrectionStore(conn)
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            if store._identity() != episode.identity:
                return False
            original = store._original(episode.target)
            if not original or original[1] != episode.stamp:
                return False
            if conn.execute('''SELECT 1 FROM largo_plazo WHERE concepto<>? AND estado='activo'
                               AND contenido=? LIMIT 1''', (episode.target, original[0])).fetchone():
                return False
            for target, failed, successful, context, revoked in conn.execute(
                    'SELECT target,failed,successful,context,revoked FROM correction_routes_v1 WHERE scope=?', (scope,)):
                overlap = route_cues(episode.failed) & (route_cues(failed) | route_cues(successful))
                if overlap and ((revoked and target == episode.target) or
                                route_cues(context) & route_cues(episode.context)):
                    return False
            return store.confirm(confirmation='latente-' + uuid4().hex, scope=scope,
                                 target=episode.target, failed=episode.failed,
                                 successful=episode.successful, context=episode.context)
