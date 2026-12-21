"""Owner-opted copy pilot. Agent testimony is evidence, not authenticated human input."""
from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3
from time import monotonic, time
from typing import Annotated, Literal
from typing_extensions import TypedDict

from mcp.server.fastmcp import Context
from pydantic import Field

from core.local_routes_cli import SCOPE
from core.memory.correction_routes import CorrectionStore
from core.memory.route_confirmation_schema import PILOT, verify_route_confirmation_schema
from core.memory.route_signal_processing import _eligible
from core.mcp_server.route_detection import MODE, RouteDetection, detection_enabled
from core.paths import resolve_db_path
from core.route_pilot_copy import WEEK, verify_copy

ARM = 'BIORAG_RUTAS_PERMITIR_PROMOCION_EN_COPIA'
PREFIX = 'ruta-piloto-'
Candidate = Annotated[str, Field(strict=True, pattern=r'^[a-f0-9]{32}$')]
Evidence = Annotated[str, Field(strict=True, min_length=1, max_length=240)]


class PilotReceipt(TypedDict):
    estado: str
    modo: str


@contextmanager
def _write(conn):
    if conn.in_transaction:
        raise ValueError('Pilot requires an independent transaction')
    conn.execute('BEGIN IMMEDIATE')
    try:
        verify_route_confirmation_schema(conn)
        yield
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


class RoutePilot(RouteDetection):
    def __init__(self, context, mode):
        super().__init__(context, mode=mode)
        if not os.environ.get('BIORAG_PATH') or (mode == 'promocion' and os.environ.get(ARM) != '1'):
            raise ValueError('El piloto requiere BIORAG_PATH a una copia y permiso separado de promoción')
        self.database, self.created = verify_copy(resolve_db_path())
        self.pending = False
        self.receipts = {}

    def _enabled(self):
        return (detection_enabled() and os.environ.get(MODE) == self.mode
                and (self.mode != 'promocion' or os.environ.get(ARM) == '1'))

    def __call__(self, conn, query, topic, shown):
        if not self._enabled():
            return []
        if self._dbpath(conn) != self.database:
            return []
        if not self._open_budget(conn):
            return []
        return super().__call__(conn, query, topic, shown)

    @staticmethod
    def _dbpath(conn):
        return next((Path(path).resolve() for _, name, path in conn.execute('PRAGMA database_list')
                     if name == 'main' and path), None)

    def _open(self):
        if verify_copy(self.database) != (self.database, self.created):
            raise ValueError('La copia del piloto cambió')
        return sqlite3.connect(self.database.as_uri() + '?mode=rw', uri=True, timeout=0.025)

    def _open_budget(self, conn, *, for_verdict=True):
        if not 0 <= time() - self.created < WEEK:
            return False
        promotions, incidents = conn.execute(f"SELECT count(CASE WHEN outcome='promovida' THEN 1 END), "
                                            f"coalesce(sum(incorrect),0) FROM {PILOT}").fetchone()
        return incidents < 2 and (not for_verdict or promotions < 10)

    def verdict(self, session, ident, decision, evidence):
        with self.lock:
            c = self.candidate
            if not self._enabled() or session is not self.session or not c or ident != c[0]:
                return 'no_disponible'
            if not evidence.strip() or any(not ch.isprintable() for ch in evidence):
                return 'evidencia_no_valida'
            with closing(self._open()) as conn, _write(conn):
                store = CorrectionStore(conn)
                if store._identity() != c[6]:
                    return 'no_disponible'
                old = conn.execute(f'SELECT decision,evidence FROM {PILOT} WHERE candidate_id=?', (ident,)).fetchone()
                if old is not None:
                    return 'ya_registrado' if old == (decision, evidence) else 'conflicto'
                if not self._open_budget(conn) or monotonic() - c[7] > 300:
                    return 'no_disponible'
                original = store._original(c[1])
                if not original or original[1] != c[2]:
                    return 'no_disponible'
                outcome = 'sombra' if self.mode == 'sombra' else ('pendiente' if decision == 'confirmar' else 'descartada')
                conn.execute(f'INSERT INTO {PILOT}(candidate_id,mode,decision,evidence,outcome) VALUES (?,?,?,?,?)',
                             (ident, self.mode, decision, evidence, outcome))
            self.pending = outcome == 'pendiente'
            return 'registrado'

    def close(self, conn):
        with self.lock:
            if self.context().session is not self.session:
                return None
            if self.mode != 'promocion' or not self.pending:
                self.candidate = None
                self.observations.pending.clear()
                return None
            if conn.in_transaction:
                return 'ruta_procesamiento_diferido_transaccion_abierta'
            if self._dbpath(conn) != self.database or verify_copy(self.database) != (self.database, self.created):
                raise ValueError('La copia del piloto cambió')
            ident, target, stamp, first, second, topic, memory, observed = self.candidate
            with _write(conn):
                store = CorrectionStore(conn)
                if store._identity() != memory:
                    raise ValueError('La memoria del episodio cambió')
                row = conn.execute(f'SELECT mode,decision,outcome FROM {PILOT} WHERE candidate_id=?', (ident,)).fetchone()
                if row != ('promocion', 'confirmar', 'pendiente'):
                    raise ValueError('No hay veredicto del episodio pendiente')
                promoted = (self._enabled() and self._open_budget(conn) and monotonic() - observed <= 300
                            and _eligible(conn, store._original(target), target, stamp, first, second, topic, SCOPE))
                if promoted:
                    promoted = store.confirm(confirmation=PREFIX + ident, scope=SCOPE, target=target,
                                             failed=first, successful=second, context=topic)
                outcome = 'promovida' if promoted else 'abstenida'
                conn.execute(f'UPDATE {PILOT} SET outcome=? WHERE candidate_id=?', (outcome, ident))
            self.candidate, self.pending = None, False
            self.observations.pending.clear()
            self.receipts[ident] = outcome
            if len(self.receipts) > 20:
                self.receipts.pop(next(iter(self.receipts)))
            return {'candidata_id': ident, 'estado': outcome}

    def shown(self, suggestions):
        if not self._enabled():
            return False
        ids = {e['confirmation'][len(PREFIX):] for item in suggestions for e in item['evidence']
               if e['confirmation'].startswith(PREFIX)}
        with closing(self._open()) as conn, _write(conn):
            if not self._open_budget(conn, for_verdict=False):
                return False
            conn.executemany(f"UPDATE {PILOT} SET shown=shown+1 WHERE candidate_id=? AND outcome='promovida'",
                             [(ident,) for ident in ids])
        return True


