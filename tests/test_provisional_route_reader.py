from contextlib import closing
import os
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

import pytest

from core.mcp_server.route_provisional import ProvisionalRoutes
from core.memory.provisional_route_matching import match_attempt
from core.route_pilot_copy import DB_NAME, prepare
from tests import test_normal_mcp_route_detection as wire
from tests.test_normal_mcp_route_detection import CONTROL, _child_environment, _run


@pytest.fixture
def sample(tmp_path):
    db = tmp_path / 'fixture.db'
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        c.execute("INSERT INTO largo_plazo VALUES (1,'today',1,'detalle','target','activo')")
    context = SimpleNamespace(session=object())
    pilot = SimpleNamespace(database=db, _dbpath=lambda _: db, _open=lambda: sqlite3.connect(db))
    routes = ProvisionalRoutes(pilot, lambda: context)
    routes.enabled_ref = ''

    def offer(q, **payload):
        routes.offer(None, payload, q)
        return payload['ruta_provisional']['referencia']

    return db, routes, context, offer


@pytest.mark.parametrize(('query', 'expected'), [
    ('CRUCE de filtros!', 'exacta'),
    ('cruce filtros predicado', 'dos_senales'),
    ('no cruce filtros predicado', None),
    ('cruce filtros predicado auditoría', None),
    ('filtros predicado', None),
])
def test_frozen_matching(query, expected):
    assert match_attempt(query, 'cruce de filtros', 'rol predicado',) == expected


def test_validation_and_idempotence(sample):
    db, routes, ctx, offer = sample
    failed = offer('cruce de filtros')
    shown = dict(sugerencias_corticales=[{'concepto': 'target'}])
    earlier_hit = offer('ya estaba', **shown)
    success = offer('rol predicado', **shown)
    later = offer('demasiado tarde')
    other_session = ctx.session
    ctx.session = object()
    foreign = offer('otra sesión')
    ctx.session = other_session
    assert routes.confirm(object(), success, 'target')['estado'] == 'no_disponible'
    assert routes.confirm(ctx.session, success, 'inventado')['estado'] == 'destino_no_devuelto'
    for invalid in (earlier_hit, later, foreign, 'texto en vez de referencia'):
        assert routes.confirm(ctx.session, success, 'target', [invalid])['estado'] == 'intentos_invalidos'
    receipt = routes.confirm(ctx.session, success, 'target', [failed])
    assert receipt['estado'] == 'guardada_en_observacion'
    assert routes.confirm(ctx.session, success, 'target', [failed]) == receipt
    with closing(sqlite3.connect(db)) as c:
        assert c.execute('SELECT count(*) FROM provisional_routes_shadow_v1').fetchone() == (1,)
        assert c.execute('SELECT count(*) FROM provisional_route_attempts_v1').fetchone() == (1,)


def test_evidence_is_separate_and_stamp_is_checked(sample):
    db, routes, ctx, offer = sample
    failed = offer('cruce de filtros')
    success = offer('rol predicado', resultados=[{'concepto': 'target'}])
    routes.confirm(ctx.session, success, 'target', [failed])
    routes.enabled_ref = success
    with closing(sqlite3.connect(db)) as c, c:
        visible = {'sugerencias_corticales': [{'concepto': 'target'}]}
        routes.supplement(c, visible, 'cruce de filtros')
        assert 'aporte_ruta' not in visible
        for verdict in ('acierto', 'rechazo'):
            payload = {}
            routes.supplement(c, payload, 'cruce de filtros')
            routes.offer(c, payload, 'cruce de filtros')
            ref = payload['aporte_ruta'][0]['referencia_aporte']
            assert routes.confirm(ctx.session, ref, 'target')['estado'] == 'destino_no_devuelto'
            assert routes.assess(object(), ref, 'target', verdict)['estado'] == 'aporte_no_disponible'
            assert routes.assess(ctx.session, ref, 'falso', verdict)['estado'] == 'aporte_no_disponible'
            receipt = routes.assess(ctx.session, ref, 'target', verdict)
            assert receipt['estado'] == 'evidencia_registrada'
            assert routes.assess(ctx.session, ref, 'target', verdict) == receipt
        assert (receipt['aportes'], receipt['aciertos'], receipt['rechazos']) == (2, 1, 1)
        assert c.execute('SELECT count(*) FROM provisional_routes_shadow_v1').fetchone() == (1,)
        c.execute("UPDATE largo_plazo SET contenido='cambiado'")
        c.commit()
        payload = {}
        routes.supplement(c, payload, 'cruce de filtros')
        assert 'aporte_ruta' not in payload


