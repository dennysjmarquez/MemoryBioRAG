"""Integration of the opt-in adapter using persisted SQLite copies."""
from contextlib import closing
import sqlite3
from types import SimpleNamespace

import pytest

from core.mcp_server.route_navigation import DAY, NavigationRoutes, install
from core.mcp_server.route_provisional import ProvisionalRoutes


@pytest.fixture
def lab(tmp_path):
    path = tmp_path / 'copy.db'
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE largo_plazo(id, creado_en, categoria, contenido, concepto, estado)')
        db.execute("INSERT INTO largo_plazo VALUES(1,0,1,'Destino confirmado','fin','activo')")
        before = db.execute('SELECT * FROM largo_plazo').fetchall()
        db.execute('BEGIN IMMEDIATE') if not db.in_transaction else None
        install(db)
        install(db)
        assert db.execute('SELECT * FROM largo_plazo').fetchall() == before
    ctx = SimpleNamespace(session=object())
    pilot = SimpleNamespace(database=path, _dbpath=lambda _: path, _open=lambda: sqlite3.connect(path))
    day = [0]
    nav = NavigationRoutes(pilot, lambda: ctx, automatic=True, contrast_enabled=False, wall=lambda:day[0]*DAY)
    return nav, ctx, pilot, day


def offer(nav, query, *rows):
    payload = {'resultados': list(rows)}
    nav.offer(None, payload, query, pregunta_original=query)
    return payload


Q = 'sector norte controlar pérdidas por calor'
TEST = 'sector norte medir fugas por calor rápidamente'


def capture(nav, ctx, name='ruta norte'):
    a = offer(nav, Q, {'concepto':'intermedio','contenido':'pista térmica'})['ruta_provisional']['referencia']
    b = offer(nav, 'sector norte medir fugas térmicas', {'concepto':'fin'})['ruta_provisional']['referencia']
    declaration = dict(senales={'contexto':'sector norte','intencion':'controlar pérdidas','distintiva':'por calor'},
                       saltos=[dict(nodo='intermedio', pista='pista térmica', siguiente=b,
                          puente={'rol':'intencion','antes':'controlar pérdidas','despues':'medir fugas'})])
    return nav.capture(ctx.session,'fin',name,a,declaration), a, declaration


def test_capture_competition_and_feature_rollback(lab):
    nav, ctx, pilot, _ = lab
    receipt, _, _ = capture(nav, ctx)
    rid = receipt['ruta']
    ordinary = {'concepto':'otro','contenido':'no pertinente'}
    offered = offer(nav, TEST, ordinary)
    assert offered['aporte_ruta'][0]['concepto'] == 'fin'
    assert 'aporte_ruta' not in offer(nav, 'sector norte medir fugas', ordinary)
    assert 'aporte_ruta' not in offer(nav, TEST, {'concepto':'fin'})
    prior = ProvisionalRoutes(pilot, lambda: ctx, automatic=True, contrast_enabled=False)
    rolled_back = offer(prior, TEST, ordinary)
    assert rolled_back['resultados'] == offered['resultados'] and 'aporte_ruta' not in rolled_back
    with closing(pilot._open()) as db, db:
        db.execute("INSERT INTO largo_plazo VALUES(2,0,1,'Rival confirmado','rival','activo')")
        from core.memory.route_target_stamp import read_active_original
        stamp = read_active_original(db, 'rival')[1]
        db.execute('INSERT INTO navigation_route_v1 SELECT ?,?,?,?,huella,actividad,0 FROM navigation_route_v1 WHERE id=?',
                   ('rival-id','rival','rival',stamp,rid))
    assert 'aporte_ruta' not in offer(nav, TEST, ordinary)
    assert len(offer(nav, Q)['resultados']) == 0


