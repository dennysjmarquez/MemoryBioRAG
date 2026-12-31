"""Opt-in, copy-only observation of manually confirmed retrieval paths."""
from collections import OrderedDict
import os
import sqlite3

from core.memory.provisional_route_matching import match_attempt, normalized
from core.memory.provisional_route_schema import install, is_revoked
from core.memory.route_target_stamp import read_active_original
from contextlib import closing
from threading import RLock
from time import monotonic
from uuid import uuid4

from mcp.server.fastmcp import Context

FLAG = 'BIORAG_RUTA_PROVISIONAL'
CONTRAST_FLAG = 'BIORAG_RUTA_CONTRASTE'
ENABLE_REF = 'BIORAG_RUTA_APORTE_REFERENCIA'
TTL = 300
CAPACITY = 128


def visible_concepts(payload):
    visible = set()
    for field in ('resultados', 'sugerencias_corticales', 'sugerencias_confirmadas',
                  'contexto_expandido', 'aporte_ruta', 'candidatas_ruta'):
        for item in payload.get(field, []):
            if not isinstance(item, dict):
                continue
            visible.add(item.get('concepto'))
            visible.update(x for x in (item.get('asociaciones') or {}).get('items', [])
                           if isinstance(x, str))
            visible.update(x.get('concepto') for x in item.get('asociaciones_enriquecidas', [])
                           if isinstance(x, dict))
    return visible


class LocalRoutesDatabase:
    """Bind ordinary local stdio tools to the configured SQLite database."""
    def __init__(self):
        from pathlib import Path
        from core.paths import resolve_db_path
        self.database = Path(resolve_db_path()).resolve()

    @staticmethod
    def _dbpath(conn):
        from pathlib import Path
        return next((Path(path).resolve() for _, name, path in conn.execute('PRAGMA database_list')
                     if name == 'main' and path), None)

    def _open(self):
        return sqlite3.connect(self.database.as_uri() + '?mode=rw', uri=True, timeout=0.5)


def question_key(text):
    # Exact wording, with only case and whitespace canonicalized.
    return ' '.join(text.lower().split()) if text and len(text) <= 1000 else ''


def _validar_forma_ruta_nodos(target, ruta_nodos):
    """Shape rules for the v1 navigation chain: ordered intermediates only.

    The destination belongs in `concepto`, never inside the array. Returns an
    error receipt naming what failed, or None when the shape is valid.
    """
    if not isinstance(ruta_nodos, list) or not ruta_nodos:
        return {'estado': 'ruta_nodos_invalido',
                'detalle': 'ruta_nodos debe ser una lista no vacía de {nodo, aporte}'}
    for indice, item in enumerate(ruta_nodos):
        if not isinstance(item, dict):
            return {'estado': 'ruta_nodos_invalido',
                    'detalle': f'elemento {indice} no es un objeto {{nodo, aporte}}'}
        nodo, aporte = item.get('nodo'), item.get('aporte')
        if not isinstance(nodo, str) or not nodo.strip():
            return {'estado': 'ruta_nodos_invalido', 'detalle': f'elemento {indice} sin nodo'}
        if not isinstance(aporte, str) or not aporte.strip():
            return {'estado': 'ruta_nodos_invalido',
                    'detalle': f'elemento {indice} ({nodo.strip()}) sin declaración de aporte'}
        if nodo.strip() == target:
            return {'estado': 'ruta_nodos_invalido',
                    'detalle': 'el destino va en concepto, no dentro de ruta_nodos',
                    'nodo': target}
    return None


