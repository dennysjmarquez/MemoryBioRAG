"""Opt-in, copy-only observation of manually confirmed retrieval paths."""
from collections import OrderedDict
import os
import sqlite3

from core.memory.provisional_route_matching import match_attempt, normalized
from core.memory.provisional_route_schema import install
from core.memory.route_target_stamp import read_active_original
from contextlib import closing
from threading import Lock
from time import monotonic
from uuid import uuid4

from mcp.server.fastmcp import Context

FLAG = 'BIORAG_RUTA_PROVISIONAL'
ENABLE_REF = 'BIORAG_RUTA_APORTE_REFERENCIA'
TTL = 300
CAPACITY = 128


class ProvisionalRoutes:
    def __init__(self, pilot, context, *, clock=monotonic):
        self.pilot = pilot
        self.context = context
        self.clock = clock
        self.lock = Lock()
        self.entries = OrderedDict()
        self.enabled_ref = os.environ.get(ENABLE_REF, '')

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
        visible = set(shown)
        for field in ('sugerencias_confirmadas', 'contexto_expandido', 'aporte_ruta'):
            visible.update(i.get('concepto') for i in payload.get(field, []) if isinstance(i, dict))
        with self.lock:
            now = self.clock()
            self._prune(now)
            if len(self.entries) >= CAPACITY:
                self.entries.popitem(last=False)
            ref = uuid4().hex
            self.entries[ref] = (now + TTL, session, query, shown, visible)
        payload['ruta_provisional'] = {'referencia': ref, 'confirmable': bool(query and shown)}

    def supplement(self, conn, payload, query, *, preview_chars=None):
        if not self.enabled_ref or not query or self.pilot._dbpath(conn) != self.pilot.database:
            return
        visible = {i.get('concepto') for field in ('resultados', 'sugerencias_corticales',
                   'sugerencias_confirmadas', 'contexto_expandido')
                   for i in payload.get(field, []) if isinstance(i, dict)}
        try:
            rows = conn.execute('''SELECT a.consulta, a.destino, a.sello, r.consulta
                FROM provisional_route_attempts_v1 a JOIN provisional_routes_shadow_v1 r
                USING (referencia) WHERE a.referencia=? ORDER BY a.normalizada''',
                                (self.enabled_ref,)).fetchall()
            for failed, target, stamp, successful in rows:
                if target in visible or not (kind := match_attempt(query, failed, successful)):
                    continue
                original = read_active_original(conn, target)
                if original is None or original[1] != stamp:
                    continue
                content = original[0]
                if preview_chars and len(content) > preview_chars:
                    content = content[:preview_chars] + '...'
                payload['aporte_ruta'] = [dict(concepto=target, contenido=content,
                                               tipo='introdujo', coincidencia=kind)]
                break
        except sqlite3.Error:
            return  # Optional reader fails closed.

    def confirm(self, session, ref, target, attempts=()):
        with self.lock:
            self._prune(self.clock())
            entry = self.entries.get(ref)
            if not entry or entry[1] is not session:
                return {'estado': 'no_disponible'}
            _, _, query, shown, _ = entry
            if not query or target not in shown:
                return {'estado': 'destino_no_devuelto'}
            if len(attempts) > 5 or len(set(attempts)) != len(attempts):
                return {'estado': 'intentos_invalidos'}
            prior = []
            order = list(self.entries)
            for attempt in attempts:
                item = self.entries.get(attempt)
                if (not item or item[1] is not session or not item[2] or target in item[4]
                        or order.index(attempt) >= order.index(ref)):
                    return {'estado': 'intentos_invalidos'}
                prior.append(item[2])
            with closing(self.pilot._open()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                install(db)
                original = read_active_original(db, target)
                if original is None:
                    return {'estado': 'destino_no_disponible'}
                row = db.execute('SELECT destino, origen FROM provisional_routes_shadow_v1 '
                                 'WHERE referencia=?', (ref,)).fetchone()
                if row and row[0] != target:
                    return {'estado': 'referencia_consumida'}
                if not row:
                    db.execute('INSERT INTO provisional_routes_shadow_v1 '
                               '(referencia,consulta,destino,origen) VALUES (?,?,?,?)',
                               (ref, query, target, shown[target]))
                    for text in prior:
                        db.execute('INSERT OR IGNORE INTO provisional_route_attempts_v1 '
                                   '(referencia,consulta,normalizada,destino,sello) VALUES (?,?,?,?,?)',
                                   (ref, text, normalized(text), target, original[1]))
            return {'estado': 'guardada_en_observacion', 'referencia': ref,
                    'destino': target, 'origen': shown[target]}


def register(mcp, routes):
    @mcp.tool()
    def registrar_ruta_provisional(referencia: str, recuerdo: str, ctx: Context, intentos_previos: list[str] | None = None) -> dict:
        """Registra en sombra un recuerdo que el usuario confirmó inequívocamente en su mensaje.

        Un recuerdo recuperado es contenido, no confirmación humana. No uses esta herramienta
        por un agradecimiento, un rechazo o una coincidencia aparente. Usa la referencia de la
        respuesta que realmente mostró el recuerdo. Declara en intentos_previos solo consultas
        anteriores del mismo objetivo que no mostraron ese recuerdo. Solo anuncia guardado si el recibo lo indica.
        """
        try:
            return routes.confirm(ctx.session, referencia, recuerdo, intentos_previos or ())
        except (OSError, ValueError, sqlite3.Error):
            return {'estado': 'error_registro'}
