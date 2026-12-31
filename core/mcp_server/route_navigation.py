"""Opt-in local navigation overlay. Does not write ordinary memories or synapses."""
import json
import re
import sqlite3
import unicodedata
from collections import OrderedDict
from contextlib import closing
from time import time
from uuid import uuid4

from mcp.server.fastmcp import Context

from core.memory.route_target_stamp import read_active_original
from core.mcp_server.route_provisional import ProvisionalRoutes

FLAG = 'BIORAG_RUTA_NAVEGACION'
DAY = 86400
ROLES = ('contexto', 'intencion', 'distintiva')


def install(db):
    db.execute('''CREATE TABLE IF NOT EXISTS navigation_route_v1(
        id TEXT PRIMARY KEY, nombre TEXT NOT NULL UNIQUE, destino TEXT NOT NULL, sello TEXT NOT NULL,
        huella TEXT NOT NULL, actividad REAL NOT NULL, retirada INTEGER NOT NULL DEFAULT 0)''')
    db.execute('''CREATE TABLE IF NOT EXISTS navigation_capture_v1(
        recuperacion TEXT PRIMARY KEY, ruta TEXT NOT NULL, sesion TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS navigation_delivery_v1(
        id TEXT PRIMARY KEY, ruta TEXT NOT NULL, sesion TEXT NOT NULL, destino TEXT NOT NULL,
        creado REAL NOT NULL, consumido INTEGER NOT NULL DEFAULT 0)''')
    db.execute('''CREATE TABLE IF NOT EXISTS navigation_credit_v1(
        ruta TEXT NOT NULL, sesion TEXT NOT NULL, entrega TEXT NOT NULL UNIQUE,
        PRIMARY KEY(ruta,sesion))''')

    db.execute('''CREATE TABLE IF NOT EXISTS navigation_verdict_v2(
        entrega TEXT PRIMARY KEY, solicitud TEXT NOT NULL, resultado TEXT NOT NULL)''')
    db.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS navigation_fts_v2 USING fts5(
        ruta UNINDEXED, tipo UNINDEXED, origen UNINDEXED, texto, tokenize='unicode61 remove_diacritics 2')""")
    db.execute('CREATE TABLE IF NOT EXISTS navigation_indexed_v2(ruta TEXT PRIMARY KEY)')
    db.execute('''CREATE TABLE IF NOT EXISTS navigation_door_audit_v3(
        id TEXT PRIMARY KEY, ruta TEXT NOT NULL, sesion TEXT NOT NULL, destino TEXT NOT NULL,
        puertas TEXT NOT NULL, tipo TEXT NOT NULL, usada INTEGER, confirmada INTEGER)''')
    for rid, name, raw in db.execute('SELECT id,nombre,huella FROM navigation_route_v1 WHERE retirada=0 '
                                     'AND id NOT IN (SELECT ruta FROM navigation_indexed_v2)').fetchall():
        index_route(db, rid, name, json.loads(raw))


def index_route(db, rid, name, footprint):
    if footprint.get('tipo') == 'reformulacion_propia':
        first = footprint['consultas'][0]
        db.execute('INSERT INTO navigation_fts_v2 VALUES (?,?,?,?)',
                   (rid, 'pregunta_original', first['referencia'], first['pregunta_original']))
        db.execute('INSERT INTO navigation_indexed_v2 VALUES (?)', (rid,))
        return
    entries = [('nombre', '', name)]
    for turn in footprint.get('consultas', []):
        ref = turn.get('referencia', '')
        entries.extend((kind, ref, turn.get(kind)) for kind in ('query', 'pregunta_original'))
        entries.extend(('parafrasis', ref, v) for v in turn.get('parafrasis', []))
    for step in footprint.get('saltos', []):
        entries.append(('pista', step['nodo'], step['pista']))
        entries.extend(('sinonimo_nodo_fuente', step['nodo'], v) for v in step.get('alias_fuente', []))
    entries.extend(('senal_'+role, '', v) for role, values in footprint['senales'].items() for v in values)
    db.executemany('INSERT INTO navigation_fts_v2 VALUES (?,?,?,?)',
                   ((rid, kind, origin, text) for kind, origin, text in set(entries) if text))
    db.execute('INSERT INTO navigation_indexed_v2 VALUES (?)', (rid,))


def retire(db, rid):
    db.execute('UPDATE navigation_route_v1 SET retirada=1 WHERE id=?', (rid,))
    db.execute('DELETE FROM navigation_fts_v2 WHERE ruta=?', (rid,))


def lookup(db, q):
    terms = list(dict.fromkeys(tokens(q)))[:128]
    if not terms:
        return {}
    expr = ' OR '.join('"'+word+'"' for word in terms)
    found = {}
    rows = db.execute(
        'SELECT ruta,tipo,origen,texto FROM navigation_fts_v2 WHERE navigation_fts_v2 MATCH ? '
        'ORDER BY bm25(navigation_fts_v2), ruta, tipo, origen, texto LIMIT 513', (expr,)).fetchall()
    if len(rows) > 512:
        return {}  # Never resolve a winner from a truncated competitor set.
    for rid, kind, origin, text in rows:
        found.setdefault(rid, []).append((kind, origin, text))
    return found


def tokens(text):
    if not isinstance(text, str):
        raise ValueError('Se esperaba texto')
    raw = unicodedata.normalize('NFKD', text.casefold())
    return re.findall(r'[^\W\d_]+', ''.join(c for c in raw if not unicodedata.combining(c)))


def contains(text, phrase):
    source, needle = tokens(text), tokens(phrase)
    return bool(needle) and any(source[i:i+len(needle)] == needle
                                for i in range(len(source)-len(needle)+1))


def audit(db, rid, sid, target, doors, kind):
    ref = uuid4().hex
    db.execute('INSERT INTO navigation_door_audit_v3(id,ruta,sesion,destino,puertas,tipo) VALUES (?,?,?,?,?,?)',
               (ref, rid, sid, target, json.dumps(doors, ensure_ascii=False), kind))
    return ref


def lifecycle(db, row, now):
    rid, _, _, _, _, last, retired = row
    if retired or now-last >= 60*DAY:
        retire(db, rid)
        return 'retirada'
    credits = db.execute('SELECT count(*) FROM navigation_credit_v1 WHERE ruta=?', (rid,)).fetchone()[0]
    return 'activa' if credits >= 2 and now-last < 30*DAY else 'observacion'


class NavigationRoutes(ProvisionalRoutes):
    def __init__(self, *args, wall=time, **kwargs):
        super().__init__(*args, **kwargs)
        self.wall = wall
        self.turns = OrderedDict()
        self.sessions = {}

    def _session(self, session):
        # Tokens are minted by the server, and restart invalidates in-flight receipts.
        key = id(session)
        if key not in self.sessions:
            if len(self.sessions) >= 128:
                self.sessions.pop(next(iter(self.sessions)))
            self.sessions[key] = (session, uuid4().hex)
        return self.sessions[key][1]

    def offer(self, conn, payload, query, *, eligible=True, nouns='', pregunta_original=None, parafrasis=()):
        super().offer(conn, payload, query, eligible=eligible, nouns=nouns, pregunta_original=pregunta_original)
        if not eligible or self.pilot._dbpath(conn) != self.pilot.database:
            return
        ref = payload.get('ruta_provisional', {}).get('referencia')
        if not ref:
            return
        session = self.context().session
        with self.lock:
            sid = self._session(session)
            shown = {}
            for item in payload.get('resultados', []):
                fragments = [item.get('contenido', '') or '']
                fragments.extend((item.get('asociaciones') or {}).get('items', []))
                fragments.extend(x.get('concepto', '') for x in item.get('asociaciones_enriquecidas', []))
                shown[item['concepto']] = tuple(x for x in fragments if isinstance(x, str))
            self.turns[ref] = (sid, query, pregunta_original, shown, bool(payload.get('aporte_ruta')), tuple(parafrasis or ()))
            if len(self.turns) > 128:
                self.turns.popitem(last=False)
            if payload.get('aporte_ruta'):
                return  # Literal/alias supplements retain precedence.
            try:
                with closing(self.pilot._open()) as db, db:
                    db.execute('BEGIN IMMEDIATE')
                    install(db)
                    exact, candidates = {}, {}
                    now = self.wall()
                    question = pregunta_original or query
                    indexed = lookup(db, question)
                    visible = {item.get('concepto') for field in
                               ('resultados', 'sugerencias_corticales', 'sugerencias_confirmadas', 'contexto_expandido')
                               for item in payload.get(field, [])}
                    for rid, evidence in indexed.items():
                        row = db.execute('SELECT * FROM navigation_route_v1 WHERE id=? AND retirada=0', (rid,)).fetchone()
                        if row is None or lifecycle(db, row, now) == 'retirada':
                            continue
                        _, name, target, stamp, raw, _, _ = row
                        original = read_active_original(db, target)
                        if original is None or original[1] != stamp:
                            continue
                        footprint = json.loads(raw)
                        roles = [role for role, values in footprint['senales'].items()
                                 if any(contains(question, v) for v in values)]
                        precise = [(k, o, t) for k, o, t in evidence if contains(question, t)]
                        if footprint.get('tipo') == 'reformulacion_propia':
                            if precise or len(roles) == len(ROLES):
                                candidates.setdefault(target, dict(
                                    concepto=target, ruta=name, tipo='pista_no_confirmada',
                                    roles=roles, _rid=rid,
                                    coincidencias=[dict(tipo=k, origen=o, texto=t) for k,o,t in precise],
                                    reformulacion_sugerida=footprint['consultas'][-1]['query']))
                            continue  # A successful query is not a verified equivalence or a winner.
                        if len(roles) == len(ROLES):
                            exact.setdefault(target, (rid, original[0]))
                        if len(roles) >= 2 or any(k in {'nombre', 'pista'} or len(tokens(t)) >= 2 for k, _, t in precise):
                            hint = dict(concepto=target, ruta=name, tipo='pista_no_confirmada',
                                        roles=roles, _rid=rid, coincidencias=[dict(tipo=k, origen=o, texto=t)
                                                                  for k,o,t in precise[:4]])
                            previous = candidates.get(target)
                            if previous is None or len(roles) > len(previous['roles']):
                                candidates[target] = hint
                    if len(exact) != 1:
                        hints = [v for k,v in candidates.items() if k not in visible]
                        if hints:
                            hints = sorted(hints, key=lambda x: (-len(x['roles']), x['concepto']))[:3]
                            for hint in hints:
                                hint['referencia_pista'] = audit(db, hint.pop('_rid'), sid, hint['concepto'],
                                                                 hint['coincidencias'], 'pista')
                            payload['pistas_navegacion'] = hints
                        return
                    target, (rid, content) = next(iter(exact.items()))
                    if target in visible:
                        return
                    doors = next((v['coincidencias'] for k,v in candidates.items() if k == target and v['_rid'] == rid), [])
                    delivery = audit(db, rid, sid, target, doors, 'aporte')
                    db.execute('INSERT INTO navigation_delivery_v1 VALUES (?,?,?,?,?,0)',
                               (delivery, rid, sid, target, now))
                payload['aporte_ruta'] = [dict(concepto=target, contenido=content[:1500],
                    tipo='navegacion', referencia_aporte=delivery)]
                self.turns[ref] = (sid, query, pregunta_original, shown, True, tuple(parafrasis or ()))
            except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
                return

    def capture(self, session, target, name, start, declaration):
        with self.lock, closing(self.pilot._open()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            install(db)
            sid = self._session(session)
            kind = declaration.get('tipo', 'puente_nodo')
            if kind not in ('puente_nodo', 'reformulacion_propia'):
                raise ValueError('Tipo de recorrido inválido')
            own = kind == 'reformulacion_propia'
            steps, signals = declaration['saltos'], declaration['senales']
            if not isinstance(steps, list) or not 1 <= len(steps) <= 25 or set(signals) != set(ROLES):
                raise ValueError('Declaración inválida')
            refs = [start] + [p['siguiente'] for p in steps]
            order = list(self.turns)
            positions = [order.index(ref) for ref in refs]
            turns = [self.turns[ref] for ref in refs]
            if (positions != sorted(set(positions)) or any(t[0] != sid or t[4] for t in turns)
                    or target in turns[0][3] or target not in turns[-1][3]):
                raise ValueError('Recorrido no verificable')
            verification = None
            if own:
                if (any(set(p) != {'siguiente'} for p in steps)
                        or not turns[0][2] or any(t[2] != turns[0][2] for t in turns)
                        or any(target in t[3] for t in turns[:-1])
                        or len({tuple(tokens(t[1])) for t in turns}) != len(turns)):
                    raise ValueError('Reformulaciones no verificables')
                verification = declaration.get('verificacion')
                if verification is not None:
                    reviewed = self.turns[verification]
                    if (order.index(verification) <= positions[-1] or reviewed[0] != sid
                            or reviewed[4] or target not in reviewed[3]
                            or reviewed[2] != turns[0][2]):
                        raise ValueError('Verificación no trazable')
            old_capture = db.execute('SELECT ruta FROM navigation_capture_v1 WHERE recuperacion=?', (refs[-1],)).fetchone()
            if old_capture:
                existing = db.execute('SELECT * FROM navigation_route_v1 WHERE id=?', old_capture).fetchone()
                if (existing[2] != target
                        or (json.loads(existing[4]).get('tipo') == 'reformulacion_propia') != own):
                    raise ValueError('La recuperación ya se usó para otro destino')
                return {'estado': lifecycle(db, existing, self.wall()), 'ruta': existing[0], 'repetido': True}
            first = turns[0][2] or turns[0][1]
            if not all(contains(first, v) for v in signals.values()) or len({tuple(tokens(v)) for v in signals.values()}) != 3:
                raise ValueError('Señales no verificadas en la entrada')
            groups = {r: [signals[r]] for r in ROLES}
            bridges, evidence_steps = [], []
            for step, before, after in zip(steps, turns, turns[1:]):
                if own:
                    continue
                node = step['nodo']
                if node == target or not any(contains(v, step['pista']) for v in before[3].get(node, ())):
                    raise ValueError('Pista no mostrada')
                # Existing aliases belong to the source, not to the champion or to the observed bridge.
                cols = {r[1] for r in db.execute('PRAGMA table_info(largo_plazo)')}
                aliases = db.execute('SELECT sinonimos FROM largo_plazo WHERE concepto=?', (node,)).fetchone() if 'sinonimos' in cols else None
                alias_list = [v.strip() for v in re.split(r'[,;]', aliases[0] or '') if v.strip()][:16] if aliases else []
                evidence_steps.append(dict(nodo=node, pista=step['pista'], origen=refs[len(evidence_steps)],
                                           siguiente=step['siguiente'], puente=step.get('puente'), alias_fuente=alias_list))
                pair = step.get('puente')
                if pair is not None:
                    role, a, b = (pair[k] for k in ('rol', 'antes', 'despues'))
                    if (role not in groups or tokens(a) == tokens(b) or not any(contains(v, a) for v in (before[1], *before[5]))
                            or not any(contains(v, b) for v in (after[1], *after[5])) or not any(tokens(a) == tokens(v) for v in groups[role])):
                        raise ValueError('Puente no verificable')
                    groups[role].append(b)
                    bridges.append(pair)
            original = read_active_original(db, target)
            if original is None or (not own and not bridges):
                raise ValueError('Sin campeón activo o puente verificable')
            key = '_'.join(tokens(name))
            if not key or db.execute('SELECT 1 FROM navigation_route_v1 WHERE nombre=?', (key,)).fetchone():
                raise ValueError('Nombre de ruta ya reservado, incluso si está retirada')
            rid = uuid4().hex
            footprint = dict(senales=groups, equivalencias_observadas=bridges, saltos=evidence_steps,
                             consultas=[dict(query=t[1], pregunta_original=t[2], parafrasis=t[5], referencia=r)
                                        for t,r in zip(turns,refs)])
            if own:
                footprint.update(tipo=kind, llegada=refs[-1], verificacion=verification)
            db.execute('INSERT INTO navigation_route_v1 VALUES (?,?,?,?,?,?,0)',
                       (rid, key, target, original[1], json.dumps(footprint), self.wall()))
            index_route(db, rid, key, footprint)
            db.execute('INSERT INTO navigation_capture_v1 VALUES (?,?,?)', (refs[-1], rid, sid))
            return {'estado': 'guardada_en_observacion', 'ruta': rid, 'huella': footprint}

    def assess_navigation(self, session, receipt, target, used, confirmed, *, revoke=False):
        with self.lock, closing(self.pilot._open()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            install(db)
            sid = self._session(session)
            delivery = db.execute('SELECT ruta, creado, consumido FROM navigation_delivery_v1 '
                                  'WHERE id=? AND sesion=? AND destino=?', (receipt, sid, target)).fetchone()
            if delivery is None:
                hint = db.execute('SELECT ruta,usada,confirmada FROM navigation_door_audit_v3 '
                                  "WHERE id=? AND sesion=? AND destino=? AND tipo='pista'",
                                  (receipt,sid,target)).fetchone()
                if hint is None or revoke:
                    return {'estado': 'recibo_no_verificable'}
                rid, previous, previous_confirmed = hint
                if previous is not None and (previous, previous_confirmed) != (used, confirmed):
                    return {'estado': 'recibo_incompatible'}
                route = db.execute('SELECT * FROM navigation_route_v1 WHERE id=?', (rid,)).fetchone()
                if previous is None and (route is None or lifecycle(db, route, self.wall()) == 'retirada'):
                    return {'estado': 'retirada', 'credito': False}
                db.execute('UPDATE navigation_door_audit_v3 SET usada=?, confirmada=? WHERE id=? AND usada IS NULL',
                           (used,confirmed,receipt))
                return {'estado': 'pista_evaluada', 'credito': False}
            rid, created, consumed = delivery
            row = db.execute('SELECT * FROM navigation_route_v1 WHERE id=?', (rid,)).fetchone()
            now = self.wall()
            if revoke:
                retire(db, rid)
                return {'estado': 'retirada'}
            request = json.dumps([used, confirmed])
            recorded = db.execute('SELECT solicitud,resultado FROM navigation_verdict_v2 WHERE entrega=?', (receipt,)).fetchone()
            if recorded is not None:
                return json.loads(recorded[1]) if recorded[0] == request else {'estado': 'recibo_incompatible'}
            state = lifecycle(db, row, now)
            if state == 'retirada' or consumed or now-created > DAY or not used or not confirmed:
                return {'estado': state, 'credito': False}
            if db.execute('SELECT 1 FROM navigation_capture_v1 WHERE ruta=? AND sesion=?', (rid,sid)).fetchone():
                return {'estado': state, 'credito': False}
            original = read_active_original(db, target)
            if original is None or original[1] != row[3]:
                return {'estado': 'destino_no_disponible', 'credito': False}
            db.execute('UPDATE navigation_delivery_v1 SET consumido=1 WHERE id=?', (receipt,))
            added = db.execute('INSERT OR IGNORE INTO navigation_credit_v1 VALUES (?,?,?)', (rid,sid,receipt)).rowcount
            if added:
                db.execute('UPDATE navigation_route_v1 SET actividad=? WHERE id=?', (now,rid,))
                row = db.execute('SELECT * FROM navigation_route_v1 WHERE id=?', (rid,)).fetchone()
            result = {'estado': lifecycle(db,row,now), 'credito': bool(added)}
            db.execute('INSERT INTO navigation_verdict_v2 VALUES (?,?,?)', (receipt, request, json.dumps(result)))
            db.execute('UPDATE navigation_door_audit_v3 SET usada=?,confirmada=? WHERE id=?', (used,confirmed,receipt))
            return result


def register(mcp, routes):
    @mcp.tool(name='feedback_navegacion')
    def feedback_navegacion(concepto: str, ctx: Context, nombre: str = '', inicio: str = '',
                            declaracion: dict | None = None, recibido: str = '',
                            usado: bool = False, destino_confirmado: bool = False,
                            retirar: bool = False) -> dict:
        """Captura o evalúa rutas confirmadas sin reforzar sinapsis ordinarias.

        Para reformulaciones propias: declaracion.tipo='reformulacion_propia',
        senales literales (contexto, intencion, distintiva), saltos con solo
        siguiente (referencia) hasta la primera llegada, y verificacion opcional
        con la referencia de una lectura posterior. No declares nodo ni puente.
        """
        try:
            if recibido:
                return routes.assess_navigation(ctx.session, recibido, concepto, usado, destino_confirmado, revoke=retirar)
            if declaracion is not None and destino_confirmado and nombre.strip() and not retirar:
                return routes.capture(ctx.session, concepto, nombre, inicio, declaracion)
            return {'estado': 'confirmacion_requerida'}
        except (KeyError, TypeError, ValueError, sqlite3.Error, OSError):
            return {'estado': 'navegacion_no_verificable'}
