"""Fase 1 (v1): navigation chain, contrast door and receipts.

Covers the plan's mandatory failures and gates (docs/PLAN_AHORRO_SALTOS_RUTAS_V1.md):
- F1: two routes share an intermediate and the question does not distinguish
  them => no aporte (abstention, never row order).
- F2: a node named in ruta_nodos without session evidence never validates
  a jump (the correct name alone is not evidence).
- Receipt: v1 "empowerment" = recognising which nodes contributed. No weights,
  no LTP, no sinapsis writes (asserted by row count).
- Exact doors (normalized attempt + pregunta_original alias) stay intact and
  are accounted as control, never as savings of the new door.
"""
from contextlib import closing
import sqlite3
from types import SimpleNamespace

import pytest

from core.mcp_server.route_provisional import ProvisionalRoutes, register
from core.memory.route_contrast import elegir, rutas_cues


@pytest.fixture
def chain(tmp_path):
    db = tmp_path / 'fixture.db'
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('CREATE TABLE largo_plazo (id, creado_en, categoria, contenido, concepto, estado)')
        c.execute("INSERT INTO largo_plazo VALUES (1,'today','detalle','contenido','target','activo')")
        c.execute("INSERT INTO largo_plazo VALUES (2,'today','detalle','bombeo','bombeo','activo')")
        c.execute("INSERT INTO largo_plazo VALUES (3,'today','detalle','dormido','nodo_dormido','dormido')")
        # Observer table: v1 must never write to the synaptic graph.
        c.execute('CREATE TABLE sinapsis (origen TEXT, destino TEXT, peso REAL)')
    context = SimpleNamespace(session=object())
    pilot = SimpleNamespace(database=db, _dbpath=lambda _: db, _open=lambda: sqlite3.connect(db))
    routes = ProvisionalRoutes(pilot, lambda: context)
    routes.enabled_ref = ''

    def offer(q, **payload):
        routes.offer(None, payload, q)
        return payload['ruta_provisional']['referencia']

    return db, routes, context, offer


def _cycle(offer, *, target='target', intento='cruce de filtros', exito='rol predicado'):
    """Failed attempt -> intermediate shown -> successful retrieval."""
    anterior = offer(intento)
    intermedio = offer('lectura del caudal', resultados=[{'concepto': 'bombeo'}])
    llegada = offer(exito, resultados=[{'concepto': target}])
    return anterior, intermedio, llegada


def test_ruta_nodos_shape_rejects_destination_and_malformed(chain):
    db, routes, ctx, offer = chain
    anterior, _, llegada = _cycle(offer)
    invalidos = [
        [{'nodo': 'bombeo', 'aporte': 'x', }, None][:1] + [],            # placeholder, replaced below
    ]
    invalidos = [
        [],                                                        # empty list
        'bombeo',                                                  # not a list
        [{'nodo': 'bombeo'}],                                      # missing aporte
        [{'aporte': 'x'}],                                         # missing nodo
        [{'nodo': '   ', 'aporte': 'x'}],                          # blank nodo
        [{'nodo': 'bombeo', 'aporte': ''}],                        # blank aporte
        ['bombeo'],                                                # not an object
        [{'nodo': 'target', 'aporte': 'x'}],                       # destination inside array
    ]
    for ruta in invalidos:
        receipt = routes.confirm(ctx.session, llegada, 'target', (anterior,), ruta_nodos=ruta)
        assert receipt['estado'] == 'ruta_nodos_invalido', (ruta, receipt)
        assert receipt.get('detalle')
    with closing(sqlite3.connect(db)) as c:
        # Shape validation fails before any write: not even install() ran.
        assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='provisional_routes_shadow_v1'").fetchone()
    # Destination inside the array names the node in the receipt.
    receipt = routes.confirm(ctx.session, llegada, 'target', (anterior,),
                             ruta_nodos=[{'nodo': 'target', 'aporte': 'x'}])
    assert receipt['nodo'] == 'target'


def test_f2_node_name_without_session_evidence_never_validates(chain):
    db, routes, ctx, offer = chain
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("INSERT INTO largo_plazo VALUES (4,'today','detalle','nunca','nunca_mostrado','activo')")
    anterior, _, llegada = _cycle(offer)
    casos = [
        ([{'nodo': 'fantasma', 'aporte': 'x'}], 'nodo_no_disponible', None),
        ([{'nodo': 'nodo_dormido', 'aporte': 'x'}], 'nodo_no_disponible', 'nodo dormido'),
        # Exists and is active, but was never shown in this session: F2.
        ([{'nodo': 'nunca_mostrado', 'aporte': 'x'}], 'nodo_no_mostrado', None),
    ]
    for ruta, estado, detalle in casos:
        receipt = routes.confirm(ctx.session, llegada, 'target', (anterior,), ruta_nodos=ruta)
        assert receipt['estado'] == estado, (ruta, receipt)
        if detalle:
            assert receipt['detalle'] == detalle
        if estado == 'nodo_no_mostrado':
            assert receipt['nodo'] == 'nunca_mostrado'
    with closing(sqlite3.connect(db)) as c:
        assert c.execute('SELECT count(*) FROM provisional_routes_shadow_v1').fetchone() == (0,)
        assert c.execute('SELECT count(*) FROM provisional_route_nodes_v1').fetchone() == (0,)


