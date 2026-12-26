"""MCP Tools for synaptic graph link management and dopaminergic feedback.

Exposes tools:
- feedback
- vincular
- desvincular
- asociar
"""

import json
import sqlite3
from mcp.server.fastmcp import Context
from typing import Annotated, Optional, Any
from pydantic import Field

from core.mcp_server._shared import _get_cerebro, _interceptar


def register(mcp: Any, *, latent_routes=None, provisional_routes=None) -> None:
    description = (
            "Registra si un recuerdo fue útil. No confirma hechos ni reemplaza una corrección.\n\n"
            "Refuerzo Dopaminérgico por Error de Predicción de Recompensa (RPE v20.0 - Schultz 1997).\n"
            "Escribe refuerzo sináptico. No usar como sustituto del registro o evaluación de rutas, ni si el usuario limitó las escrituras.\n"
            "Casos activables: 1) confirmación explícita del usuario, 2) verificación por test/build, 3) tras usar un recuerdo en la respuesta (caso más común), 4) al cierre de sesión, 5) excepción única: duda real sin evidencia → no disparar.\n"
            "Aplica el Factor de Inercia Sináptica: nodos consolidados con historial de éxitos resisten fallos aislados, mientras que nodos nuevos son corregibles al instante."
        )
    def biorag_feedback(
        concepto: Annotated[str, Field(description="Nombre del concepto/nodo a retroalimentar (snake_case).")],
        util: Annotated[bool, Field(description="True si la memoria fue útil para resolver la tarea; False si fue irrelevante o errónea.")],
        motivo: Annotated[Optional[str], Field(description="Motivo u observación opcional sobre el feedback.")] = None,
    ) -> str:
        cerebro = _get_cerebro()
        try:
            exito = cerebro.aplicar_refuerzo_dopaminergico(concepto, exito=util, motivo=motivo)
            if not exito:
                return json.dumps({"status": "error", "mensaje": f"El concepto '{concepto}' no existe en largo plazo."}, ensure_ascii=False)
            accion = "Disparo dopaminérgico (+LTP)" if util else "Depresión por fracaso (-LTD)"
            return json.dumps({"status": "ok", "mensaje": f"Feedback dopaminérgico aplicado a '{concepto}': {accion}"}, ensure_ascii=False)
        finally:
            cerebro.cerrar_sistema()

    if provisional_routes is None or not provisional_routes.automatic:
        mcp.tool(name="feedback", description=description)(biorag_feedback)
    else:
        @mcp.tool(name="feedback", description=description.split("\n\n")[0] +
                  " Refuerza el recuerdo. Con confirmar_ruta, valida y registra por separado una recuperación confirmada.")
        def feedback_con_ruta(
            concepto: Annotated[str, Field(description="Nombre del concepto/nodo (snake_case).")],
            util: Annotated[bool, Field(description="True si fue útil; False si fue irrelevante o erróneo.")],
            ctx: Context,
            motivo: Annotated[Optional[str], Field(description="Motivo del feedback.")] = None,
            confirmar_ruta: Annotated[bool, Field(description=(
                "True solo si en su último mensaje la persona confirmó que era el recuerdo buscado, "
                "recuperado después de una omisión del mismo objetivo. La utilidad sola no confirma identidad."
            ))] = False,
            intento_ruta: Annotated[Optional[str], Field(description="Referencia de la búsqueda que omitió el recuerdo.")] = None,
            recuperacion_ruta: Annotated[Optional[str], Field(description="Referencia de la búsqueda que recuperó el recuerdo.")] = None,
            pista_ruta: Annotated[Optional[str], Field(description="Referencia opcional de la respuesta cronológica cuya asociación condujo al recuerdo.")] = None,
            ruta_nodos: Annotated[Optional[list], Field(description=(
                "Cadena de navegación confirmada: lista ordenada SOLO de nodos intermedios "
                "[{nodo, aporte}]; el destino va en concepto, nunca dentro. "
                "null/ausente = feedback común sin registro de ruta."
            ))] = None,
        ) -> str:
            raw = biorag_feedback(concepto, util, motivo)
            if not confirmar_ruta:
                return raw
            result = json.loads(raw)
            if not util or result['status'] != 'ok':
                route = {'estado': 'feedback_no_positivo'}
            else:
                try:
                    route = provisional_routes.confirm_selected(
                        ctx.session, concepto.lower().strip(), intento_ruta, recuperacion_ruta, pista_ruta,
                        ruta_nodos=ruta_nodos)
                except (OSError, ValueError, sqlite3.Error):
                    route = {'estado': 'error_registro'}
            saved = route['estado'] == 'guardada_en_observacion'
            route['guardada'] = saved
            if saved:
                route['mensaje'] = 'Ruta guardada en observación.'
            elif route['estado'] == 'destino_visible_antes':
                route['mensaje'] = ('No se guardó una ruta nueva: el recuerdo ya era visible en la búsqueda anterior. '
                                    'El estado general del feedback solo corresponde al refuerzo.')
            else:
                route['mensaje'] = ('No se guardó una ruta nueva. '
                                    'El estado general del feedback solo corresponde al refuerzo.')
            result['ruta'] = route
            return json.dumps(result, ensure_ascii=False)

    @mcp.tool(
        name="vincular",
        description=(
            "Crea un vínculo explícito entre recuerdos. No declara que uno sustituye al otro.\n\n"
            "Conectá dos nodos entre sí. Si A se conecta con B, B también se conecta con A. Ambos nodos deben existir ya en la memoria (guardados con aprender o consolidados). Cuando buscás uno, el otro aparece como resultado relacionado."
        ),
    )
    def biorag_vincular(
        a: Annotated[str, Field(
            description=(
                "a: Nombre del primer nodo (snake_case). Debe existir en la memoria."
            )
        )],
        b: Annotated[str, Field(
            description=(
                "b: Nombre del segundo nodo (snake_case). Debe existir en la memoria.\n\n"
                "La conexión es bidireccional: buscar A trae B, y buscar B trae A."
            )
        )],
    ) -> str:
        cerebro = _get_cerebro()
        try:
            a_norm, b_norm = a.lower().strip(), b.lower().strip()

            def _existe(nodo: str) -> bool:
                c = cerebro.cursor.execute("SELECT 1 FROM largo_plazo WHERE concepto = ?", (nodo,)).fetchone()
                if c:
                    return True
                return bool(cerebro.cursor.execute("SELECT 1 FROM corto_plazo WHERE concepto = ?", (nodo,)).fetchone())

            faltantes = []
            if not _existe(a_norm):
                faltantes.append(f"'{a}'")
            if not _existe(b_norm):
                faltantes.append(f"'{b}'")

            if faltantes:
                return json.dumps({
                    "status": "error",
                    "mensaje": f"No se pueden vincular: nodo(s) {', '.join(faltantes)} no existen en la memoria. Deben existir previamente (guardados con 'aprender' o 'guardar').",
                }, ensure_ascii=False)

            previous = None
            if latent_routes is not None and a_norm != b_norm:
                previous = cerebro.conn.execute(
                    'SELECT 1 FROM sinapsis WHERE origen=? AND destino=?', (a_norm, b_norm)
                ).fetchone()
            cerebro.establecer_asociacion(a, b)
            if latent_routes is not None and a_norm != b_norm and previous is None:
                import os
                from core.local_routes_cli import enabled
                if enabled():
                    latent_routes.act(os.environ.get('AGENT_NAME', 'stdio'), {a_norm, b_norm})
            _interceptar("vincular", f"{a} <--> {b}", cerebro)
            return json.dumps({
                "status": "ok",
                "mensaje": f"Sinapsis: '{a}' <--> '{b}'",
            }, ensure_ascii=False)
        finally:
            cerebro.cerrar_sistema()

    @mcp.tool(
        name="desvincular",
        description=(
            "Quita la conexión entre dos recuerdos. No lo uses solo para cambiar cuál aparece primero.\n\n"
            "Borrá la conexión entre dos nodos. Si al buscar A aparece B pero no tiene relación, llamá\n\n"
            "desvincular(a='A', b='B'). Cada conexión incorrecta que borrás mejora las búsquedas futuras."
        ),
    )
    def biorag_desvincular(
        a: Annotated[str, Field(
            description="Primer concepto (clave normalizada)."
        )],
        b: Annotated[str, Field(
            description="Segundo concepto (clave normalizada)."
        )],
        autor: Annotated[Optional[str], Field(
            description="Nombre del agente que reporta el falso positivo (para trazabilidad)."
        )] = None,
        query: Annotated[Optional[str], Field(
            description="Query que generó el falso positivo (para trazabilidad)."
        )] = None,
    ) -> str:
        from core.sinapsis import desvincular
        cerebro = _get_cerebro()
        try:
            eliminadas = desvincular(cerebro, a, b, autor=autor, query=query)
            return json.dumps({
                "status": "ok",
                "mensaje": f"Sinapsis eliminadas entre '{a}' y '{b}'",
                "eliminadas": eliminadas,
            }, ensure_ascii=False)
        finally:
            cerebro.cerrar_sistema()

    @mcp.tool(
        name="asociar",
        description=(
            "(legado) Alias de 'vincular' — preferir 'vincular' para identificar la operación cognitiva real. "
            "Parámetros: a (str), b (str) — ambos deben existir en la corteza. "
            "Retorna: {status, mensaje}"
        ),
    )
    def biorag_asociar(
        a: Annotated[str, Field(description="Primer concepto (clave normalizada).")],
        b: Annotated[str, Field(description="Segundo concepto (clave normalizada). La asociación es bidireccional.")],
    ) -> str:
        return biorag_vincular(a, b)
