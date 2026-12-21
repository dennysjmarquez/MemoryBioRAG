"""Preview emission on an explicitly supplied, dedicated episode; no tool registration."""
from contextlib import closing
from pathlib import Path
import sqlite3
from threading import Lock

from core.memory.correction_routes import CorrectionStore
from core.memory.latent_routes import LatentRoutes
from core.memory.route_confirmation_store import RouteConfirmationStore

VERDICT_CAUTION = 'Si no puedes comprobarlo, no confirmes.'
VERDICT_WARNING = ('🛤️ CANDIDATA DE RUTA — revisa la pregunta original. '
                   'candidatas_ruta contiene la candidata y su candidata_id para confirmar_ruta. '
                   f'{VERDICT_CAUTION}')
WARNING = f'{VERDICT_WARNING} La herramienta de veredicto aún no está disponible en esta entrega.'
ERROR = '⚠️ error_emision_candidatas — No se emitió una candidata; los resultados de búsqueda se conservan.'
WRITE_TIMEOUT = 0.025


class RouteEmission:
    """Single dedicated episode. Owner supplies its scope and rotates/closes it explicitly."""
    def __init__(self, database, *, scope, instance):
        self.database = Path(database).resolve().as_uri() + "?mode=rw"
        self.scope = scope
        self.instance = instance
        self.observations = LatentRoutes()
        self.lock = Lock()
        self._counts_lock = Lock()
        self._skipped_concurrent = 0

    @property
    def skipped_concurrent(self):
        with self._counts_lock:
            return self._skipped_concurrent

    def __call__(self, read_connection, query, topic, results):
        # Serialize observations without making a concurrent search wait for a writer.
        if not self.lock.acquire(blocking=False):
            with self._counts_lock:
                self._skipped_concurrent += 1
            return []  # Preview is optional; no false error for concurrent observation.
        try:
            if CorrectionStore(read_connection)._identity() != self.scope.memory:
                return []
            self.observations.observe(self.scope.episode, read_connection, query, topic, results=results)
            episode = self.observations.pending.get(self.scope.episode)
            if not episode or not episode.candidates:
                return []
            target = next((node for node in results if node in episode.candidates), None)
            if target is None:
                return []
            with closing(sqlite3.connect(self.database, uri=True, timeout=WRITE_TIMEOUT)) as conn:
                if CorrectionStore(conn)._identity() != self.scope.memory:
                    return []
                candidate = RouteConfirmationStore(conn, instance=self.instance).register_candidate(
                    scope=self.scope, target=target, stamp=episode.candidates[target],
                    failed_query=episode.failed, reformulation=episode.successful,
                    context=episode.context, enabled=True,
                )
            if candidate is None:
                return []
            return [dict(candidata_id=candidate, concepto=target, consulta_original=episode.failed,
                         reformulacion=episode.successful, argumentos={
                             verdict: dict(candidata_id=candidate, veredicto=verdict)
                             for verdict in ('confirmar', 'descartar')
                         })]
        finally:
            self.lock.release()


def add_emission(payload, warnings, emit, *args, verdict_preview=False, emit_warning=True, detection_only=False):
    """Degrade only the auxiliary operation; never swallow a retrieval failure."""
    try:
        candidates = emit(*args)
    except Exception:
        warnings.append(ERROR)
        return
    if candidates:
        if detection_only:
            from core.mcp_server.route_detection import DETECTION_NOTICE

            payload['candidatas_ruta'] = candidates
            if emit_warning:
                warnings.append(DETECTION_NOTICE if candidates[0]['modo'] == 'deteccion' else
                                '🛤️ CANDIDATA DE RUTA — comprueba si responde la pregunta original. '
                                'Usa confirmar_ruta solo con una respuesta humana inequívoca.')
            return
        payload['candidatas_ruta'] = [
            {**candidate, 'instruccion': VERDICT_CAUTION} for candidate in candidates
        ]
        if emit_warning:
            warnings.append(VERDICT_WARNING if verdict_preview else WARNING)