def test_restart_replay_promotion_and_revocation(lab):
    nav, ctx, pilot, day = lab
    captured, start, declaration = capture(nav, ctx)
    original_session = ctx.session
    delivery = offer(nav, TEST)['aporte_ruta'][0]['referencia_aporte']
    assert not nav.assess_navigation(original_session,delivery,'fin',True,True)['credito']
    ctx.session = object()
    d1 = offer(nav, TEST)['aporte_ruta'][0]['referencia_aporte']
    assert nav.assess_navigation(ctx.session,d1,'fin',True,True)['credito']
    assert nav.assess_navigation(ctx.session,d1,'fin',True,True)['credito']
    d2 = offer(nav, TEST)['aporte_ruta'][0]['referencia_aporte']
    assert not nav.assess_navigation(ctx.session,d2,'fin',True,True)['credito']
    restarted = NavigationRoutes(pilot, lambda:ctx, automatic=True, wall=lambda:day[0]*DAY)
    assert restarted.assess_navigation(ctx.session,d2,'fin',True,True)['estado']=='recibo_no_verificable'
    ctx.session = object()
    d3 = offer(restarted,TEST)['aporte_ruta'][0]['referencia_aporte']
    assert restarted.assess_navigation(ctx.session,d3,'fin',True,True)['estado']=='activa'
    assert restarted.assess_navigation(ctx.session,d3,'fin',False,False,revoke=True)['estado']=='retirada'
    assert 'aporte_ruta' not in offer(restarted, TEST)
    assert nav.capture(original_session,'fin','ruta norte',start,declaration)['estado']=='retirada'
    with pytest.raises(ValueError):
        capture(restarted,ctx,'ruta norte')
    with closing(pilot._open()) as db:
        assert db.execute('SELECT count(*) FROM navigation_credit_v1').fetchone()==(2,)
        assert db.execute('SELECT retirada FROM navigation_route_v1 WHERE id=?',(captured['ruta'],)).fetchone()==(1,)
        assert db.execute('SELECT contenido FROM largo_plazo WHERE concepto=?',('fin',)).fetchone()==('Destino confirmado',)


def test_expiry_survives_restart(lab):
    nav, ctx, pilot, day = lab
    capture(nav, ctx)
    day[0]=60
    assert 'aporte_ruta' not in offer(nav,TEST)
    day[0]=0  # Backward clock cannot resurrect a persisted retirement.
    restarted = NavigationRoutes(pilot,lambda:ctx,automatic=True,wall=lambda:0)
    assert 'aporte_ruta' not in offer(restarted,TEST)


def test_index_provenance_and_unconfirmed_hints(lab):
    nav, ctx, pilot, _ = lab
    capture(nav, ctx)
    by_name = offer(nav, 'ruta norte')
    assert 'aporte_ruta' not in by_name
    assert by_name['pistas_navegacion'][0]['coincidencias'][0]['tipo'] == 'nombre'
    partial = offer(nav, 'sector norte medir fugas')
    assert 'aporte_ruta' not in partial
    assert partial['pistas_navegacion'][0]['tipo'] == 'pista_no_confirmada'
    with closing(pilot._open()) as db:
        assert db.execute("SELECT origen FROM navigation_fts_v2 WHERE tipo='pista'").fetchone() == ('intermedio',)


def test_concurrent_retries_and_revocation(lab):
    from concurrent.futures import ThreadPoolExecutor
    nav, ctx, pilot, _ = lab
    capture(nav, ctx)
    ctx.session = object()
    receipt = offer(nav, TEST)['aporte_ruta'][0]['referencia_aporte']
    def retry():
        return nav.assess_navigation(ctx.session,receipt,'fin',True,True)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _:retry(), range(2)))
    assert results[0] == results[1] and results[0]['credito']
    assert nav.assess_navigation(ctx.session,receipt,'fin',False,True)['estado']=='recibo_incompatible'
    pending = offer(nav, TEST)['aporte_ruta'][0]['referencia_aporte']
    with ThreadPoolExecutor(2) as pool:
        use = pool.submit(nav.assess_navigation,ctx.session,pending,'fin',True,True)
        revoke = pool.submit(nav.assess_navigation,ctx.session,pending,'fin',False,False,revoke=True)
        use.result()
        assert revoke.result()['estado']=='retirada'
    assert 'aporte_ruta' not in offer(nav,TEST)
    with closing(pilot._open()) as db:
        assert db.execute('SELECT count(*) FROM navigation_credit_v1').fetchone() == (1,)
        assert db.execute('SELECT count(*) FROM navigation_fts_v2').fetchone() == (0,)


def test_single_word_door_and_audit_without_credit(lab):
    nav, ctx, pilot, _ = lab
    a = offer(nav, Q, {'concepto':'intermedio','contenido':'pista térmica'})['ruta_provisional']['referencia']
    b = offer(nav, 'sector norte medir fugas térmicas', {'concepto':'fin'})['ruta_provisional']['referencia']
    nav.capture(ctx.session,'fin','ruta puerta',a,dict(
        senales={'contexto':'sector norte','intencion':'controlar pérdidas','distintiva':'por calor'},
        saltos=[dict(nodo='intermedio',pista='térmica',siguiente=b,
                    puente={'rol':'intencion','antes':'controlar pérdidas','despues':'medir fugas'})]))
    ctx.session = object()
    payload = offer(nav,'térmica')
    assert 'aporte_ruta' not in payload
    hint, = payload['pistas_navegacion']
    assert hint['coincidencias']==[{'tipo':'pista','origen':'intermedio','texto':'térmica'}]
    ref = hint['referencia_pista']
    assert nav.assess_navigation(ctx.session, ref, 'fin', True, True) == {'estado':'pista_evaluada','credito':False}
    assert nav.assess_navigation(ctx.session, ref, 'fin', False, True)['estado']=='recibo_incompatible'
    with closing(pilot._open()) as db:
        assert db.execute('SELECT usada,confirmada FROM navigation_door_audit_v3 WHERE id=?',(ref,)).fetchone()==(1,1)
        assert db.execute('SELECT count(*) FROM navigation_credit_v1').fetchone()==(0,)