def test_wire_off_is_byte_identical(tmp_path, monkeypatch):
    def env_for(home, db):
        env = _child_environment(home, db)
        env['PYTHONPATH'] = os.pathsep.join(filter(None, (env['PYTHONPATH'], os.environ.get('PYTHONPATH'))))
        for key in ('BIORAG_RUTA_PROVISIONAL', 'BIORAG_RUTA_APORTE_REFERENCIA'):
            if key in os.environ:
                env[key] = os.environ[key]
        return env

    monkeypatch.setattr(wire, '_child_environment', env_for)
    source = tmp_path / 'source.db'
    subprocess.run([sys.executable, str(CONTROL), 'fixture', str(source)], cwd=tmp_path,
                   env=env_for(str(tmp_path), source), check=True, capture_output=True, timeout=40)
    prepare(source, tmp_path / 'copy')
    db = tmp_path / 'copy' / DB_NAME
    monkeypatch.delenv('BIORAG_RUTA_PROVISIONAL', raising=False)
    monkeypatch.delenv('BIORAG_RUTA_APORTE_REFERENCIA', raising=False)
    baseline = _run(db, 'sombra')
    monkeypatch.setenv('BIORAG_RUTA_PROVISIONAL', '0')
    monkeypatch.setenv('BIORAG_RUTA_APORTE_REFERENCIA', 'ignored')
    assert _run(db, 'sombra') == baseline
    assert 'revocar_ruta_provisional' not in str(baseline)
    monkeypatch.setenv('BIORAG_RUTA_PROVISIONAL', '1')
    assert 'revocar_ruta_provisional' in str(_run(db, 'sombra'))
    monkeypatch.delenv('BIORAG_RUTA_PROVISIONAL')
    monkeypatch.delenv('BIORAG_RUTA_APORTE_REFERENCIA')
    initialize, inventory, first, second, (ordinary, requested) = _run(source, 'off', feedback=True)
    assert b'CONFIRMAR UNA RUTA' in initialize
    assert wire._payload(ordinary)['status'] == 'ok'
    assert 'ruta' not in wire._payload(ordinary)
    assert wire._payload(requested)['status'] == 'ok'
    receipt = wire._payload(requested)['ruta']
    assert receipt['estado'] != 'guardada_en_observacion'
    assert receipt['guardada'] is False
    assert receipt['mensaje'].startswith('No se guardó una ruta nueva')
    assert b'registrar_ruta_provisional' not in inventory
    assert b'confirmar_ruta' in inventory
    for name in ('evaluar_aporte_ruta', 'revocar_ruta_provisional'):
        assert name.encode() in inventory
    assert wire._payload(first)['ruta_provisional']['referencia']
    assert wire._payload(second)['ruta_provisional']['referencia']



@pytest.mark.parametrize(('query', 'failed', 'successful', 'expected'), [
    ('Como calculamos la latencia', '¿Cómo calculamos la latencia?', 'medir muestras', 'exacta'),
    ('Oye, ¿recuerdas qué pasó con el búfer de audio y la saturación?',
     'fallo en búfer de audio', 'saturación de entrada', 'dos_senales'),
    ('¿Recuerdas qué pasó con el búfer de vídeo y la saturación?',
     'fallo en búfer de audio', 'saturación de entrada', None),
    ('¿Recuerdas qué pasó sin el búfer de audio y la saturación?',
     'fallo en búfer de audio', 'saturación de entrada', None),
    ('estado del canon de audio', 'estado del cañon de audio', 'amplificador', None),
    ('la válvula no cerró', 'la válvula no cierro', 'presión', None),
])
def test_orthography_and_anchored_framing(query, failed, successful, expected):
    assert match_attempt(query, failed, successful) == expected