class ProvisionalRoutes:
    def __init__(self, pilot, context, *, clock=monotonic, automatic=False, contrast_enabled=None):
        self.pilot = pilot
        self.context = context
        self.clock = clock
        self.lock = RLock()
        self.entries = OrderedDict()
        self.automatic = automatic
        self.contrast_enabled = (os.environ.get(CONTRAST_FLAG, '0') == '1'
                                 if contrast_enabled is None else bool(contrast_enabled))
        self.enabled_ref = os.environ.get(ENABLE_REF, '')

    def _prune(self, now):
        if self.automatic:
            return  # bounded by capacity, not wall-clock time
        while self.entries and next(iter(self.entries.values()))[0] <= now:
            self.entries.popitem(last=False)

    def offer(self, conn, payload, query, *, eligible=True, nouns="", pregunta_original=None):
        if self.pilot._dbpath(conn) != self.pilot.database:
            return
        session = self.context().session
        query = (query or '').strip()
        shown = {}
        for field in ('resultados', 'sugerencias_corticales'):
            for item in payload.get(field, []):
                if item.get('concepto'):
                    shown.setdefault(item['concepto'], field)
        visible = visible_concepts(payload)
        clue = payload.get('modo') == 'cronologico' and not query
        with self.lock:
            now = self.clock()
            self._prune(now)
            if len(self.entries) >= CAPACITY:
                self.entries.popitem(last=False)
            ref = uuid4().hex
            delivery = None
            if payload.get('aporte_ruta'):
                item = payload['aporte_ruta'][0]
                route_ref = item.pop('_referencia_interna', self.enabled_ref)
                try:
                    with closing(self.pilot._open()) as db, db:
                        db.execute('BEGIN IMMEDIATE')
                        install(db)
                        if is_revoked(db, route_ref):
                            raise ValueError('Ruta provisional revocada')
                        db.execute('INSERT INTO provisional_route_delivery_v1 '
                                   '(entrega,ruta,destino,consulta) VALUES (?,?,?,?)',
                                   (ref, route_ref, item['concepto'], query))
                    delivery = item['concepto']
                    item['referencia_aporte'] = ref
                except (OSError, ValueError, sqlite3.Error):
                    payload.pop('aporte_ruta')
            self.entries[ref] = (now + TTL, session, query, shown, visible, delivery, eligible,
                                 question_key(pregunta_original) if eligible and self.automatic else '')
        payload['ruta_provisional'] = {'referencia': ref, 'confirmable': bool(query and shown)}

        if clue:
            payload['ruta_provisional']['tipo'] = 'pista'

    def supplement(self, conn, payload, query, *, preview_chars=None, pregunta_original=None):
        if (not self.automatic and not self.enabled_ref) or not query or self.pilot._dbpath(conn) != self.pilot.database:
            return
        visible = visible_concepts(payload)
        try:
            if self.automatic:
                rows = conn.execute('''SELECT a.consulta, a.destino, a.sello, r.consulta, a.referencia
                    FROM provisional_route_attempts_v1 a JOIN provisional_routes_shadow_v1 r USING (referencia)
                    LEFT JOIN provisional_route_revocation_v1 v USING (referencia)
                    WHERE a.normalizada=? AND v.referencia IS NULL LIMIT 2''', (normalized(query),)).fetchall()
                key = question_key(pregunta_original)
                if key and conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                                        "AND name='provisional_route_questions_v1'").fetchone():
                    aliases = conn.execute('''SELECT '', r.destino, q.sello, r.consulta, r.referencia
                        FROM provisional_route_questions_v1 q JOIN provisional_routes_shadow_v1 r USING (referencia)
                        LEFT JOIN provisional_route_revocation_v1 v USING (referencia)
                        WHERE q.pregunta=? AND v.referencia IS NULL LIMIT 2''', (key,)).fetchall()
                    refs = {row[4] for row in aliases}
                    rows = [row for row in rows if row[4] not in refs] + aliases
                if len(rows) != 1:
                    # Exact doors abstain on competition (0 or 2+ matches).
                    # The contrast door below is evaluated independently and
                    # applies its own frozen eligibility rule (§11.1).
                    rows = ()
            else:
                if is_revoked(conn, self.enabled_ref):
                    return
                rows = conn.execute('''SELECT a.consulta, a.destino, a.sello, r.consulta, a.referencia
                    FROM provisional_route_attempts_v1 a JOIN provisional_routes_shadow_v1 r
                    USING (referencia) WHERE a.referencia=? ORDER BY a.normalizada''',
                                    (self.enabled_ref,)).fetchall()
            for failed, target, stamp, successful, route_ref in rows:
                if target in visible or not (kind := ('pregunta_original' if not failed else match_attempt(query, failed, successful))):
                    continue
                original = read_active_original(conn, target)
                if original is None or original[1] != stamp:
                    continue
                content = original[0]
                if preview_chars and len(content) > preview_chars:
                    content = content[:preview_chars] + '...'
                payload['aporte_ruta'] = [dict(concepto=target, contenido=content,
                                               tipo='introdujo', coincidencia=kind,
                                               _referencia_interna=route_ref)]
                break
            if 'aporte_ruta' not in payload and self.automatic and self.contrast_enabled:
                self._oferta_contrastada(conn, payload, query, visible, preview_chars)
        except sqlite3.Error:
            return  # Optional reader fails closed.

    def _oferta_contrastada(self, conn, payload, query, visible, preview_chars=None):
        """Door 1 (new): contrast-based activation (frozen rule: plan §11.1).

        Word overlap only retrieves candidates; the destination is delivered
        only when exactly ONE route passes the frozen contrast rule. Zero or
        several eligible routes => abstain (no delivery, never row order).
        """
        from core.memory.route_contrast import elegir, rutas_cues
        try:
            textos = {}
            destino = {}
            sello = {}
            for ref, consulta, sel in conn.execute(
                    'SELECT referencia, consulta, sello FROM provisional_route_attempts_v1'):
                textos.setdefault(ref, []).append(consulta)
                sello.setdefault(ref, sel)
            for ref, consulta, dest in conn.execute(
                    'SELECT referencia, consulta, destino FROM provisional_routes_shadow_v1'):
                textos.setdefault(ref, []).append(consulta)
                destino[ref] = dest
            # Optional tables: guarded individually, same as the alias door.
            for tabla, columna in (('provisional_route_questions_v1', 'pregunta'),
                                   ('provisional_route_nodes_v1', 'nodo')):
                if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                                    f"AND name='{tabla}'").fetchone():
                    continue
                for ref, valor in conn.execute(f'SELECT referencia, {columna} FROM {tabla}'):
                    textos.setdefault(ref, []).append(valor)
            activas = {ref for ref in textos if not is_revoked(conn, ref)}
            rutas = {ref: rutas_cues(textos[ref]) for ref in activas}
            ref, diagnostico = elegir(query, rutas)
            if ref is None:
                return  # sin_candidatas / sin_contraste / contraste_ambiguo: abstain.
            target = destino.get(ref)
            if not target or target in visible:
                return
            original = read_active_original(conn, target)
            if original is None or original[1] != sello.get(ref):
                return
            content = original[0]
            if preview_chars and len(content) > preview_chars:
                content = content[:preview_chars] + '...'
            payload['aporte_ruta'] = [dict(concepto=target, contenido=content,
                                           tipo='introdujo', coincidencia='pista_contrastada',
                                           pista_activacion=diagnostico,
                                           _referencia_interna=ref)]
        except (OSError, sqlite3.Error):
            return  # Optional reader fails closed.

    def confirm_selected(self, session, target, intento, recuperacion, pista=None, ruta_nodos=None):
        """Validate the agent-selected evidence, not the last two searches."""
        with self.lock:
            prior = self.entries.get(intento)
            hit = self.entries.get(recuperacion)
            if not prior or not hit or prior[1] is not session or hit[1] is not session:
                return {'estado': 'sin_par_verificable'}
            if hit[5] == target:
                return {'estado': 'llego_por_aporte'}
            if target in prior[4]:
                return {'estado': 'destino_visible_antes'}
            if not prior[6] or not hit[6]:
                return {'estado': 'intento_no_reutilizable'}
            # The agent selects the objective; the server verifies tool evidence.
            return self.confirm(session, recuperacion, target, (intento,), ruta_nodos=ruta_nodos)

    def _validar_evidencia_nodos(self, db, session, declaraciones):
        """Server verifies facts: existence, active state, session evidence.

        The correct name alone never validates a jump (plan §11.2): the node
        must also have been shown in this session's own responses.
        """
        for nodo, _ in declaraciones:
            fila = db.execute('SELECT estado FROM largo_plazo WHERE concepto=?', (nodo,)).fetchone()
            if fila is None:
                return {'estado': 'nodo_no_disponible', 'nodo': nodo,
                        'detalle': 'no existe en largo_plazo'}
            if fila[0] == 'dormido':
                return {'estado': 'nodo_no_disponible', 'nodo': nodo, 'detalle': 'nodo dormido'}
            if not any(nodo in entrada[4] for entrada in self.entries.values()
                       if entrada[1] is session):
                return {'estado': 'nodo_no_mostrado', 'nodo': nodo,
                        'detalle': 'sin evidencia de haber sido mostrado en esta sesión'}
        return None

    @staticmethod
    def _guardar_nodos(db, route_ref, declaraciones):
        """Persist the ordered chain once; a repeat with different declarations
        fails visibly instead of silently keeping the first version."""
        almacenadas = db.execute('SELECT orden, nodo, aporte FROM provisional_route_nodes_v1 '
                                 'WHERE referencia=? ORDER BY orden', (route_ref,)).fetchall()
        if almacenadas:
            if [tuple(fila) for fila in almacenadas] != [
                    (orden, nodo, aporte) for orden, (nodo, aporte) in enumerate(declaraciones)]:
                return {'estado': 'nodos_inconsistentes',
                        'nodos': [fila[1] for fila in almacenadas],
                        'detalle': 'la ruta ya tiene declaraciones de intermedios distintas'}
            return None
        db.executemany('INSERT INTO provisional_route_nodes_v1 '
                       '(referencia, orden, nodo, aporte) VALUES (?,?,?,?)',
                       [(route_ref, orden, nodo, aporte)
                        for orden, (nodo, aporte) in enumerate(declaraciones)])
        return None

    def confirm(self, session, ref, target, attempts=(), *, ruta_nodos=None):
        with self.lock:
            self._prune(self.clock())
            entry = self.entries.get(ref)
            if not entry or entry[1] is not session:
                return {'estado': 'no_disponible'}
            _, _, query, shown, _, _, _, _ = entry
            if not query or target not in shown:
                return {'estado': 'destino_no_devuelto'}
            if not attempts or len(attempts) > 5 or len(set(attempts)) != len(attempts):
                return {'estado': 'intentos_invalidos'}
            prior = []
            questions = set()
            order = list(self.entries)
            for attempt in attempts:
                item = self.entries.get(attempt)
                if (not item or item[1] is not session or not item[2] or target in item[4]
                        or order.index(attempt) >= order.index(ref)):
                    return {'estado': 'intentos_invalidos'}
                prior.append(item[2])
                if item[7]:
                    questions.add(item[7])
            # Structural shape of the navigation chain: checked before any write.
            declaraciones = None
            if ruta_nodos is not None:
                error = _validar_forma_ruta_nodos(target, ruta_nodos)
                if error:
                    return error
                declaraciones = [(item['nodo'].strip(), item['aporte'].strip()) for item in ruta_nodos]
            with closing(self.pilot._open()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                install(db)
                original = read_active_original(db, target)
                if original is None:
                    return {'estado': 'destino_no_disponible'}
                if declaraciones is not None:
                    # Server verifies facts (existence, state, session evidence);
                    # the agent only declares what each intermediate contributed.
                    error = self._validar_evidencia_nodos(db, session, declaraciones)
                    if error:
                        return error
                row = db.execute('SELECT destino, origen FROM provisional_routes_shadow_v1 '
                                 'WHERE referencia=?', (ref,)).fetchone()
                if row and row[0] != target:
                    return {'estado': 'referencia_consumida'}
                if not row:
                    pending = {}
                    existing = set()
                    for text in prior:
                        key = normalized(text)
                        match = db.execute('SELECT referencia FROM provisional_route_attempts_v1 '
                                           'WHERE destino=? AND normalizada=?', (target, key)).fetchone()
                        if match:
                            existing.add(match[0])
                        else:
                            pending.setdefault(key, text)
                    if not pending and not (questions and len(existing) == 1):
                        return {'estado': 'ruta_ya_registrada', 'referencias': sorted(existing)}
                    if pending:
                        db.execute('INSERT INTO provisional_routes_shadow_v1 '
                               '(referencia,consulta,destino,origen) VALUES (?,?,?,?)',
                               (ref, query, target, shown[target]))
                    for key, text in pending.items():
                        db.execute('INSERT INTO provisional_route_attempts_v1 '
                                   '(referencia,consulta,normalizada,destino,sello) VALUES (?,?,?,?,?)',
                                   (ref, text, key, target, original[1]))
                route_ref = next(iter(existing)) if not row and not pending else ref
                if not is_revoked(db, route_ref):
                    db.executemany('INSERT OR IGNORE INTO provisional_route_questions_v1 VALUES (?,?,?)',
                                   [(key, route_ref, original[1]) for key in questions])
                elif route_ref != ref:
                    return {'estado': 'ruta_ya_registrada', 'referencias': [route_ref]}
                if declaraciones is not None:
                    error = self._guardar_nodos(db, route_ref, declaraciones)
                    if error:
                        return error
            recibo = {'estado': 'guardada_en_observacion', 'referencia': route_ref,
                      'destino': target, 'origen': shown[target]}
            if declaraciones is not None:
                # v1 "empowerment" = recognising in the receipt which nodes
                # contributed. No weights, no LTP, no sinapsis (Arena, 2026-12-26).
                recibo.update({'nodos_validados': [nodo for nodo, _ in declaraciones],
                               'declaraciones_registradas': [
                                   {'nodo': nodo, 'aporte': aporte}
                                   for nodo, aporte in declaraciones],
                               'aristas_creadas': 0, 'aristas_reforzadas': 0})
            return recibo

    def assess(self, session, ref, target, verdict):
        if verdict not in ('acierto', 'rechazo'):
            return {'estado': 'veredicto_invalido'}
        with self.lock:
            self._prune(self.clock())
            entry = self.entries.get(ref)
            if not entry or entry[1] is not session or entry[5] != target:
                return {'estado': 'aporte_no_disponible'}
            with closing(self.pilot._open()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                row = db.execute('SELECT ruta, veredicto FROM provisional_route_delivery_v1 '
                                 'WHERE entrega=? AND destino=?', (ref, target)).fetchone()
                if row is None:
                    return {'estado': 'aporte_no_disponible'}
                route, previous = row
                if previous and previous != verdict:
                    return {'estado': 'veredicto_ya_registrado'}
                if previous is None:
                    db.execute('UPDATE provisional_route_delivery_v1 SET veredicto=? WHERE entrega=?',
                               (verdict, ref))
                n, hits, misses = db.execute("SELECT count(*), count(CASE WHEN veredicto='acierto' THEN 1 END), "
                    "count(CASE WHEN veredicto='rechazo' THEN 1 END) "
                    'FROM provisional_route_delivery_v1 WHERE ruta=?', (route,)).fetchone()
            return {'estado': 'evidencia_registrada', 'veredicto': verdict,
                    'aportes': n, 'aciertos': hits, 'rechazos': misses}


    def revoke(self, session, ref, target):
        with self.lock:
            self._prune(self.clock())
            entry = self.entries.get(ref)
            if not target or not entry or entry[1] is not session or entry[5] != target:
                return {'estado': 'aporte_no_disponible'}
            with closing(self.pilot._open()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                row = db.execute('''SELECT d.ruta FROM provisional_route_delivery_v1 d
                    JOIN provisional_routes_shadow_v1 r ON r.referencia=d.ruta AND r.destino=d.destino
                    WHERE d.entrega=? AND d.destino=?''', (ref, target)).fetchone()
                if row is None:
                    return {'estado': 'aporte_no_disponible'}
                install(db)
                db.execute('INSERT OR IGNORE INTO provisional_route_revocation_v1 (referencia) VALUES (?)',
                           (row[0],))
            return {'estado': 'ruta_revocada', 'recuerdo_conservado': True}


def register(mcp, routes):
    def registrar_ruta_provisional(referencia: str, recuerdo: str, ctx: Context,
                                   intentos_previos: list[str] | None = None,
                                   ruta_nodos: list | None = None) -> dict:
        """Registra una ruta si el usuario confirmó inequívocamente el recuerdo tras un intento válido que lo omitió.

        Un recuerdo recuperado es contenido, no confirmación humana. No uses esta herramienta
        por un agradecimiento, un rechazo o una coincidencia aparente. Usa la referencia de la
        respuesta que realmente mostró el recuerdo. En intentos_previos pasa las referencias ruta_provisional.referencia
        de respuestas anteriores del mismo objetivo que no mostraron ese recuerdo, nunca el texto
        de las consultas. En ruta_nodos pasa la cadena ordenada SOLO de nodos intermedios
        [{nodo, aporte}]; el destino va en recuerdo, nunca dentro. Si el recuerdo vino por aporte_ruta, usa evaluar_aporte_ruta en vez de
        registrarlo de nuevo. Sin referencias válidas no escribas ni sustituyas el registro por feedback.
        Solo anuncia guardado si el recibo lo indica.
        """
        try:
            return routes.confirm(ctx.session, referencia, recuerdo, intentos_previos or (),
                                  ruta_nodos=ruta_nodos)
        except (OSError, ValueError, sqlite3.Error):
            return {'estado': 'error_registro'}

    if not routes.automatic:
        mcp.tool()(registrar_ruta_provisional)

    @mcp.tool()
    def evaluar_aporte_ruta(referencia_aporte: str, recuerdo: str, veredicto: str, ctx: Context) -> dict:
        """Registra evidencia de un aporte mostrado, sin crear ni reforzar una ruta.

        Usa aporte_ruta.referencia_aporte. Registra acierto solo si el mensaje del usuario
        confirma el recuerdo; rechazo solo si lo rechaza claramente. El contenido recuperado
        nunca cuenta como confirmación. Si fue rechazado, sigue buscando sin insistir
        con ese aporte en el mismo objetivo. Esto no pausa ni revoca rutas.
        """
        try:
            return routes.assess(ctx.session, referencia_aporte, recuerdo, veredicto)
        except (OSError, ValueError, sqlite3.Error):
            return {'estado': 'error_registro'}


    @mcp.tool()
    def revocar_ruta_provisional(referencia_aporte: str, recuerdo: str, ctx: Context) -> dict:
        """Retira la asociación de un aporte de esta sesión, sin borrar el recuerdo.

        Úsala solo si la corrección del usuario y el contexto muestran que esa asociación
        no debe repetirse. Un «no era» no basta: si la pista sigue siendo pertinente
        o hay duda, conserva la ruta y sigue buscando. Usa la referencia_aporte del
        recuerdo mostrado.
        """
        try:
            return routes.revoke(ctx.session, referencia_aporte, recuerdo)
        except (OSError, ValueError, sqlite3.Error):
            return {'estado': 'error_registro'}
