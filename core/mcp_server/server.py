"""BioRAG MCP Server — Memoria compartida OEC via Model Context Protocol.

Expone la corteza biologica de BioRAG como herramientas MCP para que
cualquier IDE/CLI (OpenCode, VS Code, Cursor, Cline) se conecte a la
memoria compartida de los agentes OEC sin ejecutar comandos shell.

Uso:
  python3 mcp_server.py              # stdio transport (modo subproceso)
  python3 mcp_server.py --sse        # SSE transport (modo servidor HTTP)
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Optional

from core.paths import project_root

# Cargar .env.local explícitamente para que el MCP server no dependa de que
# el entorno de ejecución (OpenCode, VS Code, etc.) lo inyecte.
_PROJECT_ROOT = project_root()
for _dotenv_candidate in (".env.local", ".env"):
    _dotenv_path = os.path.join(_PROJECT_ROOT, _dotenv_candidate)
    if os.path.exists(_dotenv_path):
        try:
            from dotenv import load_dotenv
            load_dotenv(_dotenv_path, override=False)
        except ImportError:
            # python-dotenv no instalado: se asume que las variables vienen del entorno.
            pass
        break

logging.basicConfig(
    level=logging.WARNING,
    stream=sys.stderr,
    format="%(asctime)s [%(levelname)s] biorag-mcp: %(message)s",
)
logger = logging.getLogger(__name__)

if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Warmup silencioso de WordNet para eliminar latencia en primera query
try:
    from core.clasificador_wordnet import obtener_lexnames_query
    obtener_lexnames_query("test")
except Exception:
    pass

from core.mcp_server import communication as _mcp_communication
from core.mcp_server import catalog as _mcp_catalog
from core.mcp_server import synapses as _mcp_synapses
from core.mcp_server import concept_hub_tools as _mcp_concept_hub_tools
from core.mcp_server import introspection as _mcp_introspection
from core.mcp_server import consolidation as _mcp_consolidation
from core.mcp_server import daemon as _mcp_daemon
from core.mcp_server import session as _mcp_session
from core.mcp_server import oracle as _mcp_oracle
from core.mcp_server import sync as _mcp_sync
from core.mcp_server import calibrar as _mcp_calibrar
from core.mcp_server import resources as _mcp_resources
from core.mcp_server import update_checker as _mcp_updates
from core.mcp_server import prompt as _mcp_prompt
from core.mcp_server import write as _mcp_write
from core.mcp_server import search as _mcp_search
from core.mcp_server.prompt import MEMORY_BRIEF, instructions_for


# Editorial order for an agent's daily work, not measured call frequency.
_TOOL_PRIORITY = (
    # Recall, save, persist, and maintain specific memories.
    "recordar", "aprender", "consolidar", "actualizar", "vincular",
    "registrar_correccion", "revisar_correccion", "confirmar_correccion",
    "feedback", "sustantivos", "agregar_sustantivos", "desvincular",
    # Verdicts on provisional route suggestions (registered only while routes are enabled).
    "evaluar_aporte_ruta", "revocar_ruta_provisional",
    # Inspect the vocabulary and memory before making broader changes.
    "introspeccion", "listar_categorias", "mapear", "listar_dimensiones_por_tipo",
    "listar_tipos_dimension", "listar_dimensiones",
    # Session and multi-agent coordination.
    "contexto_inicio", "contexto_fin", "leer_mensajes", "comunicar", "marcar_como_leido",
    # Specialized retrieval configuration.
    "concept_hub_buscar", "concept_hub_listar", "concept_hub_crear",
    "concept_hub_agregar_bridges", "concept_hub_eliminar", "concept_hub_cargar_iniciales_tool",
    # Diagnostics, integrations, and maintenance.
    "metricas_historial", "hormiguita_estado", "estado_dmn",
    "sync_status", "export_sync", "export_full", "oraculo_preguntar", "oraculo_inicio",
    "sueno", "hormiguita", "calibrar", "planificar_actualizacion_sistema",
)
_LEGACY_ALIASES = ("buscar", "guardar", "asociar", "estado", "corteza")


def _build_server(*, corrections_stdio=False, warm_cortical=False):
    routes_mode = os.environ.get('BIORAG_RUTAS_MODO', 'off') if corrections_stdio else 'off'
    if routes_mode not in ('off', 'deteccion', 'sombra', 'promocion'):
        raise ValueError('BIORAG_RUTAS_MODO no disponible.')
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise ImportError(
            "BioRAG MCP server requires the 'mcp' 1.x package (mcp>=1.0.0,<2).\n"
            f"  pip install 'mcp>=1.0.0,<2'\n  ({exc})"
        ) from exc

    normal_routes = (corrections_stdio and routes_mode == "off"
                     and os.environ.get("BIORAG_RUTA_PROVISIONAL", "1") == "1")
    update_checker = _mcp_updates.UpdateChecker()

    VersionAwareFastMCP = _mcp_updates.version_aware_server_class(
        FastMCP,
        update_checker,
        logger,
    )

    # ORACLE_PROMPT va aquí como `instructions`: es el contexto base del agente.
    # MCP lo devuelve en initialize; el cliente decide si lo presenta al modelo.
    update_instructions = (
        MEMORY_BRIEF + "\n\n"
        + "📢 UPDATE PROTOCOL:\n"
        "If a tool response contains '[BIORAG UPDATE AVAILABLE]', "
        "it is MANDATORY to relay that notice to the user in your reply so they know they must run 'biorag update'. "
        "Notify the user, then handle their request as usual. "
        "The notice repeats on later tool calls while the database stays out of sync — "
        "do not treat it as already reported after the first time.\n\n"
        + instructions_for(routes_active=normal_routes)
        + "\n\nWhen you receive a BioRAG stable-update notice, tell the user and ask for "
        "explicit authorization before applying it. Use planificar_actualizacion_sistema "
        "to inspect the plan, then run its returned CLI command in a separate terminal "
        "process only after approval. Do not report success until the CLI receipt confirms "
        "status=ok and the database update ID is verified. If the MCP transport closes, "
        "inspect the receipt and wait for the host to reconnect; never replace the database."
    )
    class OrderedFastMCP(VersionAwareFastMCP):
        async def list_tools(self):
            tools = await super().list_tools()
            priority = {name: i for i, name in enumerate(_TOOL_PRIORITY + _LEGACY_ALIASES)}
            return sorted(tools, key=lambda tool: (priority.get(tool.name, len(priority)), tool.name))

    mcp = OrderedFastMCP(
        "biorag",
        instructions=update_instructions,
    )

    # ── Submódulos extraídos (Fase 2) ────────────────────────────────────────
    _mcp_communication.register(mcp)
    _mcp_catalog.register(mcp)
    _mcp_concept_hub_tools.register(mcp)
    _mcp_introspection.register(mcp)
    cortical_cache = latent_routes = route_detection = route_pilot = None
    if corrections_stdio:
        from core.memory.cortical_cache import CorticalCache
        from core.memory.latent_routes import LatentRoutes
        cortical_cache = CorticalCache()
        if routes_mode == 'deteccion':
            from core.mcp_server.route_detection import RouteDetection
            route_detection = RouteDetection(mcp.get_context)
        elif routes_mode in ('sombra', 'promocion'):
            from core.mcp_server.route_pilot import RoutePilot, register
            route_pilot = route_detection = RoutePilot(mcp.get_context, routes_mode)
            register(mcp, route_pilot)
        else:
            latent_routes = LatentRoutes()
        if warm_cortical:
            from contextlib import closing
            from core.database_access import connect_readonly
            from core.local_routes_cli import enabled
            from core.paths import resolve_db_path
            import sqlite3
            if enabled():
                try:
                    with closing(connect_readonly(resolve_db_path())) as conn:
                        cortical_cache.refresh(conn)
                except (OSError, sqlite3.Error):
                    pass
    route_sleep = route_pilot.close if route_pilot else None
    _mcp_consolidation.register(mcp, cortical_cache=cortical_cache, latent_routes=latent_routes, route_sleep=route_sleep)
    _mcp_daemon.register(mcp)
    _mcp_session.register(mcp, route_sleep=route_sleep)
    _mcp_oracle.register(mcp)
    if route_pilot is None:
        _mcp_sync.register(mcp)
    _mcp_calibrar.register(mcp)
    _mcp_resources.register(mcp)
    if route_pilot is None:
        _mcp_updates.register(mcp, update_checker)
    _mcp_prompt.register(mcp, routes_active=normal_routes)
    _mcp_write.register(mcp)
    provisional_routes = None
    if route_pilot is not None and routes_mode == 'sombra':
        from core.mcp_server import route_provisional
        if os.environ.get(route_provisional.FLAG) == '1':
            provisional_routes = route_provisional.ProvisionalRoutes(route_pilot, mcp.get_context)
            route_provisional.register(mcp, provisional_routes)
    elif corrections_stdio and routes_mode == 'off':
        from core.mcp_server import route_provisional
        if os.environ.get(route_provisional.FLAG, '1') == '1':
            routes_cls = route_provisional.ProvisionalRoutes
            if os.environ.get('BIORAG_RUTA_NAVEGACION', '0') == '1':
                from core.mcp_server import route_navigation
                routes_cls = route_navigation.NavigationRoutes
            provisional_routes = routes_cls(
                route_provisional.LocalRoutesDatabase(), mcp.get_context, automatic=True)
            route_provisional.register(mcp, provisional_routes)
            if routes_cls is not route_provisional.ProvisionalRoutes:
                route_navigation.register(mcp, provisional_routes)
    _mcp_synapses.register(mcp, latent_routes=latent_routes, provisional_routes=provisional_routes)
    _mcp_search.register(mcp, local_stdio=corrections_stdio, cortical_cache=cortical_cache,
                         latent_routes=latent_routes, route_emission=route_detection,
                         detection_only=route_detection is not None, route_shown=route_pilot.shown if route_pilot else None,
                         provisional_routes=provisional_routes)
    # Keep existing clients working unless the operator opts into the smaller catalog.
    if os.environ.get("BIORAG_MCP_LEGACY_ALIASES", "1") == "0":
        for alias in ("buscar", "guardar"):
            mcp.remove_tool(alias)
    from core.mcp_server import corrections as _mcp_corrections
    _mcp_corrections.register(mcp, stdio=corrections_stdio)
    from core.mcp_server import maintenance as _mcp_maintenance
    _mcp_maintenance.register(mcp, stdio=corrections_stdio)

    return mcp


# --- Entry point ------------------------------------------------------------

class _StdoutProtegido:
    """`sys.stdout` en modo stdio: `.buffer` es el canal JSON-RPC; todo lo demás es stderr.

    `mcp.server.stdio.stdio_server` escribe el protocolo en `sys.stdout.buffer`.
    Cualquier `print()` del motor (`[PMI] ...`, `Sinapsis establecida ...`) va a
    `write()`, que aquí termina en stderr: el log sigue visible y el protocolo
    queda limpio.
    """

    def __init__(self, canal, humano):
        self.buffer = canal
        self._humano = humano

    def write(self, texto):
        return self._humano.write(texto)

    def flush(self):
        self._humano.flush()

    def __getattr__(self, nombre):
        return getattr(self._humano, nombre)


def _proteger_canal_stdio() -> bool:
    """En stdio, el stdout del proceso ES el canal JSON-RPC: nadie más puede escribir ahí.

    Bug reproducido (experimento 07): los `print()` del motor iban al mismo fd 1
    con un búfer de bloque propio; se acumulaban sin verse y se volcaban de golpe
    en medio del stream (120 `vincular` seguidos => 77 líneas no-JSON en el canal).
    Arreglo en la raíz, independiente de qué módulo imprima:
      1. el fd 1 real se duplica y queda SOLO para el protocolo;
      2. el fd 1 pasa a apuntar a stderr (prints de C, de hijos como el daemon);
      3. `sys.stdout` = `_StdoutProtegido`: `.buffer` -> canal, `write` -> stderr.
    Si algo falla, no se toca nada (el server arranca como antes).
    """
    try:
        sys.stdout.flush()
        canal = os.fdopen(os.dup(sys.stdout.fileno()), "wb")
        os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
        sys.stdout = _StdoutProtegido(canal, sys.stderr)
        return True
    except Exception as exc:  # pragma: no cover - plataforma sin dup/dup2
        sys.stderr.write(f"BioRAG MCP: no se pudo aislar el canal stdio ({exc})\n")
        return False


def main(argv: Optional[list[str]] = None) -> int:
    argv = argv or sys.argv[1:]
    use_sse = "--sse" in argv
    if not use_sse:
        _proteger_canal_stdio()  # antes de construir el server y de lanzar el daemon
    port = 8080
    for i, a in enumerate(argv):
        if a == "--port" and i + 1 < len(argv):
            try:
                port = int(argv[i + 1])
            except ValueError:
                pass

    # Fail closed until the prior update's exact code/database contract is verified.
    from core.paths import resolve_db_path
    from core.update_barrier import runtime_status
    barrier = runtime_status(resolve_db_path())
    if not barrier.get("allowed"):
        sys.stderr.write(
            "BioRAG MCP startup blocked: an update is incomplete or its safety marker "
            f"is unreadable ({barrier.get('status')}; {barrier.get('path')}). "
            "Run the authorized CLI update/recovery procedure and verify its receipt before reconnecting.\n"
        )
        return 3

    try:
        server = _build_server(corrections_stdio=not use_sse, warm_cortical=True)
    except (ImportError, ValueError) as exc:
        sys.stderr.write(f"BioRAG MCP: {exc}\n")
        return 2

    update_checker = getattr(server, "update_checker", None)
    copy_pilot = not use_sse and os.environ.get('BIORAG_RUTAS_MODO') in ('sombra', 'promocion')
    if update_checker is not None and not copy_pilot:
        update_checker.start()  # petición remota en background; no retrasa initialize

    # El MCP es el guardián del daemon: al arrancar cualquier consola,
    # verifica que la hormiguita esté viva y la spawnea si hace falta.
    # El daemon es un proceso detachado que sobrevive al cierre de la sesión.
    try:
        from core.daemon_lifecycle import ensure_daemon_alive
        import threading

        def _spawn_daemon_bg() -> None:
            # Corre en el hilo de fondo: el try/except tiene que estar ACÁ
            # adentro, porque una excepción lanzada dentro del target de un
            # Thread vive en un contexto de ejecución distinto al del hilo
            # que llamó a .start() — un except afuera de threading.Thread(...)
            # solo captura fallos al crear/arrancar el hilo, no lo que pasa
            # una vez que ya está corriendo.
            try:
                ensure_daemon_alive(intervalo_horas=0.5)
            except Exception as exc:
                logger.warning("No se pudo verificar/spawnear el daemon: %s", exc)

        # ensure_daemon_alive() puede bloquear hasta ~5s (spawn_daemon_detached
        # espera el PID file del daemon en loop de 0.5s x10). Eso retrasaba
        # el handshake MCP (initialize) del transport stdio, causando
        # "context deadline exceeded" en el cliente. Se corre en background
        # para que server.run(transport="stdio") arranque a responder de
        # inmediato; el daemon igual queda spawneado (proceso detachado,
        # no depende de que este hilo termine).
        if not copy_pilot:
            threading.Thread(target=_spawn_daemon_bg, daemon=True).start()
    except Exception as exc:
        logger.warning("No se pudo verificar/spawnear el daemon: %s", exc)

    try:
        if use_sse:
            sys.stderr.write(f"BioRAG MCP iniciado en SSE :{port}\n")
            server.settings.port = port
            server.run(transport="sse")
        else:
            sys.stderr.write("BioRAG MCP iniciado (stdio)\n")
            server.run(transport="stdio")
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        logger.exception("BioRAG MCP server crashed")
        sys.stderr.write(f"BioRAG MCP server error: {exc}\n")
        return 1
    finally:
        if update_checker is not None:
            update_checker.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