def test_valid_chain_receipt_and_ordered_persistence(chain):
    db, routes, ctx, offer = chain
    anterior, _, llegada = _cycle(offer)
    declaracion = [{'nodo': 'bombeo', 'aporte': 'el caudal llevó al destino'}]
    receipt = routes.confirm_selected(ctx.session, 'target', anterior, llegada,
                                      ruta_nodos=declaracion)
    assert receipt['estado'] == 'guardada_en_observacion'
    assert receipt['nodos_validados'] == ['bombeo']
    assert receipt['declaraciones_registradas'] == declaracion
    # v1 empowerment = recognition in the receipt only.
    assert receipt['aristas_creadas'] == 0
    assert receipt['aristas_reforzadas'] == 0
    with closing(sqlite3.connect(db)) as c:
        assert c.execute('SELECT orden, nodo, aporte FROM provisional_route_nodes_v1').fetchall() == [
            (0, 'bombeo', 'el caudal llevó al destino')]
        assert c.execute('SELECT count(*) FROM sinapsis').fetchone() == (0,)
    # Idempotent with the same declarations...
    assert routes.confirm(ctx.session, llegada, 'target', (anterior,),
                          ruta_nodos=declaracion) == receipt
    # ...visible failure with different ones.
    otro = routes.confirm(ctx.session, llegada, 'target', (anterior,),
                          ruta_nodos=[{'nodo': 'bombeo', 'aporte': 'otra versión'}])
    assert otro['estado'] == 'nodos_inconsistentes'
    assert otro['nodos'] == ['bombeo']


def test_plain_feedback_receipt_has_no_chain_fields(chain):
    """Default feedback (ruta_nodos absent/null) is untouched by v1."""
    db, routes, ctx, offer = chain
    anterior, _, llegada = _cycle(offer)
    receipt = routes.confirm(ctx.session, llegada, 'target', (anterior,))
    assert receipt['estado'] == 'guardada_en_observacion'
    assert 'nodos_validados' not in receipt
    assert 'declaraciones_registradas' not in receipt
    with closing(sqlite3.connect(db)) as c:
        assert c.execute('SELECT count(*) FROM provisional_route_nodes_v1').fetchone() == (0,)


def test_zero_sinapsis_writes_across_full_cycle(chain):
    """v1 never touches the synaptic graph: no rows, no weights (M6 guard)."""
    db, routes, ctx, offer = chain
    with closing(sqlite3.connect(db)) as c:
        assert c.execute('SELECT count(*) FROM sinapsis').fetchone() == (0,)
    anterior, _, llegada = _cycle(offer)
    routes.confirm(ctx.session, llegada, 'target', (anterior,),
                   ruta_nodos=[{'nodo': 'bombeo', 'aporte': 'caudal'}])
    routes.automatic = True
    with closing(sqlite3.connect(db)) as c:
        payload = {}
        routes.supplement(c, payload, 'presion del bombeo en la linea norte')
        assert payload['aporte_ruta'][0]['coincidencia'] == 'pista_contrastada'
        routes.offer(c, payload, 'presion del bombeo en la linea norte')
        entrega = payload['aporte_ruta'][0]['referencia_aporte']
        routes.assess(ctx.session, entrega, 'target', 'acierto')
        routes.revoke(ctx.session, entrega, 'target')
        assert c.execute('SELECT count(*) FROM sinapsis').fetchone() == (0,)
        assert c.execute('SELECT count(*) FROM provisional_route_nodes_v1').fetchone() == (1,)


def test_door1_contrast_delivers_only_with_new_distinguishing_detail(chain):
    db, routes, ctx, offer = chain
    _cycle(offer)
    routes.automatic = True
    with closing(sqlite3.connect(db)) as c:
        # Node-name overlap + new detail => exactly one eligible route.
        payload = {}
        routes.supplement(c, payload, 'presion del bombeo en la linea norte')
        item = payload['aporte_ruta'][0]
        assert item['concepto'] == 'target'
        assert item['coincidencia'] == 'pista_contrastada'
        # No overlap with the route => sin_candidatas, no delivery.
        payload = {}
        routes.supplement(c, payload, 'revision contable anual')
        assert 'aporte_ruta' not in payload
        # Overlap but no new detail (all query cues already in the route) => abstain.
        payload = {}
        routes.supplement(c, payload, 'filtros cruce')
        assert 'aporte_ruta' not in payload
        # Destination already ordinary in this call => no duplicate (M4/M5).
        payload = {'resultados': [{'concepto': 'target'}]}
        routes.supplement(c, payload, 'presion del bombeo en la linea norte')
        assert 'aporte_ruta' not in payload


