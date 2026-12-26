"""Opt-in, observation-only candidates for one trusted MCP stdio session."""
import os
from threading import Lock
from uuid import uuid4

from mcp.server.session import ServerSession

from core.local_routes_cli import enabled
from core.memory.latent_routes import LatentRoutes

MODE = 'BIORAG_RUTAS_MODO'
DETECTION_NOTICE = '🛤️ CANDIDATA DE RUTA — revisa si el recuerdo responde la pregunta original. Solo observación.'


def detection_enabled():
    return enabled() and os.environ.get(MODE, 'off') in ('deteccion', 'sombra', 'promocion')


class RouteDetection:
    """The session owns the hypothesis. Never creates a permit or a verdict."""

    def __init__(self, context, *, mode='deteccion'):
        self.context = context
        self.mode = mode
        self.candidate = None
        self.session = None
        self.observations = LatentRoutes()
        self.lock = Lock()

    def __call__(self, connection, query, topic, shown):
        if not detection_enabled() or os.environ.get(MODE) != self.mode:
            return []
        session = self.context().session
        if not isinstance(session, ServerSession) or not self.lock.acquire(blocking=False):
            return []
        try:
            if self.session is None:
                self.session = session
            elif self.session is not session:
                return []
            if self.candidate is not None and self.mode != 'deteccion':
                return []  # One actionable candidate per episode.
            self.observations.observe('episode', connection, query, topic, results=shown)
            episode = self.observations.pending.get('episode')
            if episode is None:
                return []
            target = next((node for node in shown if node in episode.candidates), None)
            if target is None:
                return []
            ident = uuid4().hex
            if self.mode != 'deteccion':
                self.candidate = (ident, target, episode.candidates[target], episode.failed,
                                  episode.successful, episode.context, episode.identity, episode.seen_at)
            return [dict(candidata_id=ident, concepto=target, consulta_original=episode.failed,
                         reformulacion=episode.successful, modo=self.mode)]
        finally:
            self.lock.release()
