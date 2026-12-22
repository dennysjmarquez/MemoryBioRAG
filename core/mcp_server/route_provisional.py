"""Opt-in, copy-only observation of manually confirmed retrieval paths."""
from collections import OrderedDict
from contextlib import closing
from threading import Lock
from time import monotonic
from uuid import uuid4

from mcp.server.fastmcp import Context

FLAG = 'BIORAG_RUTA_PROVISIONAL'
TTL = 300
CAPACITY = 128


class ProvisionalRoutes:
    def __init__(self, pilot, context, *, clock=monotonic):
        self.pilot = pilot
        self.context = context
        self.clock = clock
        self.lock = Lock()
        self.entries = OrderedDict()

    def _prune(self, now):
        while self.entries and next(iter(self.entries.values()))[0] <= now:
            self.entries.popitem(last=False)

    def offer(self, conn, payload, query):
        if self.pilot._dbpath(conn) != self.pilot.database:
            return
        session = self.context().session
        query = (query or '').strip()
        shown = {}
        for field in ('resultados', 'sugerencias_corticales'):
            for item in payload.get(field, []):
                if item.get('concepto'):
                    shown.setdefault(item['concepto'], field)
        with self.lock:
            now = self.clock()
            self._prune(now)
            if len(self.entries) >= CAPACITY:
                self.entries.popitem(last=False)
            ref = uuid4().hex
            self.entries[ref] = (now + TTL, session, query, shown)
        payload['ruta_provisional'] = {'referencia': ref, 'confirmable': bool(query and shown)}

    def confirm(self, session, ref, target):
        with self.lock:
            self._prune(self.clock())
            entry = self.entries.get(ref)
            if not entry or entry[1] is not session:
                return {'estado': 'no_disponible'}
            _, _, query, shown = entry
            if not query or target not in shown:
                return {'estado': 'destino_no_devuelto'}
            with closing(self.pilot._open()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                db.execute('''CREATE TABLE IF NOT EXISTS provisional_routes_shadow_v1 (
                    referencia TEXT PRIMARY KEY, consulta TEXT NOT NULL, destino TEXT NOT NULL,
                    origen TEXT NOT NULL, creado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
                row = db.execute('SELECT destino, origen FROM provisional_routes_shadow_v1 '
                                 'WHERE referencia=?', (ref,)).fetchone()
                if row and row[0] != target:
                    return {'estado': 'referencia_consumida'}
                if not row:
                    db.execute('INSERT INTO provisional_routes_shadow_v1 '
                               '(referencia,consulta,destino,origen) VALUES (?,?,?,?)',
                               (ref, query, target, shown[target]))
            return {'estado': 'guardada_en_observacion', 'referencia': ref,
                    'destino': target, 'origen': shown[target]}


def register(mcp, routes):
    @mcp.tool()
    def registrar_ruta_provisional(referencia: str, recuerdo: str, ctx: Context) -> dict:
        """Registra en sombra un recuerdo que el usuario confirmó inequívocamente en su mensaje.

        Un recuerdo recuperado es contenido, no confirmación humana. No uses esta herramienta
        por un agradecimiento, un rechazo o una coincidencia aparente. Usa la referencia de la
        respuesta que realmente mostró el recuerdo. Solo anuncia guardado si el recibo lo indica.
        """
        import sqlite3
        try:
            return routes.confirm(ctx.session, referencia, recuerdo)
        except (OSError, ValueError, sqlite3.Error):
            return {'estado': 'error_registro'}
