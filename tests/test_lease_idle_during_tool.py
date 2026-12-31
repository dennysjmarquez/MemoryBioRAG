"""F2 idle lease: the timer must never close the connection while a tool runs.

Hechos verificados antes de este test (traza de instrumentación, 2026-12-27):
`_idle_release_callback` cerraba `cerebro.conn` a los 30 s mientras
`contexto_fin` seguía ejecutando `ciclo_sueno_consolidacion` (dur > 30 s) →
"Cannot operate on a closed database". El contador `_in_flight_count` solo se
eleva con `active_request()`, que los tools del servidor de preview de rutas
nunca tomaban.

Tres pruebas deterministas (sin depender de los 30 s reales):
1. El timer vence DURANTE un tool con lease → se abstiene, la conexión sigue
   abierta y el último SQL del tool funciona.
2. Terminado el tool, el cierre por inactividad vuelve a funcionar.
3. Si el tool falla, el lease se libera (finally) y el cierre por inactividad
   también queda re-armado.
"""
import asyncio
import time

import pytest


def _spy_timer(ms, fired):
    """Envuelve _idle_release_callback para registrar cuántas veces dispara."""
    original = ms._idle_release_callback

    def spy():
        fired.append(ms._in_flight_count)
        return original()

    return spy


async def _hold_tool(mcp, seconds, fail=False):
    """Corre un tool con lease que usa la conexión antes y después de dormir."""
    from core.memory_service import get_cerebro

    @mcp.tool()
    async def hold(seconds: float) -> str:
        cerebro = get_cerebro()
        cerebro.cursor.execute('SELECT 1').fetchone()
        time.sleep(seconds)
        # Último SQL tras vencer el timer: falla con "closed database" sin lease.
        cerebro.cursor.execute('SELECT 2').fetchone()
        if fail:
            raise RuntimeError('boom')
        return 'ok'

    return await mcp.call_tool('hold', {'seconds': seconds})


def _arrange(monkeypatch, tmp_path, timeout=1):
    from core.memory_service import reset_cerebro
    import core.memory_service as ms

    db = tmp_path / 'lease.db'
    monkeypatch.setenv('BIORAG_PATH', str(db))
    monkeypatch.setenv('BIORAG_NEURONA', '0')
    monkeypatch.setenv('BIORAG_NO_LOG', '1')
    monkeypatch.setattr(ms, '_IDLE_TIMEOUT', timeout)
    reset_cerebro()
    fired = []
    monkeypatch.setattr(ms, '_idle_release_callback', _spy_timer(ms, fired))
    return ms, fired


def _wait_for(predicate, timeout=8.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


def test_timer_defers_and_tool_keeps_connection(monkeypatch, tmp_path):
    from core.memory_service import get_cerebro
    from core.mcp_server.route_verdict import LeasedRouteFastMCP

    ms, fired = _arrange(monkeypatch, tmp_path, timeout=1)
    cerebro = get_cerebro()  # abre la conexión y arma el timer (1 s)

    asyncio.run(_hold_tool(LeasedRouteFastMCP('lease-ok'), seconds=2.5))

    # 1. El timer venció mientras el tool corría y se ABSTUVO (lease > 0).
    assert fired, 'el timer no llegó a vencer durante el tool'
    assert all(count > 0 for count in fired), \
        f'el timer cerró sin lease activo: in_flight={fired}'
    # 2. La conexión siguió viva: el SQL final del tool no lanzó.
    assert cerebro._conn_released is False
    assert cerebro.cursor.execute('SELECT 3').fetchone()[0] == 3
    assert ms._in_flight_count == 0  # el lease se soltó al terminar


def test_idle_close_resumes_after_tool(monkeypatch, tmp_path):
    from core.memory_service import get_cerebro
    from core.mcp_server.route_verdict import LeasedRouteFastMCP

    ms, fired = _arrange(monkeypatch, tmp_path, timeout=1)
    cerebro = get_cerebro()

    asyncio.run(_hold_tool(LeasedRouteFastMCP('lease-idle'), seconds=2.5))

    # Terminó el tool → el cierre por inactividad debe volver a operar.
    released = _wait_for(lambda: getattr(cerebro, '_conn_released', False))
    assert released, 'el cierre por inactividad no se re-armó tras el tool'
    assert 0 in fired, 'el timer nunca corrió con in_flight==0 tras el tool'

    # Y la conexión se recupera sola en el siguiente acceso.
    cerebro2 = get_cerebro()
    assert cerebro2.cursor.execute('SELECT 4').fetchone()[0] == 4


def test_failing_tool_releases_lease(monkeypatch, tmp_path):
    from core.memory_service import get_cerebro
    from core.mcp_server.route_verdict import LeasedRouteFastMCP

    ms, fired = _arrange(monkeypatch, tmp_path, timeout=1)
    cerebro = get_cerebro()

    with pytest.raises(Exception):
        asyncio.run(_hold_tool(LeasedRouteFastMCP('lease-fail'),
                               seconds=2.5, fail=True))

    assert ms._in_flight_count == 0, 'el tool falló y el lease quedó colgado'
    assert cerebro._conn_released is False
    released = _wait_for(lambda: getattr(cerebro, '_conn_released', False))
    assert released, 'el cierre por inactividad no volvió tras un tool fallido'