@pytest.mark.parametrize(('query', 'failed', 'expected'), [
    ('Oye, que tal la revision del túnel', 'qué tal la revisión del tunel', 'exacta'),
    ('me acuerdo que salió la medicion del caudal', 'salió la medición del caudal', 'exacta'),
    ('salió la medición sin caudal', 'salió la medición del caudal', None),
    ('comprobó el circuito práctico', 'comprobó el circuito practicó', None),
    ('si revisamos el módulo', 'sí revisamos el módulo', None),
    ('revisó el esquema', 'revisaba el esquema', None),
])
def test_content_accents_without_stemming(query, failed, expected):
    assert match_attempt(query, failed, 'lectura del instrumento',) == expected


def test_operator_revocation_blocks_offer_prepared_before_revocation(sample, monkeypatch):
    from core import route_pilot_copy

    db, routes, ctx, offer = sample
    failed = offer('cruce de filtros')
    success = offer('rol predicado', resultados=[{'concepto': 'target'}])
    routes.confirm(ctx.session, success, 'target', [failed])
    routes.enabled_ref = success
    monkeypatch.setattr(route_pilot_copy, 'verify_copy', lambda path: (db, None))
    with closing(sqlite3.connect(db)) as conn:
        pending = {}
        routes.supplement(conn, pending, 'cruce de filtros')
        assert pending['aporte_ruta']
        with pytest.raises(ValueError, match='No existe'):
            route_pilot_copy.revoke_provisional(db.parent, 'desconocida')
        assert route_pilot_copy.revoke_provisional(db.parent, success) == (
            route_pilot_copy.revoke_provisional(db.parent, success))
        routes.offer(conn, pending, 'cruce de filtros')
        assert 'aporte_ruta' not in pending
        restarted = ProvisionalRoutes(routes.pilot, lambda: ctx)
        restarted.enabled_ref = success
        fresh = {}
        restarted.supplement(conn, fresh, 'cruce de filtros')
        assert 'aporte_ruta' not in fresh
        assert conn.execute('SELECT count(*) FROM provisional_route_delivery_v1').fetchone() == (0,)
        assert conn.execute('SELECT contenido FROM largo_plazo').fetchone() == ('detalle',)
        assert conn.execute('SELECT count(*) FROM provisional_route_attempts_v1').fetchone() == (1,)


def test_rejection_is_not_revocation_and_mcp_tool_requires_attribution(sample):
    from core.mcp_server.route_provisional import register

    db, routes, ctx, offer = sample
    failed = offer('cruce de filtros')
    success = offer('rol predicado', resultados=[{'concepto': 'target'}])
    routes.confirm(ctx.session, success, 'target', [failed])
    routes.enabled_ref = success
    tools = {}
    def tool():
        def add(fn):
            tools[fn.__name__] = fn
            return fn
        return add
    register(SimpleNamespace(tool=tool), routes)
    revoke = tools['revocar_ruta_provisional']
    with closing(sqlite3.connect(db)) as conn:
        first = {}
        routes.supplement(conn, first, 'cruce de filtros')
        routes.offer(conn, first, 'cruce de filtros')
        ref = first['aporte_ruta'][0]['referencia_aporte']
        assert tools['evaluar_aporte_ruta'](ref, 'target', 'rechazo', ctx)['rechazos'] == 1
        other_request = {}
        routes.supplement(conn, other_request, 'cruce de filtros')
        assert other_request['aporte_ruta']  # Evidence alone has not retired the route.
        assert revoke(ref, 'otro', ctx)['estado'] == 'aporte_no_disponible'
        assert revoke(ref, 'target', SimpleNamespace(session=object()))['estado'] == 'aporte_no_disponible'
        assert revoke(success, 'target', ctx)['estado'] == 'aporte_no_disponible'
        assert revoke(ref, 'target', ctx) == {'estado': 'ruta_revocada', 'recuerdo_conservado': True}
        assert revoke(ref, 'target', ctx)['estado'] == 'ruta_revocada'
        routes.offer(conn, other_request, 'cruce de filtros')
        assert 'aporte_ruta' not in other_request
        assert conn.execute('SELECT contenido FROM largo_plazo').fetchone() == ('detalle',)
        assert conn.execute('SELECT veredicto FROM provisional_route_delivery_v1').fetchall() == [('rechazo',)]