def test_own_reformulation_suggests_only_successful_query(lab):
    nav, ctx, pilot, _ = lab
    def run(q, *rows):
        p = {'resultados': list(rows)}
        nav.offer(None, p, q, pregunta_original=Q)
        return p['ruta_provisional']['referencia']
    a = run('consulta entrada')
    b = run('intento perdido')
    c = run('consulta exitosa', {'concepto': 'fin'})
    v = run('fin', {'concepto': 'fin'})
    d = dict(tipo='reformulacion_propia', senales=dict(
        contexto='sector norte', intencion='controlar pérdidas', distintiva='por calor'),
        saltos=[dict(siguiente=b), dict(siguiente=c)], verificacion=v)
    with pytest.raises(ValueError):
        nav.capture(ctx.session, 'fin', 'ruta propia', a,
                    dict(d, saltos=d['saltos'] + [dict(siguiente=v)]))
    with pytest.raises(ValueError):
        nav.capture(ctx.session, 'fin', 'ruta propia', a,
                    dict(d, saltos=[dict(siguiente=b, nodo='inventado'), dict(siguiente=c)]))
    assert nav.capture(ctx.session, 'fin', 'ruta propia', a, d)['huella']['llegada'] == c
    assert nav.capture(ctx.session, 'fin', 'ruta propia', a, d)['repetido']
    with closing(pilot._open()) as db:
        assert db.execute('SELECT tipo,texto FROM navigation_fts_v2').fetchall() == [('pregunta_original', Q)]
    ctx.session = object()
    with pytest.raises(ValueError):
        nav.capture(ctx.session, 'fin', 'ruta propia', a, d)
    ordinary = {'concepto': 'otro', 'contenido': 'sin cambios'}
    payload = offer(nav, Q, ordinary)
    assert payload['resultados'] == [ordinary]
    assert 'aporte_ruta' not in payload
    hint, = payload['pistas_navegacion']
    assert hint['reformulacion_sugerida'] == 'consulta exitosa'
    assert nav.assess_navigation(ctx.session, hint['referencia_pista'], 'fin', True, True)['credito'] is False
    assert 'pistas_navegacion' not in offer(nav, 'intento perdido')


def test_own_reformulation_controlled_call_count(lab, tmp_path):
    """Deterministic retrieval fixture: measure hint consumption, not semantic recall."""
    nav, ctx, pilot, _ = lab
    def payload(q):
        return {'resultados': [{'concepto': f'ruido{i}'} for i in range(5)] +
                ([{'concepto': 'fin'}] if q == 'consulta exitosa' else [])}
    def retrieve(adapter, q):
        p = payload(q)
        if adapter:
            adapter.offer(None, p, q, pregunta_original=Q)
        return p
    refs = [retrieve(nav, q)['ruta_provisional']['referencia']
            for q in (Q, 'intento perdido', 'consulta exitosa')]
    nav.capture(ctx.session, 'fin', 'ruta prueba', refs[0], dict(
        tipo='reformulacion_propia', senales=dict(contexto='sector norte',
        intencion='controlar pérdidas', distintiva='por calor'),
        saltos=[dict(siguiente=ref) for ref in refs[1:]]))
    from shutil import copyfile
    paths = [tmp_path / f'{mode}.db' for mode in ('off', 'on')]
    for path in paths:
        copyfile(pilot.database, path)
    assert paths[0].read_bytes() == paths[1].read_bytes()
    new_ctx = SimpleNamespace(session=object())
    on = NavigationRoutes(SimpleNamespace(database=paths[1], _dbpath=lambda _: paths[1],
                          _open=lambda: sqlite3.connect(paths[1])), lambda: new_ctx,
                          automatic=True, contrast_enabled=False, wall=lambda: 0)
    counts = []
    for adapter in (None, on):
        q, fallback = Q, iter(['intento perdido', 'consulta exitosa'])
        calls = 0
        while calls < 3:
            p = retrieve(adapter, q)
            calls += 1
            assert p['resultados'][:5] == payload(Q)['resultados']
            if any(r['concepto'] == 'fin' for r in p['resultados']):
                break
            hints = p.get('pistas_navegacion', [])
            q = hints[0]['reformulacion_sugerida'] if hints else next(fallback)
        assert q == 'consulta exitosa' and p['resultados'][-1]['concepto'] == 'fin'
        counts.append(calls)
    assert counts == [3, 2]