def test_f1_shared_intermediate_without_contrast_abstains(chain):
    """Two routes share an intermediate; the question does not distinguish them."""
    db, routes, ctx, offer = chain
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("INSERT INTO largo_plazo VALUES (5,'today','detalle','a','target_a','activo')")
        c.execute("INSERT INTO largo_plazo VALUES (6,'today','detalle','b','target_b','activo')")
    a_intent = offer('bombeo de prueba')
    offer('lectura del caudal', resultados=[{'concepto': 'bombeo'}])
    a_hit = offer('prueba de banco', resultados=[{'concepto': 'target_a'}])
    b_intent = offer('bombeo de ensayo')
    b_hit = offer('ensayo de banco', resultados=[{'concepto': 'target_b'}])
    assert routes.confirm(ctx.session, a_hit, 'target_a', (a_intent,),
                          ruta_nodos=[{'nodo': 'bombeo', 'aporte': 'x'}])['estado'] == 'guardada_en_observacion'
    assert routes.confirm(ctx.session, b_hit, 'target_b', (b_intent,),
                          ruta_nodos=[{'nodo': 'bombeo', 'aporte': 'x'}])['estado'] == 'guardada_en_observacion'
    routes.automatic = True
    with closing(sqlite3.connect(db)) as c:
        # Both routes retrieve; the added detail appears in neither => ambiguous.
        payload = {}
        routes.supplement(c, payload, 'bombeo linea norte')
        assert 'aporte_ruta' not in payload
        # A detail present in only one route's wording distinguishes it.
        payload = {}
        routes.supplement(c, payload, 'bombeo de prueba en linea norte')
        assert payload['aporte_ruta'][0]['concepto'] == 'target_a'
        assert payload['aporte_ruta'][0]['coincidencia'] == 'pista_contrastada'


def test_exact_doors_remain_intact_as_control(chain):
    """Normalized attempt and pregunta_original alias still deliver (control)."""
    db, routes, ctx, offer = chain
    anterior, _, llegada = _cycle(offer)
    routes.confirm(ctx.session, llegada, 'target', (anterior,))
    routes.automatic = True
    with closing(sqlite3.connect(db)) as c:
        payload = {}
        routes.supplement(c, payload, 'CRUCE de filtros!')
        assert payload['aporte_ruta'][0]['coincidencia'] == 'exacta'
        assert payload['aporte_ruta'][0]['coincidencia'] != 'pista_contrastada'
        # Alias door: pregunta_original stored with the failed attempt.
        alias = offer('fracaso medible', pregunta_original='¿Cómo medimos el caudal?')
        llegada2 = offer('medir caudal', resultados=[{'concepto': 'target'}])
        routes.confirm(ctx.session, llegada2, 'target', (alias,))
        payload = {}
        routes.supplement(c, payload, 'consulta sin coincidencia',
                          pregunta_original='¿Cómo medimos el caudal?')
        assert payload['aporte_ruta'][0]['coincidencia'] == 'pregunta_original'


def test_registrar_tool_passes_chain(chain):
    db, routes, ctx, offer = chain
    tools = {}

    def tool():
        def add(fn):
            tools[fn.__name__] = fn
            return fn
        return add

    register(SimpleNamespace(tool=tool), routes)
    anterior, _, llegada = _cycle(offer)
    receipt = tools['registrar_ruta_provisional'](llegada, 'target', ctx, [anterior],
                                                   ruta_nodos=[{'nodo': 'bombeo', 'aporte': 'x'}])
    assert receipt['estado'] == 'guardada_en_observacion'
    assert receipt['nodos_validados'] == ['bombeo']
    plain = tools['registrar_ruta_provisional'](llegada, 'target', ctx, [anterior])
    assert plain['estado'] in ('guardada_en_observacion', 'ruta_ya_registrada')
    assert 'nodos_validados' not in plain


# --- contrast verifier (pure, frozen rule plan §11.1) -----------------------


def test_contrast_verifier_single_eligible_route():
    rutas = {'r1': rutas_cues(['cruce de filtros', 'rol predicado', 'bombeo'])}
    ref, diag = elegir('presion del bombeo en la linea norte', rutas)
    assert ref == 'r1'
    assert diag.startswith('detalle nuevo:')


def test_contrast_verifier_abstains_without_new_detail():
    rutas = {'r1': rutas_cues(['cruce de filtros', 'bombeo'])}
    assert elegir('filtros cruce', rutas) == (None, 'sin_contraste')
    assert elegir('otra cosa', rutas) == (None, 'sin_candidatas')


def test_contrast_verifier_shared_intermediate_is_ambiguous():
    rutas = {
        'a': rutas_cues(['bombeo de prueba', 'target_a', 'bombeo']),
        'b': rutas_cues(['bombeo de ensayo', 'target_b', 'bombeo']),
    }
    assert elegir('bombeo linea norte', rutas) == (None, 'contraste_ambiguo')
    # The detail from one route's own wording singles it out.
    ref, _ = elegir('bombeo de prueba en linea norte', rutas)
    assert ref == 'a'