def test_no_empty_or_duplicate_route_across_sessions(sample):
    db, routes, ctx, offer = sample
    hit = dict(resultados=[{'concepto': 'target'}])
    first = offer('rol predicado', **hit)
    assert routes.confirm(ctx.session, first, 'target')['estado'] == 'intentos_invalidos'
    ctx.session = object()
    miss = offer('cruce de filtros')
    saved = offer('rol predicado', **hit)
    assert routes.confirm(ctx.session, saved, 'target', [miss])['estado'] == 'guardada_en_observacion'
    ctx.session = object()
    duplicate = offer('Cruce de filtros')
    again = offer('otra reformulación', **hit)
    assert routes.confirm(ctx.session, again, 'target', [duplicate]) == {
        'estado': 'ruta_ya_registrada', 'referencias': [saved]}
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT count(*) FROM provisional_routes_shadow_v1').fetchone() == (1,)


def test_normal_routes_read_automatically_and_stop_after_revocation(sample):
    db, routes, ctx, offer = sample
    miss = offer('cruce de filtros')
    hit = offer('rol predicado', resultados=[{'concepto': 'target'}])
    assert routes.confirm(ctx.session, hit, 'target', [miss])['estado'] == 'guardada_en_observacion'
    ctx.session = object()
    normal = ProvisionalRoutes(routes.pilot, lambda: ctx, automatic=True)
    normal.enabled_ref = ''
    with closing(sqlite3.connect(db)) as conn:
        payload = {}
        normal.supplement(conn, payload, 'cruce de filtros')
        normal.offer(conn, payload, 'cruce de filtros')
        item = payload['aporte_ruta'][0]
        assert '_referencia_interna' not in item
        assert normal.revoke(ctx.session, item['referencia_aporte'], 'target')['estado'] == 'ruta_revocada'
        payload = {}
        normal.supplement(conn, payload, 'cruce de filtros')
        assert 'aporte_ruta' not in payload


@pytest.mark.parametrize(('miss', 'eligible', 'query', 'expected'), [
    ({}, True, 'target filtros', 'guardada_en_observacion'),
    ({}, False, 'target filtros', 'intento_no_reutilizable'),
    ({}, True, 'target planos', 'guardada_en_observacion'),
    ({'resultados': [{'concepto': 'otro', 'asociaciones': {'items': ['target']}}]},
     True, 'target filtros', 'destino_visible_antes'),
])
def test_feedback_attribution(sample, miss, eligible, query, expected):
    db, routes, ctx, _ = sample
    routes.offer(None, miss, 'cruce filtros', eligible=eligible, nouns='filtros')
    hit = {'resultados': [{'concepto': 'target'}]}
    routes.automatic = True
    prior = miss['ruta_provisional']['referencia']
    unrelated = {}
    routes.offer(None, unrelated, 'tema ajeno', nouns='tema')
    routes.offer(None, hit, query, nouns='filtros')
    recovery = hit['ruta_provisional']['referencia']
    routes.offer(None, {'resultados': [{'concepto': 'target'}]}, 'lectura completa')
    now = routes.clock()
    routes.clock = lambda: now + 3600
    assert routes.confirm_selected(object(), 'target', prior, recovery)['estado'] == 'sin_par_verificable'
    result = routes.confirm_selected(ctx.session, 'target', prior, recovery)
    assert result['estado'] == expected
    if expected == 'guardada_en_observacion':
        assert routes.confirm_selected(ctx.session, 'target', prior, recovery)['referencia'] == result['referencia']
        with closing(sqlite3.connect(db)) as conn:
            assert conn.execute('SELECT count(*) FROM provisional_routes_shadow_v1').fetchone() == (1,)
            routes.automatic = True
            routes.supplement(conn, {}, 'consulta inconexa')
            payload = {}
            routes.supplement(conn, payload, 'cruce filtros')
            assert payload['aporte_ruta'][0]['concepto'] == 'target'


