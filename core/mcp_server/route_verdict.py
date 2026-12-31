"""Dedicated stdio preview for explicit route verdicts; not the normal server."""
from contextlib import closing
import sqlite3
from threading import Lock
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.session import ServerSession
from pydantic import Field

from core.local_routes_cli import SCOPE, enabled
from core.paths import resolve_db_path
from core.memory.correction_routes import CorrectionStore
from core.memory.route_confirmation_store import RouteConfirmationStore
from core.memory.route_signal_processing import RouteSignalProcessing
from core.mcp_server import consolidation, session, synapses
from core.mcp_server.route_emission import RouteEmission, WRITE_TIMEOUT
from core.mcp_server.search import register as register_search

CandidateId = Annotated[str, Field(strict=True, pattern=r'^[0-9a-f]{32}$', min_length=32, max_length=32)]


class VerdictResponse(TypedDict):
    estado: str
    mensaje: str


class LeasedRouteFastMCP(FastMCP):
    """Hold the shared in-flight lease while a tool runs.

    F2 (core.memory_service) releases the SQLite connection after 30 s of idle
    and only defers while ``_in_flight_count > 0``. The normal server already
    holds that lease through ``version_aware_server_class``; this preview server
    did not, so a tool longer than the idle timeout (``contexto_fin`` running
    the auto-sleep for >30 s) had its connection closed mid-execution and failed
    with "Cannot operate on a closed database".
    """

    async def call_tool(self, name, arguments):
        from core.memory_service import active_request
        with active_request():
            return await super().call_tool(name, arguments)


class DedicatedRouteSession:
    """Bind one preview episode to the first actual MCP ServerSession using it."""
    def __init__(self, emitter):
        self.emitter = emitter
        self._session = None
        self._lock = Lock()

    def accepts(self, session, *, bind=False):
        if not isinstance(session, ServerSession):
            return False
        with self._lock:
            if bind and self._session is None:
                self._session = session
            return self._session is session

    def verdict(self, session, candidate_id, verdict):
        if not enabled() or not self.accepts(session):
            return 'no_disponible'
        try:
            with closing(sqlite3.connect(self.emitter.database, uri=True, timeout=WRITE_TIMEOUT)) as db:
                if CorrectionStore(db)._identity() != self.emitter.scope.memory:
                    return 'no_disponible'
                return RouteConfirmationStore(db, instance=self.emitter.instance).record_verdict(
                    candidate_id=candidate_id, scope=self.emitter.scope, verdict=verdict, enabled=True)
        except sqlite3.Error:
            return 'error_registro_veredicto'


def build_dedicated_route_server(database, *, scope, instance, metrics=None, emit_route_warning=True):
    """Build only for an operator-provided dedicated stdio connection and isolated database.

    Does not launch a server, infer exclusivity, or register anything on the normal catalog.
    """
    if Path(database).resolve() != Path(resolve_db_path()).resolve():
        raise ValueError('Dedicated preview and recordar must use the same configured database')
    if instance.database != Path(database).resolve():
        raise ValueError('Dedicated preview requires a database-bound episode instance')
    mcp = LeasedRouteFastMCP('biorag-rutas-preview')
    dedicated = DedicatedRouteSession(RouteEmission(database, scope=scope, instance=instance))

    if metrics is not None:
        metrics['skipped_concurrent'] = 0
        metrics['error_procesamiento_rutas'] = 0

    def emit(*args):
        if not dedicated.accepts(mcp.get_context().session, bind=True):
            return []
        try:
            return dedicated.emitter(*args)
        finally:
            if metrics is not None:
                metrics['skipped_concurrent'] = dedicated.emitter.skipped_concurrent

    register_search(mcp, local_stdio=True, route_emission=emit, verdict_preview=True,
                    emit_route_warning=emit_route_warning)
    processing = RouteSignalProcessing(scope=scope, instance=instance, route_scope=SCOPE)

    def route_sleep(conn):
        if not dedicated.accepts(mcp.get_context().session, bind=True):
            return None
        if conn.in_transaction:
            return 'ruta_procesamiento_diferido_transaccion_abierta'
        try:
            return processing(conn, enabled=enabled())
        except Exception:
            if metrics is not None:
                metrics['error_procesamiento_rutas'] += 1
            raise  # The shared sleep boundary produces the stable public status.

    consolidation.register(mcp, route_sleep=route_sleep)
    session.register(mcp, route_sleep=route_sleep)
    synapses.register(mcp)

    if not enabled():
        return mcp

    @mcp.tool()
    def confirmar_ruta(candidata_id: CandidateId, veredicto: Literal['confirmar', 'descartar'], ctx: Context) -> VerdictResponse:
        """Resolver una candidata de candidatas_ruta de recordar, por su candidata_id.

        Comprueba si responde la pregunta original. Indica confirmar o descartar explícitamente.
        No promueve una ruta, no une recuerdos y no cambia pesos.
        """
        state = dedicated.verdict(ctx.session, candidata_id, veredicto)
        messages = {
            'registrar': ('registrado', '✅ VEREDICTO REGISTRADO — No se aprendió ninguna ruta.'),
            'ya_registrado': ('ya_registrado', 'ℹ️ VEREDICTO YA REGISTRADO — No hubo aprendizaje nuevo.'),
            'conflicto': ('conflicto', '⚠️ VEREDICTO EN CONFLICTO — Conserva el primer veredicto.'),
            'no_disponible': ('no_disponible', '⚠️ CANDIDATA NO DISPONIBLE — Usa una candidata vigente de recordar.'),
            'error_registro_veredicto': ('error_registro_veredicto', '⚠️ NO SE PUDO REGISTRAR — Reintenta el mismo veredicto.'),
        }
        status, message = messages[state]
        return {'estado': status, 'mensaje': message}

    # FastMCP 1.x builds an argument model per tool and validates it before invoking
    # the handler. Tighten only this model; do not change validation for legacy tools.
    tool = mcp._tool_manager.get_tool('confirmar_ruta')
    model = tool.fn_metadata.arg_model
    model.model_config = {**model.model_config, 'extra': 'forbid'}
    model.model_rebuild(force=True)
    tool.parameters = model.model_json_schema(by_alias=True)
    return mcp
