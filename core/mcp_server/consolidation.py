"""MCP Tools for memory consolidation and sleep cycle management.

Exposes tools:
- consolidar
- sueno
"""

import io
import json
import sys
import time
from typing import Any

from core.mcp_server._shared import _procesar_rutas_de_sueno, _get_cerebro, _interceptar

_ULTIMO_SUENO_TS: float = 0.0


def register(mcp: Any, *, cortical_cache=None, latent_routes=None, route_sleep=None) -> None:
    @mcp.tool(
        name="consolidar",
        description=(
            "Fija recuerdos nuevos. Ejecuta un ciclo que también puede cambiar conexiones; no es una consulta.\n\n"
            "Fijá los recuerdos nuevos permanentemente. Llamá a consolidar después de aprender. Si no lo hacés, los nodos nuevos se borran en el siguiente ciclo.\n\n"
            "El ciclo de sueño hace: fortalece nodos nuevos, debilita los viejos, borra conexiones débiles, evita saturación, y mueve todo de memoria temporal a permanente.\n\n"
            "La energía se calcula automáticamente (nodos activos × 1.6, mínimo 10). No requiere parámetros."
        ),
    )
    def biorag_consolidar() -> str:
        global _ULTIMO_SUENO_TS
        cerebro = _get_cerebro()
        try:
            ahora = time.time()
            n_pendientes = 0
            try:
                n_pendientes = cerebro.cursor.execute("SELECT COUNT(*) FROM corto_plazo").fetchone()[0]
            except Exception:
                pass

            if n_pendientes == 0 and (ahora - _ULTIMO_SUENO_TS) < 15.0:
                route_status = _procesar_rutas_de_sueno(route_sleep, cerebro.conn)
                return json.dumps({
                    "status": "ok",
                    "mensaje": "⚡ Consolidación omitida: No hay recuerdos nuevos en memoria temporal (corto_plazo) y el último ciclo de sueño ocurrió recientemente.",
                    "nodos_pendientes": 0,
                    "guardrail_activo": True,
                    **({"estado_rutas": route_status} if route_status is not None else {}),
                }, ensure_ascii=False)

            old_stdout = sys.stdout
            sys.stdout = captured = io.StringIO()
            try:
                cerebro.ciclo_sueno_consolidacion()
                _ULTIMO_SUENO_TS = time.time()
                route_status = _procesar_rutas_de_sueno(route_sleep, cerebro.conn)
                if cortical_cache is not None:
                    from core.local_routes_cli import enabled
                    if enabled():
                        if latent_routes is not None:
                            import os
                            import sqlite3
                            from core.local_routes_cli import SCOPE
                            try:
                                latent_routes.consolidate(os.environ.get('AGENT_NAME', 'stdio'), cerebro.conn, SCOPE)
                            except (ValueError, sqlite3.Error):
                                pass
                        cortical_cache.refresh(cerebro.conn)
            finally:
                sys.stdout = old_stdout
            output = captured.getvalue()
            _interceptar("consolidar", output.strip(), cerebro)
            return json.dumps({
                "status": "ok",
                "mensaje": output.strip(),
                **({"estado_rutas": route_status} if route_status is not None else {}),
            }, ensure_ascii=False)
        finally:
            cerebro.cerrar_sistema()

    @mcp.tool(
        name="sueno",
        description=(
            "Ejecuta mantenimiento de la memoria; no lo uses para responder una consulta ni para mejorar un solo resultado.\n\n"
            "Alias viejo de consolidar. Usá consolidar en vez de esta. Misma funcionalidad, sin parámetros."
        ),
    )
    def biorag_sueno() -> str:
        return biorag_consolidar()