def test_agent_selection_allows_disjoint_queries(sample):
    db, routes, ctx, offer = sample
    routes.automatic = True
    miss = {}
    routes.offer(None, miss, 'depurar filtros', nouns='filtros')
    prior = miss['ruta_provisional']['referencia']
    clue = {'modo': 'cronologico', 'resultados': [
        {'concepto': 'patron_filtros', 'asociaciones': {'items': ['target']}}]}
    routes.offer(None, clue, None, eligible=False)
    assert clue['ruta_provisional']['tipo'] == 'pista'
    assert not clue['ruta_provisional']['confirmable']
    ref = clue['ruta_provisional']['referencia']
    hit = {'resultados': [{'concepto': 'target'}]}
    routes.offer(None, hit, 'revisar target', nouns='target')
    recovery = hit['ruta_provisional']['referencia']
    assert routes.confirm_selected(ctx.session, 'target', prior, recovery, ref)['estado'] == 'guardada_en_observacion'
    ctx.session = object()
    assert routes.confirm_selected(ctx.session, 'target', prior, recovery, ref)['estado'] == 'sin_par_verificable'
    with closing(sqlite3.connect(db)) as conn:
        payload = {}
        routes.supplement(conn, payload, 'depurar filtros')
        routes.offer(conn, payload, 'depurar filtros')
        delivery = payload['aporte_ruta'][0]['referencia_aporte']
        assert routes.assess(ctx.session, delivery, 'target', 'acierto')['estado'] == 'evidencia_registrada'
        assert routes.revoke(ctx.session, delivery, 'target')['recuerdo_conservado']
        later = {}
        routes.supplement(conn, later, 'depurar filtros')
        assert 'aporte_ruta' not in later
        assert conn.execute("SELECT concepto FROM largo_plazo WHERE concepto='target'").fetchone() == ('target',)


def test_original_question_delivers_with_different_query_and_shares_revocation(sample):
    db, routes, ctx, offer = sample
    routes.automatic = True
    question = '¿Qué armé en dos semanas cuando cambié de rumbo?'
    miss = {}
    routes.offer(None, miss, 'proyecto inicial', pregunta_original=question)
    hit = offer('origen del sistema', resultados=[{'concepto': 'target'}])
    assert routes.confirm_selected(ctx.session, 'target', miss['ruta_provisional']['referencia'],
                                   hit)['estado'] == 'guardada_en_observacion'
    ctx.session = object()
    normal = ProvisionalRoutes(routes.pilot, lambda: ctx, automatic=True)
    with closing(sqlite3.connect(db)) as conn:
        control = {}
        normal.supplement(conn, control, 'proteccion personal')
        assert 'aporte_ruta' not in control
        payload = {'resultados': [{'concepto': 'otro'}]}
        normal.supplement(conn, payload, 'proteccion personal', pregunta_original=question)
        assert payload['resultados'] == [{'concepto': 'otro'}]
        normal.offer(conn, payload, 'proteccion personal')
        item = payload['aporte_ruta'][0]
        assert (item['concepto'], item['coincidencia']) == ('target', 'pregunta_original')
        assert normal.revoke(ctx.session, item['referencia_aporte'], 'target')['estado'] == 'ruta_revocada'
        for query in ('proteccion personal', 'proyecto inicial'):
            after = {}
            normal.supplement(conn, after, query, pregunta_original=question)
            assert 'aporte_ruta' not in after