def register(mcp, pilot):
    @mcp.tool()
    def confirmar_ruta(candidata_id: Candidate, veredicto: Literal['confirmar', 'descartar'],
                       frase_persona: Evidence, ctx: Context) -> PilotReceipt:
        """Registra una decisión inequívoca sobre la candidata vigente. Cita solo la frase humana indispensable.

        Es una declaración del agente, no una prueba de identidad humana. Un agradecimiento o un sí
        ambiguo no autorizan nada. No afirmes que guardaste un atajo al recibir un acuse de registro.
        Solo tras estado promovida del cierre o de estado_candidata_ruta, avisa una vez y con naturalidad.
        """
        try:
            return {'estado': pilot.verdict(ctx.session, candidata_id, veredicto, frase_persona),
                    'modo': pilot.mode}
        except (OSError, ValueError, sqlite3.Error):
            return {'estado': 'error_registro_veredicto', 'modo': pilot.mode}

    @mcp.tool()
    def estado_candidata_ruta(candidata_id: Candidate, ctx: Context) -> PilotReceipt:
        """Consultar si la candidata de esta sesión quedó efectivamente promovida; no guarda nada."""
        with pilot.lock:
            if ctx.session is pilot.session and candidata_id in pilot.receipts:
                return {'estado': pilot.receipts[candidata_id], 'modo': pilot.mode}
            return {'estado': 'no_disponible', 'modo': pilot.mode}

    for name in ('confirmar_ruta', 'estado_candidata_ruta'):
        tool = mcp._tool_manager.get_tool(name)
        model = tool.fn_metadata.arg_model
        model.model_config = {**model.model_config, 'extra': 'forbid'}
        model.model_rebuild(force=True)
        tool.parameters = model.model_json_schema(by_alias=True)
