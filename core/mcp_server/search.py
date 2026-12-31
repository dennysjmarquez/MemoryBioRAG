"""Deuda técnica trasladada intacta: submódulo de búsqueda MCP.

Expone tools de búsqueda y recuperación en BioRAG:
- recordar
- buscar
"""

from datetime import datetime
from functools import lru_cache
import json
import logging
import math
import os
import re
import sqlite3
import time
from typing import Annotated, Any, Optional, List

from pydantic import Field
from core.contextual.perspective import DESCRIPTION as PERSPECTIVE_DESCRIPTION

from core.identidad_unicode import normalizar_identidad
from core.mcp_server._shared import (
    LIMITE_MCP,
    MAX_ASOCIACIONES_FLAT,
    STALE_DAYS,
    STALE_HARD_CUTOFF_DAYS,
    THRESHOLD_RAFTAGA_MCP,
    _get_cerebro,
    _interceptar,
    _resolver_dimensiones,
    _sustantivo_valido,
)
from core.sinapsis import _tokenizar

logger = logging.getLogger("mcp_server")

@lru_cache(maxsize=16)
def _opciones_canal2(modo: str) -> dict[str, bool]:
    if modo == "ancla_c3":
        return {"ancla_c3": True}
    if modo == "manual_estable":
        return {"estable_por_raiz": True}
    if modo != "historico":
        logger.warning(
            "BIORAG_CANAL2_MODO inválido: %.120r. Valores admitidos: ancla_c3, "
            "manual_estable, historico. Se usará el orden histórico.", modo,
        )
    return {}


_GUIA_LECTURA_ASOCIACIONES = (
    "CÓMO INTERPRETAR LA RESPUESTA\n"
    "Separá lo que dice el recuerdo de las asociaciones que ofrece para seguir buscando. "
    "Los vecinos son pistas, no evidencia: verificá su contenido antes de citarlo. "
    "La cantidad de resultados o enlaces no prueba relevancia. "
    "Si no encontrás lo esperado, decí «no lo recuperé con esta búsqueda», "
    "no «ese recuerdo nunca existió». Si `sinapsis_creadas: []`, decí "
    "«esta llamada no reportó enlaces nuevos», no «buscar nunca modifica la base».\n"
    "Para evaluar Estrella C3, compará el mismo recuerdo raíz en dos copias idénticas: "
    "orden histórico frente a C3. Mostrá cuáles de los hasta cinco vecinos de cada modo "
    "ayudan a encontrar la fuente esperada. No cambies la configuración de producción "
    "ni hagas el ensayo sobre la base viva.\n\n"
)

_PERSPECTIVE_DISABLED_DESCRIPTION = (
    "Opcional con el prototipo temporal apagado: para consultar un dato actual con "
    "evidencia de correcciones confirmadas, enviar {entity, attribute, scope, at, intent}. "
    "Ejemplo: entity='servicio atlas', attribute='puerto', scope='produccion', "
    "at=fecha consultada en segundos UNIX, intent='current'. Usar las mismas claves que "
    "en la corrección. No deduce intención del texto ni recupera candidatos ausentes. "
    "Solo si competencia_contextual.status='resolved', usar su winner como vigente para "
    "ese contexto. Con conflict, unknown o retrieval_gap no asumir que el primero es vigente. "
    "Sin contexto_vigencia, se mantiene la búsqueda normal. El prototipo experimental de "
    "seis modos es distinto, está desactivado por defecto y se habilita con "
    "BIORAG_TEMPORAL_PROTOTYPE=1."
)


def _serializar_asociaciones(asociaciones, asociados, max_items) -> dict:
    """Serializa el campo `asociaciones` de un resultado como objeto compacto.

    Transforma la lista plana de nombres (que en hubs llega a 167 conexiones y
    infla el JSON hasta truncar el cliente MCP) en {total, items, truncada}:
    - total: conteo REAL de conexiones del nodo — la información nunca se pierde.
    - items: hasta `max_items` nombres (0 = todos).
    - truncada: True si el nodo tiene más conexiones de las mostradas.

    Si asociados=False o no hay asociaciones, devuelve objeto vacío. Solo es
    serialización: la columna `largo_plazo.asociaciones` y la tabla `sinapsis`
    (fuente canónica) quedan intactas.
    """
    if not asociados or not asociaciones:
        return {"total": 0, "items": [], "truncada": False}
    nombres = [v.strip() for v in asociaciones.split(",") if v.strip()]
    total = len(nombres)
    if max_items is not None and max_items > 0 and total > max_items:
        return {"total": total, "items": nombres[:max_items], "truncada": True}
    return {"total": total, "items": nombres, "truncada": False}


def _confianza_calibrada(cerebro, score) -> float:
    """Probabilidad calibrada (Platt) del score crudo, o el score si no hay calibrador."""
    try:
        if hasattr(cerebro, "confianza_calibrada"):
            return cerebro.confianza_calibrada(score)
    except Exception:
        pass
    return float(score)


def _nivel_certeza(cerebro, score) -> str:
    """Nivel de honestidad epistémica: evidencia_directa / relacionado_confianza_media / sin_evidencia_directa."""
    try:
        if hasattr(cerebro, "nivel_certeza"):
            return cerebro.nivel_certeza(score)
    except Exception:
        pass
    if score >= 0.60:
        return "evidencia_directa"
    if score >= 0.35:
        return "relacionado_confianza_media"
    return "sin_evidencia_directa"


def _parsear_fechas(dias, desde, hasta):
    """Parsea parámetros temporales y retorna (desde_ts, hasta_ts, error_json).
    Si hay error, error_json es un string JSON listo para retornar."""
    ahora = time.time()
    hasta_ts = ahora + 86400
    desde_ts = 0
    if dias:
        desde_ts = ahora - (dias * 86400)
    elif desde:
        try:
            from datetime import datetime
            desde_ts = datetime.strptime(desde, "%Y-%m-%d").timestamp()
        except ValueError:
            return 0, 0, json.dumps({
                "status": "error",
                "mensaje": f"Fecha 'desde' inválida: '{desde}'. Formato: YYYY-MM-DD",
            }, ensure_ascii=False)
    if hasta:
        try:
            from datetime import datetime
            hasta_ts = datetime.strptime(hasta, "%Y-%m-%d").timestamp() + 86400
        except ValueError:
            return 0, 0, json.dumps({
                "status": "error",
                "mensaje": f"Fecha 'hasta' inválida: '{hasta}'. Formato: YYYY-MM-DD",
            }, ensure_ascii=False)
    return desde_ts, hasta_ts, None


def _aviso_brecha(detalle: str, *, rafaga_ejecutada: bool) -> str:
    paso = (
        "La ráfaga ya se ejecutó. No repitas la misma búsqueda."
        if rafaga_ejecutada else
        "Si tienes una pista nueva, reformula la búsqueda antes de ampliar con una ráfaga."
    )
    return (
        f"🍽️ BRECHA DE CONOCIMIENTO ({detalle}): "
        "esta búsqueda no aporta evidencia suficiente; no demuestra ausencia en la memoria. "
        f"{paso} Si buscas un episodio y conoces el período, usa desde y hasta. "
        "Separa lo recuperado de lo inferido. No guardes ni modifiques recuerdos solo por este aviso."
    )


def _leer_antiguedad_y_categoria(cursor, conceptos) -> tuple:
    """Fecha de creación y nombre de categoría de cada concepto.

    Retorna (edad_map, cat_map): {concepto: creado_en_ts} y {concepto: nombre}.
    Busca primero en largo_plazo (``creado_en``) y luego en corto_plazo
    (``timestamp``) para los que falten. Solo lee: no toca ranking ni datos.
    Si la lectura falla, lo registra (antes se tragaba en silencio y dejaba
    fecha_legible/edad_dias/stale muertos para siempre).
    """
    edad_map: dict = {}
    cat_map: dict = {}
    pendientes = list(dict.fromkeys(c for c in conceptos if c))
    consultas = (
        "SELECT l.concepto, l.creado_en, c.name FROM largo_plazo l "
        "LEFT JOIN categories c ON c.id = l.categoria WHERE l.concepto IN ({ph})",
        "SELECT cp.concepto, cp.timestamp, c.name FROM corto_plazo cp "
        "LEFT JOIN categories c ON c.id = cp.categoria WHERE cp.concepto IN ({ph})",
    )
    for sql in consultas:
        if not pendientes:
            break
        try:
            for i in range(0, len(pendientes), 900):
                lote = pendientes[i:i + 900]
                cursor.execute(sql.format(ph=",".join("?" * len(lote))), lote)
                for conc, creado, cat_nombre in cursor.fetchall():
                    if conc not in edad_map:
                        edad_map[conc] = creado if creado else 0
                        cat_map[conc] = cat_nombre or ""
        except sqlite3.Error as exc:
            logger.warning("recordar: no se pudo leer la antigüedad de los resultados: %s", exc)
        pendientes = [c for c in pendientes if c not in edad_map]
    return edad_map, cat_map


CORRECTION_ROUTE_DESCRIPTION = (
    "Consulta las rutas de corrección confirmadas y, si hay una coincidencia respaldada por contexto, "
    "devuelve sugerencias en un bloque separado. No cambia el orden ni el contenido de los resultados "
    "normales. Usa false para no consultar rutas en esta búsqueda. No borra ni revoca correcciones. "
    "En trazabilidad.rutas_correccion.estado, error_lectura indica un fallo interno al leer rutas "
    "(cero aportes y sin detalles privados), distinto de sin_coincidencia."
)
CORRECTION_CONTEXT_DESCRIPTION = (
    "Pista independiente conocida en esta conversación (p. ej. proyecto o entorno), no una "
    "repetición de la consulta. Si se omite, se prueban los sustantivos clave y paráfrasis explícitos "
    "de esta llamada. No inventes pistas. Solo para MCP local por stdio."
)


def _recordar_impl(
    query: Optional[str] = None,
    deep: bool = False,
    cat: Optional[str] = None,
    completo: bool = False,
    asociados: bool = True,
    limite: Optional[int] = None,
    preview_chars: Optional[int] = None,
    context_window: int = 0,
    forzar_rafaga: bool = False,
    rafaga_palabras: Optional[str] = None,
    pagina: int = 1,
    parafrasis: Optional[str] = None,
    dimensiones: Optional[Any] = None,
    dias: Optional[int] = None,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    autor: Optional[str] = None,
    modo_estricto: bool = False,
    buscar_por_rol: Optional[str] = None,
    usar_inferencia: bool = True,
    ordenar_por: str = "relevancia",
    asociaciones_max: Optional[int] = None,
    sustantivos_clave: Optional[str] = None,
    contexto_vigencia: Optional[dict] = None,
    usar_correcciones: bool = True,
    contexto_ruta: Optional[str] = None,
    pregunta_original: Optional[str] = None,
    *, local_stdio: bool = False, cortical_cache=None, latent_routes=None, route_emission=None, verdict_preview=False, emit_route_warning=True, detection_only=False, route_shown=None, provisional_routes=None,
) -> str:
    # Gate experimental: mismo servidor real, sin cambiar el contrato estable.
    temporal_prototype = os.environ.get('BIORAG_TEMPORAL_PROTOTYPE', '0') == '1'
    if temporal_prototype:
        from core.contextual.perspective import validate, PerspectiveError
        try:
            contexto_vigencia = validate(contexto_vigencia)
        except PerspectiveError as exc:
            code = str(exc).split(':', 1)[0]
            return json.dumps({
                'status': 'error', 'codigo': code, 'mensaje': str(exc),
                'parametro_faltante': ('contexto_vigencia.mode' if code == 'CONTEXTO_VIGENCIA_REQUERIDO' else 'contexto_vigencia'),
                'busqueda_ejecutada': False,
                # Alias del prototipo anterior para consumidores ya conectados.
                'error': code, 'instrucciones': str(exc),
            }, ensure_ascii=False)
    if limite is None:
        limite = LIMITE_MCP

    # asociaciones_max: 0 = lista completa, None = default de env (12).
    # Solo aplica si asociados=True; si asociados=False el campo queda vacío.
    if asociaciones_max is None:
        asociaciones_max = MAX_ASOCIACIONES_FLAT

    # ── SANITIZACIÓN Y VALIDACIÓN DE ENTRADAS ADVERSARIALES ──
    def _sanitizar_string(s):
        if s is None:
            return None
        if not isinstance(s, str):
            s = str(s)
        # Mantener el límite antes de procesar texto de longitud arbitraria.
        if len(s) > 500:
            s = s[:500]
        s = normalizar_identidad(s)
        # Truncar palabras individuales a 64 caracteres
        palabras = s.split()
        palabras_sanas = [p[:64] for p in palabras]
        return " ".join(palabras_sanas)

    if query is not None:
        query = _sanitizar_string(query)
            
    if parafrasis is not None:
        # En parafrasis, las variantes están separadas por comas, no solo por espacios
        if not isinstance(parafrasis, str):
            parafrasis = str(parafrasis)
        if len(parafrasis) > 500:
            parafrasis = parafrasis[:500]
        parafrasis = normalizar_identidad(parafrasis)
        partes = parafrasis.split(",")
        parafrasis = ",".join([_sanitizar_string(p.strip()) for p in partes if p.strip()])
            
    if rafaga_palabras is not None:
        # Igual para rafaga_palabras
        if not isinstance(rafaga_palabras, str):
            rafaga_palabras = str(rafaga_palabras)
        if len(rafaga_palabras) > 500:
            rafaga_palabras = rafaga_palabras[:500]
        rafaga_palabras = normalizar_identidad(rafaga_palabras)
        partes = rafaga_palabras.split(",")
        rafaga_palabras = ",".join([_sanitizar_string(p.strip()) for p in partes if p.strip()])

    # ── VALIDACIÓN CONDICIONAL DE OBLIGATORIEDAD (Fase 6B / Aureon Spec) ──
    # Es OBLIGATORIO en toda búsqueda textual (query no vacío).
    # Excepciones legítimas:
    #   1) Consulta cronológica pura: query is None o vacío, sin dimensiones
    #   2) Consulta exclusivamente dimensional: query is None o vacío, con dimensiones
    query_tiene_texto = query is not None and bool(str(query).strip())

    if query_tiene_texto:
        if sustantivos_clave is None or not str(sustantivos_clave).strip():
            return json.dumps({
                "status": "error",
                "codigo": "SUSTANTIVOS_CLAVE_REQUERIDOS",
                "mensaje": (
                    "❌ SUSTANTIVOS_CLAVE_REQUERIDOS — búsqueda semántica NO ejecutada.\n\n"
                    "El parámetro 'sustantivos_clave' es OBLIGATORIO en toda búsqueda textual.\n"
                    "Debes interpretar qué intenta recordar el usuario y extraer conceptos centrales de esa intención.\n\n"
                    "Pauta recomendada: habitualmente entre 2 y 4 conceptos centrales (permitido de 1 a 10 términos válidos).\n"
                    "Ejemplo: query='¿qué fotos tomé en el paseo por la montaña?'\n"
                    "         sustantivos_clave='fotografia,montana,paisaje,viaje'\n\n"
                    "Formato: minúsculas, sin tildes, separados por coma (2-15 chars por término, solo alfanuméricos y guion bajo)."
                ),
                "parametro_faltante": "sustantivos_clave",
            }, ensure_ascii=False)

    sustantivos_clave_norm = None
    if sustantivos_clave is not None:
        sk_raw = str(sustantivos_clave).strip()
        if sk_raw != "":
            from core.memory_store import normalizar_sustantivos_clave, normalizar_sustantivos_clave_exacto
            sustantivos_clave_exactos = normalizar_sustantivos_clave_exacto(sk_raw)
            sk_unicos = [t for t in sustantivos_clave_exactos.split(",") if t] if sustantivos_clave_exactos else []
            sustantivos_clave_norm = normalizar_sustantivos_clave(sustantivos_clave_exactos)
            if not sk_unicos and query_tiene_texto:
                return json.dumps({
                    "status": "error",
                    "codigo": "SUSTANTIVOS_CLAVE_REQUERIDOS",
                    "mensaje": (
                        "❌ SUSTANTIVOS_CLAVE_REQUERIDOS — búsqueda semántica NO ejecutada.\n\n"
                        "El parámetro 'sustantivos_clave' no contenía términos válidos tras normalizar.\n"
                        "Pauta habitual: de 2 a 4 términos centrales (permitido de 1 a 10 conceptos válidos)."
                    ),
                    "parametro_faltante": "sustantivos_clave",
                }, ensure_ascii=False)

            if len(sk_unicos) > 10:
                return json.dumps({
                    "status": "error",
                    "codigo": "SUSTANTIVOS_CLAVE_CANTIDAD_INVALIDA",
                    "mensaje": (
                        "❌ SUSTANTIVOS_CLAVE_CANTIDAD_INVALIDA — búsqueda NO ejecutada.\n\n"
                        f"Se recibieron {len(sk_unicos)} términos; el máximo técnico permitido es 10.\n"
                        "Pauta recomendada: habitualmente entre 2 y 4 conceptos centrales (o hasta 10 si cada uno aporta información distintiva)."
                    ),
                    "parametro": "sustantivos_clave",
                    "cantidad_recibida": len(sk_unicos),
                }, ensure_ascii=False)

            for _sk_term in sk_unicos:
                if not _sustantivo_valido(_sk_term):
                    return json.dumps({
                        "status": "error",
                        "codigo": "SUSTANTIVOS_CLAVE_FORMATO_INVALIDO",
                        "mensaje": (
                            f"❌ SUSTANTIVOS_CLAVE_FORMATO_INVALIDO — búsqueda NO ejecutada.\n\n"
                            f"SUSTANTIVOS_CLAVE_FORMATO_INVALIDO: el término '{_sk_term}' no cumple "
                            "(2-15 chars, sin espacios, solo alfanuméricos y guion bajo)."
                        ),
                        "parametro": "sustantivos_clave",
                        "termino_invalido": _sk_term,
                    }, ensure_ascii=False)
            if not sk_unicos:
                sustantivos_clave_norm = None

    # Validaciones de tipos y rangos numéricos
    if not isinstance(pagina, int):
        try:
            pagina = int(pagina)
        except:
            pagina = 1
    if pagina < 1:
        pagina = 1
    elif pagina > 1000000:
        pagina = 1000000

    if not isinstance(limite, int):
        try:
            limite = int(limite)
        except:
            limite = LIMITE_MCP
    if limite <= 0:
        return json.dumps({
            "status": "error",
            "mensaje": "El parámetro 'limite' debe ser un entero positivo mayor a 0.",
        }, ensure_ascii=False)

    if not isinstance(context_window, int):
        try:
            context_window = int(context_window)
        except:
            context_window = 0
    if context_window < 0 or context_window > 5:
        return json.dumps({
            "status": "error",
            "mensaje": "El parámetro 'context_window' debe estar en el rango [0, 5].",
        }, ensure_ascii=False)

    if dias is not None:
        if not isinstance(dias, int):
            try:
                dias = int(dias)
            except:
                dias = None
        if dias is not None and dias < 0:
            return json.dumps({
                "status": "error",
                "mensaje": "El parámetro 'dias' debe ser un entero positivo.",
            }, ensure_ascii=False)

    cerebro = _get_cerebro()
    try:
        if preview_chars is None:
            preview_chars = 0 if completo else 1500

        # ── VALIDACIÓN DE PARÁMETROS (warnings inmediatos) ──────────
        _warnings = []

        # Purga de cuarentena vencida: corre en cada recordar (path caliente)
        n_purgados = cerebro.purgar_cuarentena_vencida()
        if n_purgados > 0:
            _warnings.append(
                f"🧹 Se purgaron {n_purgados} nodo(s) de cuarentena vencida "
                "(fecha_expiracion < ahora). Si esperabas verlos, su cuarentena expiró."
            )
        if query is not None:
            if parafrasis is None:
                _warnings.append("⚠️ parafrasis=None — Sin parafrasis, el recall es ~40%. Generá 3-5 reformulaciones.")
            if dias is None and desde is None:
                _warnings.append("⚠️ dias=None, desde=None — Sin filtro temporal, traés TODO incluyendo cosas viejas.")
            if not asociados:
                _warnings.append("⚠️ asociados=False — No ves las conexiones de los nodos. Usá asociados=True.")
            if dimensiones is None or (isinstance(dimensiones, str) and not dimensiones.strip()):
                _warnings.append(
                    "⚠️ dimensiones=None — Sin boost semántico. "
                    "Usá dimensiones cuando busques por propiedades ontológicas "
                    "(emoción, entidad, acción, cualidad, coordenada, intención, dominio, cualia, epistemia, escala_abstraccion, centralidad_identitaria, textura_experiencial, modalidad). "
                    # D17: el ejemplo anterior (dimensiones='intencion_aprender') no era JSON
                    # y el propio recordar lo rechazaba; mismo formato que exige aprender.
                    # Sin llaves a propósito: los clientes extraen el JSON de la respuesta
                    # desde la primera '{' y un aviso con llaves lo rompería.
                    "Formato: objeto JSON con el eje como clave y una lista de valores. "
                    "Ejemplo: clave \"intencion\" con [\"intencion_aprender\"], "
                    "o clave \"dominio\" con [\"dominio_tecnico\"]"
                )

        # Sin query → log cronológico puro por creado_en
        # PERO si hay dimensiones, saltar al flujo dimensional (no cronológico)
        if (query is None or (isinstance(query, str) and not query.strip())) and not dimensiones:
            desde_ts, hasta_ts, fechas_error = _parsear_fechas(dias, desde, hasta)
            if fechas_error:
                return fechas_error

            sql = "SELECT concepto, contenido, peso_sinaptico, estado, asociaciones, creado_en FROM largo_plazo WHERE creado_en >= ? AND creado_en <= ?"
            params = [desde_ts, hasta_ts]
            if cat:
                cat_id = cerebro._resolver_categoria_id(cat)
                if cat_id:
                    sql += " AND categoria = ?"
                    params.append(cat_id)
            if autor:
                sql += " AND (concepto LIKE ? OR contenido LIKE ?)"
                params.extend([f"%{autor}%", f"%{autor}%"])
            sql += " ORDER BY creado_en DESC LIMIT ?"
            params.append(limite)
            cerebro.cursor.execute(sql, tuple(params))
            filas = cerebro.cursor.fetchall()
            total = len(filas)
            items = [
                {"concepto": r[0], "contenido": r[1], "peso_sinaptico": r[2],
                 "estado": r[3], "score_hibrido": min(1.0, r[2]),
                 "timestamp_creado": r[5],
                 "fecha_legible": datetime.fromtimestamp(r[5]).strftime("%Y-%m-%d %H:%M") if r[5] else None,
                 "asociaciones": _serializar_asociaciones(
                     r[4], asociados, asociaciones_max
                 )}
                for r in filas
            ]
            payload = {
                "total": total,
                "pagina_actual": 1,
                "paginas_totales": 1,
                "resultados": items,
                "modo": "cronologico",
            }
            if provisional_routes is not None and provisional_routes.automatic and local_stdio:
                provisional_routes.offer(cerebro.conn, payload, None, eligible=False)
            return json.dumps(payload, ensure_ascii=False)

        rafaga_list = [w.strip() for w in rafaga_palabras.split(",")] if rafaga_palabras else None

        # Parsear dimensiones via helper compartido (meta se descarta en búsqueda)
        dimensiones_dict, dimensiones_ids, dim_error, _ = _resolver_dimensiones(cerebro, dimensiones)
        if dim_error:
            return dim_error

        if forzar_rafaga and not rafaga_palabras:
            return json.dumps({
                "status": "error",
                "mensaje": "forzar_rafaga=True requiere rafaga_palabras. Pasa terminos separados por coma.",
            }, ensure_ascii=False)

        profundidad = "profundo" if deep else "activos"

        # Inicializar parafrasis_list (se usa en buscar_por_frase)
        parafrasis_list = None

        if parafrasis:
            parafrasis_list = [p.strip() for p in parafrasis.split(",") if p.strip()]

        # ── Auto-Expansión Semántica (Auto-Paráfrasis y Auto-Dimensiones por PMI) ──
        # Si el agente no proporcionó paráfrasis o dimensiones, el cerebro las deduce
        # automáticamente consultando la matriz de co-ocurrencia PMI y el grafo ontológico.
        #
        # APAGADAS POR DEFECTO (experimento 07, docs/Mi neurona en el sistema/
        # experimento_07_la_neurona_escucha): medidas por el camino real del agente,
        # con la fórmula a mano, DAÑAN el recall:
        #   - auto-paráfrasis: R@5 no-literal 85.05 -> 95.10 al quitarla (39 casos
        #     entran al top-5, 0 salen). Cada token PMI entra como frase OR al FTS
        #     e infla el pool con ruido;
        #   - auto-dimensiones: 10 ids arbitrarios de CUALQUIER nodo que coincida
        #     (DISTINCT ... LIMIT 10 sin orden) que además APAGAN el pseudo-relevance
        #     feedback del motor (dims de los 5 mejores FTS), que es mejor.
        # Además eran no deterministas: `list(set)[:10]` depende de PYTHONHASHSEED.
        # Reactivar: BIORAG_MCP_AUTO_PARAFRASIS=1 / BIORAG_MCP_AUTO_DIMS=1 (ahora
        # deterministas: las paráfrasis más fuertes; las dims más frecuentes).
        if query and not parafrasis_list and os.environ.get("BIORAG_MCP_AUTO_PARAFRASIS", "0") == "1":
            try:
                from core.pmi_semantico import pares_fuertes, _tokenizar
                from core.stemmer_es import stem
                q_toks = _tokenizar(query)
                auto_paras = {}
                for t in q_toks:
                    if len(t) >= 3:
                        st = stem(t)
                        fuertes = pares_fuertes(cerebro.cursor, st, top_n=5)
                        for tok_asoc, npmi in fuertes:
                            if npmi >= 0.35 and tok_asoc not in q_toks:
                                auto_paras[tok_asoc] = max(npmi, auto_paras.get(tok_asoc, 0.0))
                if auto_paras:
                    parafrasis_list = [t for t, _ in sorted(auto_paras.items(), key=lambda x: (-x[1], x[0]))[:10]]
            except Exception:
                pass

        if query and not dimensiones_ids and os.environ.get("BIORAG_MCP_AUTO_DIMS", "0") == "1":
            try:
                from core.pmi_semantico import _tokenizar
                from core.stemmer_es import stem
                q_stems = [stem(t) for t in _tokenizar(query) if len(t) >= 3]
                if q_stems:
                    fts_q = ' OR '.join(q_stems)
                    cerebro.cursor.execute(
                        "SELECT d.dimension_id FROM largo_plazo_dimensiones d "
                        "JOIN largo_plazo l ON l.concepto = d.concepto "
                        "WHERE l.rowid IN (SELECT rowid FROM largo_plazo_fts WHERE largo_plazo_fts MATCH ?) "
                        "GROUP BY d.dimension_id ORDER BY COUNT(*) DESC, d.dimension_id LIMIT 10",
                        (fts_q,)
                    )
                    auto_dims = [r[0] for r in cerebro.cursor.fetchall()]
                    if auto_dims:
                        dimensiones_ids = set(auto_dims)
            except Exception:
                pass

        # v13: parsear fechas ANTES de buscar (filtro temporal PRE-hoc)
        desde_ts = None
        hasta_ts = None
        if dias or desde or hasta:
            desde_ts, hasta_ts, fechas_error = _parsear_fechas(dias, desde, hasta)
            if fechas_error:
                return fechas_error

        # Búsqueda normal PRIMERO — necesario para inicializar el merge
        # Pool interno amplio (limite*3): buscar amplio, recortar al final.
        # Emula el comportamiento de un RAG vectorial que rankea todo el índice.
        # Si no hay query pero hay dimensiones, usar string vacío para que buscar_por_frase no falle
        limite_interno = limite * 3
        score_base_map = {}
        score_base_top = None
        score_bonus_map = {}
        if buscar_por_rol:
            # Parsear buscar_por_rol (formato: "sujeto:usuario,accion:corregir")
            sujeto = None
            accion = None
            objeto = None
            contexto = None
            for parte in buscar_por_rol.split(","):
                if ":" in parte:
                    k, v = parte.split(":", 1)
                    k = k.strip().lower()
                    v = v.strip()
                    if k == "sujeto":
                        sujeto = v
                    elif k in ("accion", "acción"):
                        accion = v
                    elif k == "objeto":
                        objeto = v
                    elif k == "contexto":
                        contexto = v
            resultados = cerebro.buscar_por_predicados(
                sujeto=sujeto, accion=accion, objeto=objeto, contexto=contexto, limite=limite_interno
            )
            total = len(resultados)
        else:
            frase_para_buscar = query if query else ""
            resultados, total = cerebro.buscar_por_frase(
                frase_para_buscar, profundidad=profundidad, pagina=pagina, limite=limite_interno,
                categoria=cat, preview_chars=preview_chars,
                context_window=0,
                dimensiones_dict=dimensiones_dict,
                dimensiones_ids=dimensiones_ids,
                parafrasis_list=parafrasis_list,
                desde_ts=desde_ts,
                hasta_ts=hasta_ts,
                modo_estricto=modo_estricto,
                usar_inferencia=usar_inferencia,
                ordenar_por=ordenar_por,
                sustantivos_clave_boost=sustantivos_clave_norm,
                convergencia_limite=limite,
            )
            score_base_map = getattr(cerebro, "last_score_base_map", {}) or {}
            score_base_top = getattr(cerebro, "last_score_base_top", None)
            score_bonus_map = getattr(cerebro, "last_score_bonus_map", {}) or {}
        score_top = resultados[0][4] if resultados else 0
        # El re-ranking modifica el orden y el score rank, pero no la señal
        # calibrada que decide si se invoca ráfaga: conserva el gate anterior.
        if score_base_top is not None:
            score_top = score_base_top

        # Guardar total real ANTES de que filtros/truncación lo sobreescriban.
        # total se usa para paginas_totales y el campo "total" del JSON.
        # Los filtros posteriores (límite, umbral, autor) reducen resultados
        # pero el total debe reflejar cuántos había realmente para paginación.
        _total_real = total
        # Calcular paginas_totales AHORA, antes de que filtros modifiquen 'total'
        _paginas_totales_real = math.ceil(_total_real / (limite if (limite and limite > 0) else 1))

        # Trazaabilidad: tracking de scores por capa
        score_parafrasis_best = 0.0
        resultados_rafaga = []

        # Calcular mejor score de paráfrasis desde origen_scores
        if parafrasis_list:
            _origen = getattr(cerebro, 'last_origen_scores', {})
            for r in resultados:
                origen_info = _origen.get(r[0], ("", 0.0))
                score_traza = score_base_map.get(r[0], r[4])
                if origen_info[0] == "parafrasis" and score_traza > score_parafrasis_best:
                    score_parafrasis_best = score_traza

        sinapsis_creadas = []
        rafaga_ejecutada = bool(rafaga_list and (
            forzar_rafaga or not resultados or score_top < THRESHOLD_RAFTAGA_MCP
        ))
        if rafaga_ejecutada:
            _warnings.append(
                "ℹ️ MODO RÁFAGA ACTIVADO: búsqueda multitérmino de contingencia. "
                f"Entraron {len(rafaga_list)} términos iniciales; más cobertura no implica más precisión."
            )
            # Ampliar ráfaga con palabras clave de la paráfrasis si existen
            if parafrasis:
                parafrasis_words = set()
                for p in parafrasis_list:
                    for w in re.findall(r'\w{3,}', p.lower()):
                        parafrasis_words.add(w)
                for w in parafrasis_words:
                    if w not in rafaga_list:
                        rafaga_list.append(w)
            resultados_rafaga, total_rafaga, sinapsis_creadas = cerebro.buscar_por_rafaga(
                query, rafaga_list, pagina=pagina, limite=limite_interno,
                dimensiones_ids=dimensiones_ids
            )
            # Combinar resultados: ráfaga + originales (sin duplicados)
            if resultados_rafaga:
                seen = {r[0] for r in resultados}
                for r in resultados_rafaga:
                    if r[0] not in seen:
                        resultados.append(r)
                        seen.add(r[0])
                total = total + total_rafaga

            # Re-ordenar por score híbrido y aplicar recorte estricto a limite
            resultados.sort(key=lambda r: r[4], reverse=True)
            resultados = resultados[:limite]

        # Filtro temporal safety net: cubre fallbacks no-FTS5 (LIKE, trigram, etc.)
        # v13: los timestamps ya fueron parseados arriba; el índice idx_creado_en acelera esto
        if (desde_ts is not None or hasta_ts is not None) and resultados:
            conceptos = [r[0] for r in resultados]
            placeholders = ",".join("?" * len(conceptos))
            cerebro.cursor.execute(
                f"SELECT concepto, creado_en FROM largo_plazo WHERE concepto IN ({placeholders})",
                conceptos,
            )
            creado_map = {row[0]: row[1] for row in cerebro.cursor.fetchall()}
            resultados = [
                r for r in resultados
                if (creado_map.get(r[0], 0) or 0) >= (desde_ts or 0)
                and (creado_map.get(r[0], 0) or 0) <= (hasta_ts or float('inf'))
            ]
            total = len(resultados)

        # Filtro por autor: buscar nombre del agente en contenido
        if autor and resultados:
            autor_lower = autor.lower()
            resultados = [
                r for r in resultados
                if autor_lower in (r[1] or "").lower() or autor_lower in (r[0] or "").lower()
            ]
            total = len(resultados)

        resultados = resultados[:limite]

        # Aplicar umbral (calibrado o cold start) sobre top-1.
        # POR QUÉ SOLO EL TOP-1: el umbral se calibra sobre el score del
        # primer resultado de consultas negativas. Aplicarlo a cada elemento
        # destruye R@5 (96%→73%) sin aportar garantía FP.
        # FLUJO: _debe_responder usa umbral conforme si existe, o
        # UMBRAL_COLD_START (0.65) si no hay calibración (cold start).
        if resultados:
            score_base_decision = score_base_map.get(resultados[0][0], resultados[0][4])
            if not cerebro._debe_responder(score_base_decision):
                resultados = []  # abstención: no hay evidencia suficiente
            total = len(resultados)

        # Auto-rescate: nodos en cuarentena que aparecieron en resultados → volver a activo
        for r in resultados:
            if len(r) > 3 and r[3] == 'cuarentena':
                cerebro.rescatar_de_cuarentena(r[0])
                _warnings.append(
                    f"🔄 Nodo '{r[0]}' rescatado de cuarentena (apareció en resultados con score {r[4]:.3f}). "
                    "Vuelve a estado activo."
                )

        # Auto-rescate reversible en el camino normal (fix v24.2):
        # el filtro l.estado='activo' de la búsqueda normal excluye la cuarentena
        # ANTES del loop anterior, así que ese rescate solo era alcanzable con
        # deep=True. Este chequeo liviano contra nodos en cuarentena corre
        # SIEMPRE, independiente del profundidad: si el nodo se re-referencia,
        # vuelve a activo en el uso normal del día a día.
        try:
            _frase_rescate = query if query else ""
            if _frase_rescate.strip():
                nodos_cuarentena = cerebro.buscar_en_cuarentena(_frase_rescate)
                for _conc, _cont, _peso, _bm25 in nodos_cuarentena:
                    if cerebro.rescatar_de_cuarentena(_conc):
                        _warnings.append(
                            f"🔄 Nodo '{_conc}' rescatado de cuarentena (re-referenciado en búsqueda normal). "
                            "Vuelve a estado activo."
                        )
        except Exception as _e_rescate:
            _warnings.append(f"⚠️ Chequeo de cuarentena omitido: {_e_rescate}")

        def correction_block(base):
            # Only stdio inherits local operator access. Do not bypass filters
            # that this supplemental path cannot independently reproduce.
            if not (local_stdio and usar_correcciones and pagina == 1):
                return {}
            from core.local_routes_cli import enabled, local_suggestions_with_status
            if not enabled():
                return {}
            trace = dict(estado='sin_coincidencia', aportadas=0)
            cortical_trace = dict(estado='consulta_no_elegible', aportadas=0)
            block = dict(sugerencias_confirmadas=[], sugerencias_corticales=[],
                         trazabilidad=dict(rutas_correccion=trace, cortical=cortical_trace))
            if not query or any(value is not None for value in (dias, desde, hasta, autor, contexto_vigencia)) or (
                dimensiones or buscar_por_rol or modo_estricto or deep or ordenar_por != 'relevancia'
            ):
                trace['estado'] = 'consulta_no_elegible'
                return block
            explicit = _sanitizar_string(contexto_ruta)
            route_context = explicit or ' '.join((sustantivos_clave_exactos if sustantivos_clave_norm else '', parafrasis or ''))
            suggestions, read_failed = local_suggestions_with_status(cerebro, query, route_context, base, cat)
            if read_failed:
                trace['estado'] = 'error_lectura'
            def preview(text):
                if completo or not preview_chars:
                    return text
                return text[:preview_chars] + ('...' if len(text) > preview_chars else '')

            if suggestions and route_shown is not None:
                try:
                    if not route_shown(suggestions):
                        raise ValueError('Route delivery is disabled')
                except (ValueError, OSError, sqlite3.Error):
                    suggestions = []
                    trace['estado'] = 'error_registro_entrega'
            if suggestions:
                trace.update(estado='con_sugerencias', aportadas=len(suggestions))
            block['sugerencias_confirmadas'] = [
                dict(concepto=item['target'], contenido=preview(item['content']), evidencia=[
                    dict(confirmacion=ev['confirmation'], palabras_consulta=ev['query_words'],
                         palabras_contexto=ev['context_words']) for ev in item['evidence']
                ]) for item in suggestions
            ]
            cortical_trace['estado'] = 'sin_indice'
            if cortical_cache is not None:
                excluded = {row[0] for row in base} | {item['target'] for item in suggestions}
                rows, work = cortical_cache.suggest(cerebro, query, route_context, excluded, cat)
                cortical_trace.update(work)
                block['sugerencias_corticales'] = [dict(item, contenido=preview(item['contenido'])) for item in rows]
            return block

        if latent_routes is not None and local_stdio and pagina == 1 and query:
            from core.local_routes_cli import enabled
            if enabled() and usar_correcciones:
                filtered = any(x is not None for x in (dias, desde, hasta, autor, contexto_vigencia)) or (
                    dimensiones or cat or deep or buscar_por_rol or modo_estricto or ordenar_por != 'relevancia'
                )
                try:
                    latent_routes.observe(os.environ.get('AGENT_NAME', 'stdio'), cerebro.conn, query,
                                          '' if filtered else (sustantivos_clave_exactos if sustantivos_clave_norm else ''),
                                          results=[row[0] for row in resultados[:5]])
                except (sqlite3.Error, TypeError):
                    pass

        def emit_routes(payload, shown):
            if route_emission is not None and local_stdio and usar_correcciones and pagina == 1:
                from core.local_routes_cli import enabled
                if enabled() and not (any(x is not None for x in (dias, desde, hasta, autor, contexto_vigencia))
                                      or dimensiones or cat or deep or buscar_por_rol or modo_estricto
                                      or ordenar_por != 'relevancia'):
                    from core.mcp_server.route_emission import add_emission
                    add_emission(payload, _warnings, route_emission, cerebro.conn, query or '',
                                 sustantivos_clave_exactos if sustantivos_clave_norm else '',
                                 shown, verdict_preview=verdict_preview, emit_warning=emit_route_warning,
                                 detection_only=detection_only)

        def provisional_block(payload):
            if provisional_routes is None:
                return
            eligible = bool(query and local_stdio and usar_correcciones and pagina == 1 and ordenar_por == 'relevancia'
                    and not (dimensiones or cat or deep or buscar_por_rol or modo_estricto)
                    and all(x is None for x in (dias, desde, hasta, autor, contexto_vigencia)))
            if eligible:
                provisional_routes.supplement(cerebro.conn, payload, query,
                                              preview_chars=None if completo else preview_chars,
                                              pregunta_original=pregunta_original)
            extra = {"parafrasis": [p.strip() for p in (parafrasis or "").split(",") if p.strip()]} if getattr(provisional_routes, "capture", None) else {}
            provisional_routes.offer(cerebro.conn, payload, query, eligible=eligible,
                                     nouns=sustantivos_clave_exactos if sustantivos_clave_norm else "",
                                     pregunta_original=pregunta_original, **extra)

        if not resultados:
            if query and str(query).strip():
                _warnings.append(_aviso_brecha("0 resultados", rafaga_ejecutada=rafaga_ejecutada))
            payload = {
                "total": 0,
                "resultados": [],
                "contingencia_contexto": True,
                "mensaje": "No se encontraron recuerdos en la corteza. Busca en tu historial de conversacion o contexto actual.",
                **correction_block(()),
            }
            provisional_block(payload)
            emit_routes(payload, [])
            resultado = json.dumps(payload, ensure_ascii=False)
            if _warnings:
                return "\n".join(_warnings) + "\n\n" + resultado
            return resultado

        # Expansión de contexto final post-truncamiento.
        # Contrato: (primarios, contexto). El contexto es contexto ADJUNTO,
        # nunca parte de la página: no afecta total/paginas_totales.
        contexto_expandido = []
        if context_window and context_window > 0 and resultados:
            resultados, contexto_expandido = cerebro.expandir_contexto_vecinos(
                resultados,
                depth=context_window,
                profundidad=profundidad,
                preview_chars=preview_chars
            )
            if score_base_map:
                try:
                    from core.memory.evidence_convergence import incorporar_delta_postprocesamiento
                    incorporar_delta_postprocesamiento(
                        resultados, score_base_map, score_bonus_map
                    )
                except Exception:
                    pass

        # ── CADUCIDAD TEMPORAL (staleness) ─────────────────────────
        # Marcar resultados viejos para que el agente no los entregue
        # como información vigente. Categorías protegidas (Principle,
        # Profile, Personal, Relation) no caducan.
        _CATEGORIAS_PROTEGIDAS = {"Principle", "Profile", "Personal", "Relation"}
        ahora = time.time()
        # Primarios + vecinos de context_window: todos llevan su fecha real.
        _edad_map, _cat_map = _leer_antiguedad_y_categoria(
            cerebro.cursor,
            [r[0] for r in resultados] + [r[0] for r in contexto_expandido],
        )
        if resultados:
            # Hard cutoff: excluir nodos más viejos que STALE_HARD_CUTOFF_DAYS
            # a menos que estén en categoría protegida
            if STALE_HARD_CUTOFF_DAYS > 0:
                resultados_filtrados = []
                for r in resultados:
                    edad_dias = (ahora - _edad_map.get(r[0], ahora)) / 86400 if _edad_map.get(r[0]) else 0
                    cat_protegida = _cat_map.get(r[0], "") in _CATEGORIAS_PROTEGIDAS
                    if edad_dias > STALE_HARD_CUTOFF_DAYS and not cat_protegida:
                        _warnings.append(f"🕰️ '{r[0]}' ({int(edad_dias)} días) supera cutoff de {STALE_HARD_CUTOFF_DAYS} días — excluido. Categoría protegida → mantener.")
                    else:
                        resultados_filtrados.append(r)
                _hard_cut = len(resultados) - len(resultados_filtrados)
                if _hard_cut > 0:
                    _warnings.append(
                        f"🕰️ Se excluyeron {_hard_cut} nodos por superar {STALE_HARD_CUTOFF_DAYS} días de antigüedad. "
                        "Si necesitás verlos, usá deep=True o reducí BIORAG_STALE_HARD_CUTOFF."
                    )
                resultados = resultados_filtrados

        competencia_contextual = None
        if contexto_vigencia is not None:
            if temporal_prototype:
                from core.contextual.perspective import apply as reorder
            else:
                from core.contextual.search import reorder
            resultados, competencia_contextual = reorder(cerebro.conn, resultados, contexto_vigencia)
            if temporal_prototype and competencia_contextual.get('status') in ('VIGENCIA_NO_RESUELTA', 'HISTORIA_NO_RESUELTA'):
                _warnings.append(competencia_contextual['status'] + ': resultados exploratorios; NO afirmar que Top-1 sea vigente o histórico. Revisar evidencia y contexto.')

        # Canal 2 — Asociaciones enriquecidas (grafo sináptico real, con fuerza de arista).
        # NO toca score_hibrido ni el ranking: es campo aparte, adjunto a cada resultado.
        # Si asociados=true, se consulta la tabla sinapsis con filtro de peso/tipo.
        _asoc_enriquecidas = {}
        if asociados and resultados:
            try:
                _asoc_enriquecidas = cerebro.obtener_asociaciones_enriquecidas(
                    [r[0] for r in resultados],
                    **_opciones_canal2(os.environ.get("BIORAG_CANAL2_MODO", "ancla_c3")),
                )
            except Exception as _exc_asoc:
                logger.warning("No se pudieron enriquecer asociaciones: %s", _exc_asoc)

        items = []
        for concepto, contenido, peso, estado, score, asociaciones in resultados:
            creado_ts = _edad_map.get(concepto, 0)
            edad_dias = (ahora - creado_ts) / 86400 if creado_ts else 0
            es_stale = edad_dias > STALE_DAYS and _cat_map.get(concepto, "") not in _CATEGORIAS_PROTEGIDAS
            score_base = score_base_map.get(concepto, score)
            items.append({
                "concepto": concepto,
                "contenido": contenido,
                "peso_sinaptico": peso,
                "estado": estado,
                "score_hibrido": score,
                "confianza_calibrada": _confianza_calibrada(cerebro, score_base),
                "nivel_certeza": _nivel_certeza(cerebro, score_base),
                "edad_dias": round(edad_dias, 1),
                "timestamp_creado": creado_ts,
                "fecha_legible": datetime.fromtimestamp(creado_ts).strftime("%Y-%m-%d %H:%M") if creado_ts else None,
                "stale": es_stale,
                "asociaciones": _serializar_asociaciones(
                    asociaciones, asociados, asociaciones_max
                ),
                "asociaciones_enriquecidas": _asoc_enriquecidas.get(concepto, [])
                    if asociados else [],
            })
            if concepto in score_base_map:
                items[-1]["score_hibrido_base"] = score_base
                items[-1]["bonus_convergencia_multicampo"] = score_bonus_map.get(concepto, 0.0)

        # Contexto expandido (adjunto): se expone cuando context_window > 0 o en página > 1.
        # Página 1 mantiene resultados primarios intactos; el contexto va en contexto_expandido.
        contexto_items = []
        if (pagina > 1 or context_window > 0) and contexto_expandido:
            for concepto, contenido, peso, estado, score, asociaciones in contexto_expandido:
                creado_ts = _edad_map.get(concepto, 0)
                edad_dias = (ahora - creado_ts) / 86400 if creado_ts else 0
                es_stale = edad_dias > STALE_DAYS and _cat_map.get(concepto, "") not in _CATEGORIAS_PROTEGIDAS
                score_base = score_base_map.get(concepto, score)
                contexto_items.append({
                    "concepto": concepto,
                    "contenido": contenido,
                    "peso_sinaptico": peso,
                    "estado": estado,
                    "score_hibrido": score,
                    "confianza_calibrada": _confianza_calibrada(cerebro, score_base),
                    "nivel_certeza": _nivel_certeza(cerebro, score_base),
                    "edad_dias": round(edad_dias, 1),
                    "timestamp_creado": creado_ts,
                    "fecha_legible": datetime.fromtimestamp(creado_ts).strftime("%Y-%m-%d %H:%M") if creado_ts else None,
                    "stale": es_stale,
                    "asociaciones": _serializar_asociaciones(
                        asociaciones, asociados, asociaciones_max
                    ),
                    "asociaciones_enriquecidas": _asoc_enriquecidas.get(concepto, [])
                        if asociados else [],
                })
                if concepto in score_base_map:
                    contexto_items[-1]["score_hibrido_base"] = score_base
                    contexto_items[-1]["bonus_convergencia_multicampo"] = score_bonus_map.get(concepto, 0.0)

        # Batch query: adjuntar dimensiones semánticas a cada resultado
        _items_con_dim = items + contexto_items
        if _items_con_dim:
            conceptos_dim = [item["concepto"] for item in _items_con_dim if item["concepto"]]
            if conceptos_dim:
                ph = ",".join("?" * len(conceptos_dim))
                try:
                    cerebro.cursor.execute(f"""
                            SELECT lpd.concepto, tn.nombre AS tipo, ds.name AS dim_name
                            FROM largo_plazo_dimensiones lpd
                            JOIN dimensiones_semanticas ds ON ds.id = lpd.dimension_id
                            JOIN tipos_dimension tn ON tn.id = ds.tipo_id
                            WHERE lpd.concepto IN ({ph})
                        """, conceptos_dim)
                    dim_map = {}
                    for concepto, tipo, dim_name in cerebro.cursor.fetchall():
                        if concepto not in dim_map:
                            dim_map[concepto] = {}
                        if tipo not in dim_map[concepto]:
                            dim_map[concepto][tipo] = []
                        dim_map[concepto][tipo].append(dim_name)
                    for item in _items_con_dim:
                        if item["concepto"] in dim_map:
                            item["dimensiones_semanticas"] = dim_map[item["concepto"]]
                except sqlite3.OperationalError:
                    pass

        # ── WARNING DE STALE ───────────────────────────────────────
        if items and any(item.get("stale") for item in items):
            stale_count = sum(1 for item in items if item.get("stale"))
            old_items = [item for item in items if item.get("stale")]
            old_names = ", ".join(item["concepto"] for item in old_items[:5])
            if len(old_items) > 5:
                old_names += f" (+{len(old_items) - 5} más)"
            _warnings.append(
                f"🕰️ {stale_count} resultado(s) marcado(s) como 'stale': {old_names}. "
                f"Tienen más de {STALE_DAYS} días de antigüedad. "
                "El campo 'edad_dias' indica la edad real. Considerá actualizar o verificar su vigencia."
            )

        # Restaurar total real para paginación (fue sobreescrito por filtros)
        total = _total_real
        limite_den = limite if (limite and limite > 0) else 1
        paginas_totales = _paginas_totales_real

        # Trazaabilidad: info de debugging por capa
        _last_todos = getattr(cerebro, 'last_todos', [])
        _last_origen = getattr(cerebro, 'last_origen_scores', {})
        trazabilidad = {
            "capa_literal": score_top if score_top else 0.0,
            "capa_parafrasis": round(score_parafrasis_best, 4),
            "capa_rafaga": len(resultados_rafaga) if resultados_rafaga else 0,
            "fallback_dimensional": len([r for r in _last_todos if _last_origen.get(r[1], ("",))[0] == "dimensional_fallback"]),
            "match_exacto": any(
                (query or "").lower().replace(" ", "_").replace("-", "_") == (r[0] or "").lower().replace(" ", "_").replace("-", "_")
                for r in resultados
            ),
            "total_candidatos_todos": len(_last_todos),
        }
        if dimensiones_dict:
            trazabilidad["dimensiones_solicitadas"] = {k: len(v) for k, v in dimensiones_dict.items()}

        corrections = correction_block((*resultados, *contexto_expandido))
        trazabilidad.update(corrections.pop("trazabilidad", {}))
        payload = {
            "total": total,
            "pagina_actual": pagina,
            "paginas_totales": paginas_totales,
            "resultados": items,
            "contexto_expandido": contexto_items,
            "sinapsis_creadas": [{"origen": o, "destino": d, "peso": p} for o, d, p in sinapsis_creadas] if sinapsis_creadas else [],
            "profundidad": profundidad,
            "trazabilidad": trazabilidad,
            **corrections,
            "advertencia_temporal": ordenar_por in ("recencia", "antiguedad"),
            **({"competencia_contextual": competencia_contextual} if contexto_vigencia is not None else {}),
        }

        resultado = json.dumps(payload, ensure_ascii=False)

        # Guardar params completos de la búsqueda en log_busquedas
        try:
            params_log = {
                "query": query,
                "parafrasis": parafrasis,
                "rafaga_palabras": rafaga_palabras,
                "forzar_rafaga": forzar_rafaga,
                "dimensiones": dimensiones,
                "deep": deep,
                "cat": cat,
                "dias": dias,
                "desde": desde,
                "hasta": hasta,
                "autor": autor,
                "modo_estricto": modo_estricto,
                "buscar_por_rol": buscar_por_rol,
                "usar_inferencia": usar_inferencia,
                "limite": limite,
                "asociados": asociados,
                "completo": completo,
                "context_window": context_window,
                "preview_chars": preview_chars,
            }
            cerebro.actualizar_log_busqueda(json.dumps(params_log, ensure_ascii=False))
        except Exception:
            pass

        _interceptar("recordar", query, cerebro)
        # WARNER para ordenar_por temporal (antes de prepend warnings)
        if ordenar_por in ("recencia", "antiguedad"):
            _warnings.append(
                f"⚠️ ORDEN POR FECHA ACTIVO (ordenar_por='{ordenar_por}'): "
                "estos resultados están ordenados por fecha de creación, NO por relevancia semántica. "
                "El orden cronológico NO implica que un resultado sea más importante que otro. "
                "Usá 'relevancia' (default) para recuperación estándar."
            )
        if query and str(query).strip() and (not items or score_top < THRESHOLD_RAFTAGA_MCP):
            detalle = "0 resultados" if not items else f"score_top={score_top:.2f} < {THRESHOLD_RAFTAGA_MCP}"
            _warnings.append(_aviso_brecha(detalle, rafaga_ejecutada=rafaga_ejecutada))
        emit_routes(payload, [item['concepto'] for item in items[:5]])
        provisional_block(payload)
        if 'candidatas_ruta' in payload or provisional_routes is not None:
            resultado = json.dumps(payload, ensure_ascii=False)
        # Prepend warnings como texto plano ANTES del JSON
        if _warnings:
            return "\n".join(_warnings) + "\n\n" + resultado
        return resultado
    finally:
        cerebro.cerrar_sistema()


SUSTANTIVOS_CLAVE_BUSQUEDA_DESCRIPTION = (
    "NÚCLEO TEMÁTICO DE LA INTENCIÓN — obligatorio cuando la consulta contiene texto.\n\n"
    "QUÉ DEBES HACER:\n"
    "Identifica de qué trata lo que el usuario intenta recordar y proporciona "
    "términos conceptuales concretos que representen esa intención. "
    "Utiliza la petición actual y el contexto conversacional disponible. "
    "Si las palabras del usuario ya expresan bien el concepto, puedes conservarlas; "
    "si hace falta, utiliza una denominación conceptual más precisa.\n\n"
    "CANTIDAD:\n"
    "Usa normalmente entre 2 y 4 conceptos centrales. No es un límite rígido: "
    "puedes proporcionar de 5 a 10 cuando cada término aporte información "
    "pertinente y distintiva. Un solo término es válido si representa "
    "suficientemente una intención centrada en un único concepto. "
    "No añadas términos para completar una cuota. "
    "El límite técnico es de 10 términos únicos después de normalizar.\n\n"
    "CRITERIO DE SELECCIÓN:\n"
    "Prioriza el tema principal, los objetos relevantes, el proceso o problema "
    "y el contexto que realmente distinguen la intención. "
    "No incluyas palabras incidentales, conectores, frases completas ni listas "
    "indiscriminadas de sinónimos. No confundas sustantivos_clave con paráfrasis: "
    "las paráfrasis representan otras formas de expresar la búsqueda; "
    "sustantivos_clave representa su núcleo temático.\n\n"
    "PROHIBICIÓN DE ADIVINAR EL OBJETIVO:\n"
    "No inventes los términos de un nodo que no has visto ni intentes predecir "
    "su nombre, identificador o etiqueta esperada. No utilices resultados "
    "candidatos ni información de evaluación para escoger los términos. "
    "La selección debe poder justificarse únicamente por la intención y el "
    "contexto disponible antes de efectuar la búsqueda.\n\n"
    "EJEMPLO:\n"
    "Pregunta: '¿Qué fotografías tomé durante aquella salida por la montaña en moto?'\n"
    "sustantivos_clave='motocicleta,montana,paisaje,fotografia'\n\n"
    "FORMATO Y REGLAS:\n"
    "Envía los términos separados por comas, sin frases ni explicaciones. "
    "Tras la normalización, cada término debe tener entre 2 y 15 caracteres "
    "(alfanuméricos y guion bajo). Máximo 10 términos únicos.\n"
    "Excepción: Opcional únicamente en consultas puramente cronológicas (dias/desde sin query) "
    "o exclusivamente dimensionales (dimensiones sin query)."
)


def register(mcp: Any, *, local_stdio: bool = False, cortical_cache=None, latent_routes=None, route_emission=None, verdict_preview=False, emit_route_warning=True, detection_only=False, route_shown=None, provisional_routes=None) -> None:
    @mcp.tool(
        name="recordar",
        description=(
            "Consulta recuerdos y compara su contenido; no uses un resultado parecido como prueba de vigencia. Para un hecho vigente, añade contexto_vigencia. La búsqueda puede crear enlaces automáticos; no la trates como una operación garantizada de solo lectura.\n\n"
            "Evocá recuerdos de la memoria. Busca por texto, conexiones, relevancia y asociaciones.\n\n"
            "Si un resultado o vecino encaja con una pista que tu hipótesis actual no explica, contrastalo con la pregunta original antes de repetir la búsqueda o responder.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "MENTALIDAD FUNDAMENTAL — leer antes de usar este tool\n"
            "═══════════════════════════════════════════════════════\n"
            "BioRAG es tu memoria externa — no piensa por vos.\n"
            "VOS sos quien piensa. BioRAG es la herramienta que te ayuda a recordar.\n\n"
            "Una base vectorial piensa por el agente: le das una query, calcula similitud\n"
            "de embeddings, y devuelve lo más cercano. El agente es pasivo.\n"
            "BioRAG invierte eso: VOS razonás primero, BioRAG busca después.\n\n"
            "Esto significa: cuando el humano te hace una pregunta con sus propias palabras,\n"
            "NO la mandés directo al motor. Primero DESCOMPONÉ la pregunta.\n\n"
            "───────────────────────────────────────────────────────\n"
            "PROTOCOLO DE DESCOMPOSICIÓN — 3 preguntas obligatorias\n"
            "───────────────────────────────────────────────────────\n"
            "Antes de escribir la query, respondé esto en tu razonamiento interno:\n\n"
            "  1. ¿QUÉ HACE? (acción)\n"
            "     ¿Qué acción, proceso o función describe el humano?\n"
            "     Traducí su descripción a verbos y sustantivos técnicos.\n\n"
            "  2. ¿EN QUÉ CONTEXTO? (dominio)\n"
            "     ¿En qué mundo vive este problema? ¿Qué tecnología, campo o situación?\n"
            "     Identificá el dominio aunque el humano no lo nombre.\n\n"
            "  3. ¿QUÉ PROPIEDAD RESUELVE? (cualidad)\n"
            "     ¿Qué cualidad o característica tiene la solución?\n"
            "     ¿Qué la hace única o identificable?\n\n"
            "Después de las 3 respuestas, RECIÉN armá la query y las paráfrasis\n"
            "usando las palabras que obtuviste — NO las del humano.\n\n"
            "───────────────────────────────────────────────────────\n"
            "EJEMPLO COMPLETO DEL PROTOCOLO EN ACCIÓN\n"
            "───────────────────────────────────────────────────────\n\n"
            "El humano pregunta:\n"
            "  '¿Qué librería resuelve el conflicto de persistencia en flujos\n"
            "   de recopilación masiva donde la interfaz destruye y recrea\n"
            "   constantemente sus secciones, impidiendo duplicados mediante\n"
            "   un validador aleatorio de instanciación inicial?'\n\n"
            "Si mandás eso directo → 0 resultados. Esas palabras no están en la memoria.\n\n"
            "Aplicando el protocolo:\n\n"
            "  1. ¿QUÉ HACE?\n"
            "     'destruye y recrea secciones' → ciclo montar/desmontar componentes\n"
            "     'impidiendo duplicados' → deduplicación de instancias\n"
            "     → Acción: persistencia de estado en componentes que se destruyen\n\n"
            "  2. ¿EN QUÉ CONTEXTO?\n"
            "     'librería', 'interfaz', 'secciones' → framework frontend\n"
            "     'flujos de recopilación masiva' → formularios complejos\n"
            "     → Dominio: formularios anidados en framework frontend\n\n"
            "  3. ¿QUÉ PROPIEDAD RESUELVE?\n"
            "     'validador aleatorio de instanciación inicial' → ID único al crear (UUID)\n"
            "     'impidiendo duplicados' → cada instancia es única e irrepetible\n"
            "     → Cualidad: instancia única mediante identificador aleatorio\n\n"
            "  Resultado de la descomposición → query y paráfrasis:\n"
            "    query: 'persistencia formularios componentes instancia unica'\n"
            "    parafrasis: 'librería estado formularios anidados montar desmontar,\n"
            "                 deduplicación instancias UUID componente angular,\n"
            "                 ciclo vida componente pierde estado al recrear'\n\n"
            "  Búsqueda con esos términos → resultado correcto en TOP 1.\n\n"
            "El humano no sabía el nombre técnico. Vos tradujiste su vocabulario\n"
            "al vocabulario del recuerdo. Eso es RECORDAR — no buscar keywords.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "ANTES DE BUSCAR — planificá en tu buffer de pensamiento:\n"
            "═══════════════════════════════════════════════════════\n"
            "1. QUÉ buscás y por qué\n"
            "2. QUÉ estrategia usás (búsqueda semántica, cronológica, por autor, multi-hop, o ráfaga)\n"
            "3. QUÉ parámetros configurás y por qué\n"
            "4. QUÉ hacés si no encontrás nada (ráfaga, deep=True, o preguntar al humano)\n\n"
            "Está prohibido llamar sin haber justificado la estrategia.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "GUÍA DE MODOS DE BÚSQUEDA (de menos a más cobertura):\n"
            "═══════════════════════════════════════════════════════\n"
            "│ Query sola                       │ Ruido ⭐    │ Recall Bajo   │ Nombre exacto o keyword precisa\n"
            "│ Query + dimensiones              │ Ruido ⭐    │ Recall Medio  │ Filtrar por propiedades ontológicas\n"
            "│ Query + paráfrasis               │ Ruido ⭐⭐  │ Recall Alto   │ Búsqueda semántica estándar\n"
            "│ Query + paráfrasis + dimensiones  │ Ruido ⭐⭐  │ Recall Máximo │ MODO RECOMENDADO (mejor balance)\n"
            "│ Ráfaga                            │ Ruido ⭐⭐⭐⭐│ Recall Amplio │ Rescate cuando PASO 1 falla\n"
            "│ Ráfaga + paráfrasis               │ Ruido ⭐⭐⭐⭐⭐│Recall Máximo│ Último recurso — filtrar en síntesis\n"
            "CLAVE: Las dimensiones REDUCEN ruido (son filtro, no amplificador).\n"
            "       Las paráfrasis AMPLÍAN cobertura (más candidatos, posible ruido).\n"
            "       La ráfaga es la red de rescate más amplia — evaluá resultados en síntesis.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "FLUJO — 2 PASOS. NO SALTEAR.\n"
            "═══════════════════════════════════════════════════════\n\n"
            "PASO 1 — Búsqueda Semántica:\n"
            "  SIEMPRE incluir parafrasis desde el primer intento.\n"
            "  dimensiones: INCLUIR cuando la query busca propiedades ontológicas\n"
            "    (emoción, entidad, acción, cualidad, coordenada, intención, dominio, cualia, epistemia, escala_abstraccion, centralidad_identitaria, textura_experiencial, modalidad).\n"
            "    OMITIR cuando busques por nombre exacto o keywords claras.\n"
            "  Generar paráfrasis con 5 niveles:\n"
            "    N1 (Sinónimos) N2 (Técnico/coloquial) N3 (Perspectiva opuesta)\n"
            "    N4 (Abstracto/concreto) N5 (Emoción/contexto)\n"
            "  REGLA: sustantivos del dominio, NUNCA adjetivos abstractos.\n"
            "  Si el contenido responde a la intención → SÍNTESIS, sin más saltos.\n"
            "  Antes de buscar más: si un candidato encaja con una parte importante de la intención y solo viste\n"
            "  un fragmento (también si lo recortaste vos), no lo descartes por lo que el fragmento no muestra.\n"
            "  Verificá primero el candidato más prometedor: ampliá el texto ya recibido si lo tenés; si no,\n"
            "  hacé una consulta dirigida por el nombre del nodo con completo=True y comprobá que sea el mismo.\n"
            "  Contá esa llamada dentro del tope si usás recordar. Un puntaje bajo no contradice el contenido.\n"
            "  Si el contenido responde, mostralo y esperá confirmación cuando corresponda. Si lo contradice,\n"
            "  retomá la búsqueda; si no pudiste verificarlo, marcálo como pendiente, no como descartado.\n"
            "  Si tras verificar no hay candidato pertinente, probá una reformulación dirigida: mantené un ancla y variá la palabra ambigua\n"
            "  con jerga del proyecto, siglas o inglés técnico en parafrasis. Si no basta → PASO 2\n\n"
            "PASO 2 — Ráfaga Asociativa (fallback):\n"
            "  Agregar rafaga_palabras='t1,t2,...t15' + forzar_rafaga=True\n"
            "  Generar términos con 5 niveles:\n"
            "    N1 (Literal) N2 (Técnico) N3 (Contexto) N4 (Problema) N5 (Emoción)\n"
            "  ERROR: forzar_rafaga=True SIN rafaga_palabras → error.\n"
            "  Si total >= 1 → ir a SÍNTESIS\n"
            "  Si no hay resultado pertinente, usá deep=True si sospechás que está dormido; incluye dormidos, no los reactiva.\n"
            "  Revisá los filtros antes de repetir; no relances una ráfaga idéntica.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "SÍNTESIS — después de cualquier PASO con total >= 1:\n"
            "═══════════════════════════════════════════════════════\n"
            "1. Listar TODOS los resultados: '1. [concepto] (score X.XX) — resumen'\n"
            "   PROHIBIDO omitir items. PROHIBIDO interpretar antes de listar.\n"
            "2. Excepción: top >= 0.85 y resto < 0.60 → mencionar top-1 como principal.\n"
            "3. DESPUÉS de listar todos: consolidar, detectar contradicciones, responder.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "PARÁMETROS CLAVE\n"
            "═══════════════════════════════════════════════════════\n"
            "- parafrasis: OBLIGATORIO. Reformulaciones separadas por coma.\n"
            "  Sin parafrasis = solo FTS5 crudo (pierde ~60% recall semántico).\n"
            "- dimensiones: Boost semántico por propiedades ontológicas.\n"
            "  ANTES de usar, llamá a listar_dimensiones para obtener nombres válidos.\n"
            "  Valores inexistentes = ERROR.\n"
            "  ¿Cuándo USAR? Cuando busques por propiedades:\n"
            "    - 'Qué tengo sobre X dominio' → dimensiones='{\"dominio\":[\"dominio_tecnico\"]}'\n"
            "    - 'Qué aprendí sobre Y' → dimensiones='{\"intencion\":[\"intencion_aprender\"]}'\n"
            "    - 'Qué me frustra' → dimensiones='{\"emocion\":[\"frustracion\"]}'\n"
            "    - 'Búsqueda sin palabras' (query abstracta) → dimensiones obligatoria\n"
            "  ¿Cuándo NO usar? Cuando busques por nombre exacto o keywords claras:\n"
            "    - recordar(query='error_http_500') → NO necesita dimensiones\n"
            "    - recordar(query='v13.4 dimensiones') → NO necesita dimensiones\n"
             "  Sin dimensiones = score solo por texto (funciona, pero sin boost semántico).\n"
             "  REGLA DEL UMBRAL (no es fallo, es diseño):\n"
             "    - Query con texto que ya dio resultados: las dimensiones SOLO suman boost.\n"
             "    - Query con texto SIN resultados (todo vacío): el fallback dimensional necesita\n"
             "      compartir ≥3 dimensiones con la query para traer nodos. Con 1-2 dimensiones\n"
             "      no aparece nada → NO significa que el nodo no exista.\n"
             "    - Query vacía + dimensiones: el umbral baja a 1. Basta UNA dimensión compartida\n"
             "      para recuperar nodos por propiedad ontológica (búsqueda sin palabras).\n"
             "    - Si querés buscar SOLO por dimensión: dejá query vacía o usá un término\n"
             "      que no matchee, y el motor filtra por ontología.\n"
             "- cat: filtrar por categoría (opcional). Sin filtro = todas.\n"
            "- context_window: 1-2 para incluir vecinos sinápticos.\n"
            "- deep: True para incluir nodos dormidos.\n"
            "- asociados: True para ver las conexiones de cada resultado.\n"
            "  SIEMPRE usar asociados=True cuando buscas nodos relacionados.\n"
            "  Sin asociados, solo ves el nodo pero no sus vínculos.\n\n"
            "  ❌ Mal: recordar(query='cv') — ves nodos sueltos, no sus conexiones\n"
            "  ✅ Bien: recordar(query='cv', asociados=True) — ves nodos + sus vínculos\n\n"
            "═══════════════════════════════════════════════════════\n"
            "MEMORIA COMPARTIDA — BUSCAR TUS PROPIOS RECUERDOS\n"
            "═══════════════════════════════════════════════════════\n"
            "BioRAG es una memoria compartida entre múltiples agentes.\n"
            "Para buscar lo que TÚ aprendiste:\n"
            "  1. Tu nombre de agente en el query: query='agente_1 lesson'\n"
            "  2. Tu categoría: cat='Lesson'\n"
            "  3. Tus dimensiones: dimensiones='{\"emocion\":[\"afecto\"],\"entidad\":[\"identidad_artificial\"]}'\n"
            "Sin filtro de autor, los resultados mezclan todos los agentes.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "FILTROS TEMPORALES — SOLO SI LA INTENCIÓN LOS JUSTIFICA\n"
            "═══════════════════════════════════════════════════════\n"
            "dias=N cuenta N × 24 horas hacia atrás; dias=1 no significa ‘hoy’ de calendario.\n"
            "Para ‘ayer’ o una fecha concreta, usá desde y hasta con la misma fecha; para un período, sus límites.\n"
            "Sin fecha fiable o si puede ser antiguo, omití dias/desde/hasta. Si asumiste una ventana y no funcionó,\n"
            "quitá el filtro; si el usuario sí lo exigió, no lo cambies en silencio. Ni deep ni ráfaga anulan la fecha.\n"
            "Podés omitir query si solo querés recuerdos de un período.\n\n"
            "- autor='agente_1' → solo recuerdos de ese agente\n\n"
            "═══════════════════════════════════════════════════════\n"
            "CAMPO FECHA_LEGIBLE EN CADA RESULTADO\n"
            "═══════════════════════════════════════════════════════\n"
            "Cada resultado incluye 'fecha_legible' (ej: '2026-08-10 14:32') y 'timestamp_creado'.\n"
            "Esto permite razonar sobre CUÁNDO pasó algo sin necesidad de filtros temporales.\n"
            "Usar cuando el usuario pregunte por fechas, antigüedad, o para desambiguar.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "CAMPO ASOCIACIONES — QUÉ ES Y CUÁNDO PEDIR MÁS\n"
            "═══════════════════════════════════════════════════════\n"
            "Cada resultado trae DOS campos de asociaciones (si asociados=True):\n"
            "- asociaciones_enriquecidas: hasta 5 vecinos ordenados por el canal 2 (C3 por defecto, histórico configurable), con fuerza_arista, tipo_sinapsis,\n"
            "  peso_vecino y resumen. Es la navegación semántica: lo que importa para explorar.\n"
            "- asociaciones: objeto {total, items, truncada}. total es SIEMPRE el conteo real\n"
            "  de conexiones del nodo (la información nunca se pierde); items son los nombres\n"
            "  acotados a asociaciones_max (default 12); truncada=True indica que hay más.\n\n"
            "El campo plano NO está ordenado por peso (es el orden del cache CSV) — sirve como\n"
            "MAPA de vecindad, no como ranking. Para el ranking usá asociaciones_enriquecidas.\n\n"
            "CUÁNDO PEDIR LA LISTA COMPLETA: si asociaciones.truncada=True y necesitás ver todo\n"
            "el grafo de UN nodo, hacé consulta dirigida con asociaciones_max=0:\n"
            "  ✅ recordar(query='procedimiento restaurar respaldo', sustantivos_clave='respaldo', asociados=True, asociaciones_max=0)\n"
            "NO dejes asociaciones_max alto en búsquedas generales: hubs con 130-167 conexiones\n"
            "inflarían el JSON y el cliente MCP trunca el output (leer el archivo consume tokens).\n\n"
            + _GUIA_LECTURA_ASOCIACIONES
            + "═══════════════════════════════════════════════════════\n"
            "ORDENAR POR FECHA — ordenar_por\n"
            "═══════════════════════════════════════════════════════\n"
            "ordenar_por controla el ORDEN de los resultados post-scoring.\n"
            "• 'relevancia' (default): orden por score híbrido. SIEMPRE usar este por defecto.\n"
            "• 'recencia': creado_en DESC — más recientes primero.\n"
            "• 'antiguedad': creado_en ASC — más antiguos primero.\n\n"
            "CUÁNDO USAR 'recencia' o 'antiguedad':\n"
            "  ✅ '¿Cuál fue lo último que me dijiste sobre X?'\n"
            "  ✅ '¿Qué fue lo último que hice?'\n"
            "  ✅ '¿Hace cuánto fue esto?'\n"
            "  ✅ Desambiguar entre varios resultados similares por antigüedad\n\n"
            "CUÁNDO NO USAR:\n"
            "  ❌ '¿Qué sé sobre X?' → usar 'relevancia' (default)\n"
            "  ❌ '¿Qué me frustra?' → usar 'relevancia'\n"
            "  ❌ Para determinar qué es 'más importante' → NO es intención temporal\n\n"
            "⚠️ WARNER: ordenar_por NO reemplaza relevancia — reordena el conjunto YA FILTRADO.\n"
            "  La paginación (pág 2, 3, etc.) sigue el mismo orden cronológico.\n\n"
            "═══════════════════════════════════════════════════════\n"
            "ORÁCULO: ÚLTIMO RECURSO, NO PRIMERO\n"
            "═══════════════════════════════════════════════════════\n"
            "PRIMERO busca en BioRAG local con biorag_recordar.\n"
            "Si no encontrás, ENTONCES andá al Oráculo.\n"
            "Ir al Oráculo primero es gastar tokens innecesariamente.\n\n"
            "  ❌ Mal: biorag_oraculo_inicio() primero, luego buscar\n"
            "  ✅ Bien: biorag_recordar() primero, si no encontrás → oráculo\n\n"
            "═══════════════════════════════════════════════════════\n"
            "HIGIENE — FALSOS POSITIVOS SINÁPTICOS\n"
            "═══════════════════════════════════════════════════════\n"
            "NUNCA desvincules un nodo solo porque tiene score bajo — un nodo con score 0.15\n"
            "puede ser un hub legítimo de identidad recuperado por propagación válida.\n"
        ),
    )
    def biorag_recordar(
        query: Annotated[Optional[str], Field(
            description=(
                "Texto o frase a evocar de la memoria. "
                "Usar sustantivos concretos del dominio (ej: 'error http timeout', 'patron singleton').\n\n"
                "CRÍTICO: Extraé de la consulta del usuario el concepto o intención técnica concreta que buscás. "
                "NUNCA uses preguntas humanas, títulos largos o frases conversacionales completas "
                "como 'análisis comparativo BioRAG vs Obsidian memoria agentes grafos tokens eficiencia', "
                "ya que esto saturará el motor de búsqueda y causará falsos positivos o fallos. "
                "BioRAG es un motor, no un chat directo; busca por términos concretos.\n\n"
                "Si se omite, trae los últimos recuerdos ordenados por_created (log cronológico). "
                "Combinable con dias/desde/hasta/autor para filtrar por tiempo y agente.\n\n"
                "OPCIONAL con fechas: Podés omitir query y usar solo dias/desde/hasta.\n"
                "  Ejemplo: recordar(dias=1) → últimas 24 horas\n"
                "  Ejemplo: recordar(desde='2026-07-01', hasta='2026-07-05') → todo lo de esa semana"
            )
        )] = None,
        dimensiones: Annotated[Any, Field(
            description=(
                "Dimensiones Semánticas-> Pregunta que responde -> ¿QUÉ NATURALEZA tiene este recuerdo? -> Metáfora -> El sentimiento o la categoría ontológica (un momento de tensión, una regla que aprendí, una herramienta).\n\n"
                "Coordenadas semánticas para búsqueda ontológica.\n\n"
                "QUÉ SON LAS DIMENSIONES:\n"
                "Las dimensiones son coordenadas en un espacio de significado. Cada nodo en BioRAG "
                "tiene una posición en 13 ejes que clasifican QUÉ ES ese conocimiento, no qué palabras tiene. "
                "Dos nodos sobre temas completamente distintos (un bug de CSS y un error de API) pueden estar "
                "'cerca' dimensionalmente si comparten emocion=frustracion, dominio=dominio_tecnico, "
                "escala_abstraccion=instancia. Las dimensiones permiten encontrar nodos por su NATURALEZA, "
                "no por su vocabulario.\n\n"
                "POR QUÉ IMPORTAN:\n"
                "Sin dimensiones, solo buscás por palabras (BM25/FTS5). Con dimensiones, podés hacer preguntas "
                "que son IMPOSIBLES con texto: '¿Qué principios técnicos tengo?', '¿Qué sé que es hipótesis?', "
                "'¿Qué me define como identidad?'. Estas preguntas no tienen keywords — son sobre la naturaleza "
                "del conocimiento. Si al guardar se clasificaron bien las dimensiones, al buscar las encontrás. "
                "Si se clasificaron mal o incompletas, se pierden para siempre en búsquedas ontológicas.\n\n"
                "LOS 13 EJES DISPONIBLES PARA BÚSQUEDA:\n"
                "1. emocion → afecto, alegria, frustracion, tristeza, preocupacion, confusion, sorpresa, miedo, alivio, apatia, culpa, satisfaccion\n"
                "2. entidad → identidad_individual, identidad_social_legal, identidad_organizacional, identidad_digital, identidad_artificial, identidad_fisica_hardware, identidad_natural, identidad_concepto, identidad_institucion, identidad_evento, identidad_vinculo\n"
                "3. accion → accion_fisica, accion_transformacion_material, accion_persistencia_computacion, accion_rutina_automatica, accion_comunicacion, accion_interaccion_social, accion_cognitiva, accion_estado_ser, accion_evaluar, accion_observar, accion_fallar\n"
                "4. cualidad → cualidad_dimension_fisica, cualidad_estado_condicion, cualidad_valoracion, cualidad_sensorial, cualidad_material_composicion, cualidad_temporal_duracion, cualidad_relacional_comparativa, cualidad_abstracta_conceptual, cualidad_economica, cualidad_urgente, cualidad_autentica\n"
                "5. coordenada → coordenada_cronologia_absoluta, coordenada_anclaje_deictico, coordenada_secuencia_relativa, coordenada_ciclo_periodico, coordenada_inclusion_topologica, coordenada_distancia_proximal, coordenada_vector_direccional, coordenada_trayectoria_limite, coordenada_etapa, coordenada_hito\n"
                "6. intencion → intencion_aprender, intencion_decidir, intencion_reflexionar, intencion_resolver, intencion_solucionar, intencion_documentar, intencion_desahogar, intencion_registrar\n"
                "7. dominio → dominio_tecnico, dominio_personal, dominio_profesional, dominio_academico, dominio_salud, dominio_finanzas, dominio_ambiental, dominio_social, dominio_creativo, dominio_espiritual\n"
                "8. cualia → formal_categoria, constitutiva_composicion, agentiva_origen, telica_funcion\n"
                "9. epistemia → directa_experiencial, verificada, inferida, reportada_externa, hipotetica, obsoleta\n"
                "10. escala_abstraccion → instancia, patron, principio, ley_modelo, metafora\n"
                "11. centralidad_identitaria → nucleo_identitario, relevante_personal, relevante_contextual, informacion_externa, impersonal\n"
                "12. textura_experiencial → flujo, tension, desorientacion, rutina, presencia_plena\n"
                "13. modalidad → obligacion, prohibicion, permiso, capacidad\n\n"
                "3 MODOS DE USO:\n"
                "• query + dimensiones: El texto busca por palabras, las dimensiones dan boost a nodos que comparten coordenadas. Mejor precisión.\n"
                "  Ej: recordar(query='error servidor', dimensiones='{\"emocion\":[\"frustracion\"],\"dominio\":[\"dominio_tecnico\"]}')\n"
                "• solo query (sin dimensiones): Búsqueda solo por texto/BM25/sinapsis. Funciona bien para keywords claras o nombres exactos.\n"
                "  Ej: recordar(query='biorag_v14_estado')\n"
                "• solo dimensiones (sin query o query vacía): Búsqueda puramente ontológica — encuentra nodos por lo que SON, no por sus palabras. Umbral bajo (1 dimensión basta).\n"
                "  Ej: recordar(dimensiones='{\"escala_abstraccion\":[\"principio\"],\"dominio\":[\"dominio_tecnico\"]}') → todos los principios técnicos\n"
                "  Ej: recordar(dimensiones='{\"epistemia\":[\"epistemia_hipotesis\"]}') → todas las hipótesis\n"
                "  Ej: recordar(dimensiones='{\"centralidad_identitaria\":[\"nucleo_identitario\"]}') → lo que define la identidad\n"
                "  Ej: recordar(dimensiones='{\"modalidad\":[\"obligacion\"]}') → todas las reglas obligatorias\n\n"
                "FORMATO — STRING JSON con comillas dobles:\n"
                '{\"emocion\":[\"frustracion\"],\"dominio\":[\"dominio_tecnico\"]}'
            )
        )] = None,
        deep: Annotated[bool, Field(
            description=(
                "True = buscá también en nodos dormidos. False (default) = solo nodos activos. Usá True cuando la búsqueda normal no encuentra lo que esperabas."
            )
        )] = False,
        cat: Annotated[Optional[str], Field(
            description=(
                "Filtrá por una categoría (una a la vez). Mejor omitir — si la categoría está mal, perdés resultados. Solo filtrá si estás 100% seguro. Sin filtro = busca en todas."
            )
        )] = None,
        completo: Annotated[bool, Field(
            description=(
                "Si True, devuelve el contenido completo de cada resultado sin truncar "
                "(ignora preview_chars). Usar solo cuando se necesita el texto íntegro — "
                "puede generar respuestas muy largas."
            )
        )] = False,
        asociados: Annotated[bool, Field(
            description=(
                "Si True, incluye en cada resultado la lista de conceptos sinápticos asociados. "
                "Útil para explorar la red de memoria y encontrar conceptos relacionados."
            )
        )] = True,
        asociaciones_max: Annotated[Optional[int], Field(
            description=(
                "Límite de nombres planos de asociaciones visibles por nodo. "
                "El campo `asociaciones` se devuelve como objeto {total, items, truncada}: "
                "total es SIEMPRE el conteo real de conexiones del nodo (la información no se pierde); "
                "items es la lista acotada a este valor; truncada indica si hay más. "
                "Default: 12 (configurable via BIORAG_MAX_ASOCIACIONES_FLAT). "
                "Usá 0 para traer la lista completa del nodo que te interesa — consulta dirigida, "
                "ej: recordar(query='procedimiento restaurar respaldo', sustantivos_clave='respaldo', asociados=True, asociaciones_max=0). "
                "Un default alto infla el JSON (hubs con 130-167 conexiones) y el cliente MCP trunca el output."
            ),
            ge=0,
        )] = None,
        limite: Annotated[Optional[int], Field(
            description=(
                f"Máximo de resultados a devolver. "
                f"Default: {LIMITE_MCP} (configurable via BIORAG_LIMITE_MCP). "
                "Reducir para respuestas más compactas, aumentar para exploración exhaustiva."
            )
        )] = None,
        preview_chars: Annotated[Optional[int], Field(
            description=(
                "Caracteres de contenido a devolver por resultado. "
                "Default: 1500 (o 0 si completo=True). "
                "Reducir a 500-800 para respuestas compactas."
            )
        )] = None,
        context_window: Annotated[int, Field(
            description=(
                "Vecinos sinápticos a incluir alrededor de cada resultado (0=ninguno, 1=vecinos directos, 2=vecinos de vecinos). "
                "Aumenta recall semántico a costa de más tokens. Default: 0."
            ),
            ge=0,
            le=2,
        )] = 0,
        forzar_rafaga: Annotated[bool, Field(
            description=(
                "Ejecución explícita e inmediata del modo Ráfaga. Si es True, bypassea los filtros semánticos "
                "iniciales y ejecuta la ráfaga de forma deliberada sobre los 10-15 términos de `rafaga_palabras`.\n\n"
                "DOS MODALIDADES DE USO:\n"
                "1. Explicita (forzar_rafaga=True + rafaga_palabras='t1,t2...'): Para exploración intencional en abanico amplio "
                "o cuando sabes de antemano que la búsqueda requiere rescatar recuerdos con vocabulario disperso.\n"
                "2. Automática / Fallback (forzar_rafaga=False + rafaga_palabras='t1,t2...'): Si incluyes `rafaga_palabras` "
                "sin forzar_rafaga, BioRAG intenta la búsqueda normal primero; si devuelve 0 resultados o score_top < 0.5, "
                "el motor activa la ráfaga automáticamente como red de seguridad."
            )
        )] = False,
        rafaga_palabras: Annotated[Optional[str], Field(
            description=(
                "Términos de ráfaga separados por coma, sin espacios extra (ej: 'error,fallo,excepción,bug,traza,timeout,conexión').\n"
                "Usar 10-15 términos construidos en 5 niveles: (1) Literal, (2) Técnico, (3) Contexto, (4) Problema, (5) Emoción/Prioridad.\n"
                "Obligatorio si `forzar_rafaga=True`. Si se envía con `forzar_rafaga=False`, actúa como red de seguridad automática si el score inicial es < 0.5."
            )
        )] = None,
        pagina: Annotated[int, Field(
            description=(
                "Página de resultados (base 1). "
                "Usar junto con 'limite' para paginar resultados extensos. "
                "Ver campo 'paginas_totales' en la respuesta para saber cuántas hay."
            ),
            ge=1,
        )] = 1,
        parafrasis: Annotated[Optional[str], Field(
            description=(
                "Reformulaciones del query separadas por coma "
                "(ej: 'fallo de red,error de conexión,timeout HTTP'). "
                "(ej: 'el gato se sentó, el felino descansó, el minino reposó'). "
                "Usar en PASO 2 y PASO 4 del flujo. "
                "NUNCA pasar string vacío — omitir el parámetro si no hay variantes. "
                "Cada variante recibe un factor de penalización ×0.95 sobre el score."
            )
        )] = None,
        dias: Annotated[Optional[int], Field(
            description=(
                "Filtrar por últimos N días. Solo incluye recuerdos consolidados "
                "desde hace N días (basado en creado_en). "
                "Ventana móvil de N × 24 horas, no días de calendario. Omitir si no hay un plazo fiable. "
                "Alternativa a 'desde'. No combinar ambos."
            )
        )] = None,
        desde: Annotated[Optional[str], Field(
            description=(
                "Fecha de inicio en formato YYYY-MM-DD (ej: '2026-06-20'). "
                "Solo incluye recuerdos consolidados desde esa fecha. "
                "Alternativa a 'dias'. No combinar ambos."
            )
        )] = None,
        hasta: Annotated[Optional[str], Field(
            description=(
                "Fecha de fin en formato YYYY-MM-DD (ej: '2026-07-04'). "
                "Solo incluye recuerdos consolidados hasta esa fecha. "
                "Combinable con 'desde' para rangos."
            )
        )] = None,
        autor: Annotated[Optional[str], Field(
            description=(
                "Filtrar por nombre del agente que creó el recuerdo (ej: 'agente_1'). "
                "Busca el nombre en concepto y contenido. "
                "Útil en memoria compartida para aislar recuerdos propios."
            )
        )] = None,
        modo_estricto: Annotated[bool, Field(
            description=(
                "Si True, exige que TODAS las palabras de la búsqueda estén presentes "
                "en el resultado (búsqueda AND estricta). Default False = con al menos "
                "una palabra coincidiendo ya puede aparecer en resultados (OR, más "
                "recall). Usar True cuando se necesita precisión exacta y se sabe que "
                "todas las palabras deben estar juntas; usar False (default) para "
                "búsquedas exploratorias. "
                "Activar también cuando una búsqueda normal (modo_estricto=False) ya trajo "
                "resultados pero con mucho ruido — score bajo y poca relación con lo buscado. "
                "No activar por defecto en la primera búsqueda: es exigente con la forma exacta "
                "de las palabras (p. ej. 'implementación' y 'implementamos' no matchean igual), "
                "así que puede tapar resultados válidos si se usa de entrada."                
            )
        )] = False,
        buscar_por_rol: Annotated[Optional[str], Field(
            description=(
                "Búsqueda por roles semánticos SRL (v16.0).\n"
                "Formato: 'sujeto:valor,accion:valor,objeto:valor,contexto:valor'\n\n"
                "CUÁNDO USARLO: Cuando la consulta pregunte por autoría, causas o acciones específicas "
                "(ej: '¿Qué reglas creó el usuario?' → buscar_por_rol='sujeto:usuario,accion:creo' | "
                "'¿Qué decisiones tomó el agente?' → buscar_por_rol='sujeto:agente_1,accion:decidio').\n"
                "CUÁNDO OMITIRLO: En búsquedas conceptuales o de código puro (dejar None).\n\n"
                "Ejemplos: 'sujeto:usuario', 'sujeto:agente_1,accion:establecio', 'objeto:no_monolith'."
            )
        )] = None,
        usar_inferencia: Annotated[bool, Field(
            description="Si True, utiliza inferencia transitiva sobre sinapsis latentes para aumentar recall semántico."
        )] = True,
        ordenar_por: Annotated[str, Field(
            description=(
                "Orden de los resultados después del scoring.\n"
                "• 'relevancia' (default): orden por score híbrido. Comportamiento estándar.\n"
                "• 'recencia': creado_en DESC — más recientes primero. Para 'qué fue lo último', 'cuál fue el último X'.\n"
                "• 'antiguedad': creado_en ASC — más antiguos primero.\n\n"
                "⚠️ SOLO PARA INTENCIÓN TEMPORAL: usar cuando se pregunte por 'lo último', 'lo más reciente', "
                "o para desambiguar entre respuestas similares por antigüedad. "
                "NO sirve para saber si algo es 'más importante' o 'más relevante' — para eso usá 'relevancia'.\n"
                "El orden se aplica DESPUÉS del scoring, sobre el conjunto ya filtrado por relevancia. "
                "Las páginas 2, 3, etc. siguen el mismo ordens cronológico."
            )
        )] = "relevancia",
        sustantivos_clave: Annotated[Optional[str], Field(
            description=SUSTANTIVOS_CLAVE_BUSQUEDA_DESCRIPTION
        )] = None,
        contexto_vigencia: Annotated[Optional[dict], Field(
            description=(PERSPECTIVE_DESCRIPTION if os.environ.get('BIORAG_TEMPORAL_PROTOTYPE', '0') == '1' else _PERSPECTIVE_DISABLED_DESCRIPTION)
        )] = None,
        usar_correcciones: Annotated[bool, Field(description=CORRECTION_ROUTE_DESCRIPTION)] = True,
        contexto_ruta: Annotated[Optional[str], Field(description=CORRECTION_CONTEXT_DESCRIPTION)] = None,
        pregunta_original: Annotated[Optional[str], Field(description=(
            "Para rutas locales, copia literal de la pregunta de recuerdo del usuario antes de buscar. "
            "No reformules ni incluyas otros mensajes. No interviene en el ranking normal. "
            "Solo se guarda como clave de ruta si el usuario confirma la recuperación."
        ))] = None,
    ) -> str:
        return _recordar_impl(
            query, deep, cat, completo, asociados, limite, preview_chars,
            context_window, forzar_rafaga, rafaga_palabras, pagina, parafrasis,
            dimensiones, dias, desde, hasta, autor, modo_estricto,
            buscar_por_rol=buscar_por_rol, usar_inferencia=usar_inferencia,
            ordenar_por=ordenar_por, sustantivos_clave=sustantivos_clave,
            contexto_vigencia=contexto_vigencia, usar_correcciones=usar_correcciones,
            pregunta_original=pregunta_original, contexto_ruta=contexto_ruta, local_stdio=local_stdio, cortical_cache=cortical_cache, latent_routes=latent_routes,
            route_emission=route_emission, verdict_preview=verdict_preview, emit_route_warning=emit_route_warning,
            detection_only=detection_only, route_shown=route_shown, provisional_routes=provisional_routes,
        )

    @mcp.tool(
        name="buscar",
        description=(
            "Compatibilidad: usa recordar para búsquedas nuevas. Comparte el motor, no toda la interfaz. "
            "Para filtrar por fecha o autor u ordenar resultados, usa recordar. En búsqueda textual, aporta sustantivos_clave. La búsqueda puede crear enlaces automáticos.\n\n"
            "Parámetros: query (str), sustantivos_clave (str), dimensiones (str JSON), deep (bool), cat (str), completo (bool), asociados (bool), "
            "limite (int), preview_chars (int), context_window (int 0-2), "
            "forzar_rafaga (bool), rafaga_palabras (str), pagina (int), parafrasis (str).\n\n"
            "Retorna: {total, pagina_actual, paginas_totales, resultados[], sinapsis_creadas[], profundidad}"
            "\n\n" + _GUIA_LECTURA_ASOCIACIONES
        ),
    )
    def biorag_buscar(
        query: Annotated[str, Field(
            description=(
                "Texto o frase a buscar en la memoria. "
                "Usar sustantivos concretos del dominio.\n\n"
                "CRÍTICO: Extraé de la consulta del usuario el concepto o intención técnica concreta que buscás. "
                "NUNCA uses preguntas humanas, títulos largos o frases conversacionales completas "
                "como 'análisis comparativo BioRAG vs Obsidian memoria agentes grafos tokens eficiencia', "
                "ya que esto saturará el motor de búsqueda y causará falsos positivos o fallos. "
                "BioRAG es un motor, no un chat directo; busca por términos concretos."
            )
        )],
        sustantivos_clave: Annotated[Optional[str], Field(
            description=SUSTANTIVOS_CLAVE_BUSQUEDA_DESCRIPTION
        )] = None,
        contexto_vigencia: Annotated[Optional[dict], Field(
            description=(PERSPECTIVE_DESCRIPTION if os.environ.get('BIORAG_TEMPORAL_PROTOTYPE', '0') == '1' else _PERSPECTIVE_DISABLED_DESCRIPTION)
        )] = None,
        dimensiones: Annotated[Any, Field(
            description=(
                "Dimensiones Semánticas-> Pregunta que responde -> ¿QUÉ NATURALEZA tiene este recuerdo? -> Metáfora -> El sentimiento o la categoría ontológica (un momento de tensión, una regla que aprendí, una herramienta).\n\n"
                "PROTOCOLO DIMENSIONES:\n\n"
                "Clasificación semántica del contexto de búsqueda. Valor: STRING JSON con comillas dobles.\n\n"
                "MANDATORY: Llamá `listar_dimensiones` ANTES de buscar para obtener\n"
                "los nombres exactos de ejes y valores disponibles.\n\n"
                "FORMATO OBLIGATORIO — STRING JSON, no dict Python:\n"
                "dimensiones: '{\"emocion\":[\"preocupacion\"],"
                "\"entidad\":[\"identidad_artificial\"]}'\n\n"
                "  - Los nombres VIENEN de listar_dimensiones (no inventar)\n"
                "  - Valores inexistentes → ERROR, NO se ejecuta la búsqueda\n\n"
                "Aumenta score de conceptos con dimensiones compartidas (coseno binario)."
            )
        )] = None,
        deep: Annotated[bool, Field(description="Si True, incluye nodos dormidos en la búsqueda.")] = False,
        cat: Annotated[Optional[str], Field(description="Filtrar por categoría (string simple). REGLA: Es preferible omitir para evitar falsos negativos. Úsalo solo con certeza absoluta. Ver listar_categorias para valores válidos.")] = None,
        completo: Annotated[bool, Field(description="Si True, devuelve contenido completo sin truncar.")] = False,
        asociados: Annotated[bool, Field(description="Si True, incluye asociaciones sinápticas en cada resultado.")] = True,
        asociaciones_max: Annotated[Optional[int], Field(
            description=(
                "Límite de nombres planos de asociaciones visibles por nodo. "
                "El campo `asociaciones` se devuelve como objeto {total, items, truncada}: "
                "total es SIEMPRE el conteo real (la información no se pierde); items se acota a este valor; "
                "truncada indica si hay más. Default: 12 (BIORAG_MAX_ASOCIACIONES_FLAT). "
                "Usá 0 para la lista completa del nodo que te interesa (consulta dirigida)."
            ),
            ge=0,
        )] = None,
        limite: Annotated[Optional[int], Field(description=f"Máximo de resultados. Default: {LIMITE_MCP}.")] = None,
        preview_chars: Annotated[Optional[int], Field(description="Caracteres de preview por resultado. Default: 1500.")] = None,
        context_window: Annotated[int, Field(description="Vecinos sinápticos a incluir (0=ninguno, 1-2=vecinos).", ge=0, le=2)] = 0,
        forzar_rafaga: Annotated[bool, Field(description="Fuerza ráfaga aunque haya resultados. Requiere rafaga_palabras.")] = False,
        rafaga_palabras: Annotated[Optional[str], Field(description="Términos de ráfaga separados por coma. Obligatorio si forzar_rafaga=True.")] = None,
        pagina: Annotated[int, Field(description="Página de resultados (base 1).", ge=1)] = 1,
        parafrasis: Annotated[Optional[str], Field(description="Reformulaciones del query separadas por coma. Usar en PASO 2 y 4.")] = None,
        modo_estricto: Annotated[bool, Field(
            description=(
                "Si True, exige que TODAS las palabras de la búsqueda estén presentes "
                "en el resultado (búsqueda AND estricta). Default False = con al menos "
                "una palabra coincidiendo ya puede aparecer en resultados (OR, más "
                "recall). Usar True cuando se necesita precisión exacta y se sabe que "
                "todas las palabras deben estar juntas; usar False (default) para "
                "búsquedas exploratorias. "
                "Activar también cuando una búsqueda normal (modo_estricto=False) ya trajo "
                "resultados pero con mucho ruido — score bajo y poca relación con lo buscado. "
                "No activar por defecto en la primera búsqueda: es exigente con la forma exacta "
                "de las palabras (p. ej. 'implementación' y 'implementamos' no matchean igual), "
                "así que puede tapar resultados válidos si se usa de entrada."
            )
        )] = False,
        buscar_por_rol: Annotated[Optional[str], Field(
            description=(
                "Búsqueda por roles semánticos SRL (v16.0).\n"
                "Formato: 'sujeto:valor,accion:valor,objeto:valor,contexto:valor'\n\n"
                "CUÁNDO USARLO: Cuando la consulta pregunte por autoría, causas o acciones específicas "
                "(ej: '¿Qué reglas creó el usuario?' → buscar_por_rol='sujeto:usuario,accion:creo' | "
                "'¿Qué decisiones tomó el agente?' → buscar_por_rol='sujeto:agente_1,accion:decidio').\n"
                "CUÁNDO OMITIRLO: En búsquedas conceptuales o de código puro (dejar None).\n\n"
                "Ejemplos: 'sujeto:usuario', 'sujeto:agente_1,accion:establecio', 'objeto:no_monolith'."
            )
        )] = None,
        usar_inferencia: Annotated[bool, Field(
            description="Si True, utiliza inferencia transitiva sobre sinapsis latentes."
        )] = True,
        usar_correcciones: Annotated[bool, Field(description=CORRECTION_ROUTE_DESCRIPTION)] = True,
        contexto_ruta: Annotated[Optional[str], Field(description=CORRECTION_CONTEXT_DESCRIPTION)] = None,
    ) -> str:
        return _recordar_impl(
            query, deep, cat, completo, asociados, limite, preview_chars,
            context_window, forzar_rafaga, rafaga_palabras, pagina, parafrasis,
            dimensiones, modo_estricto=modo_estricto,
            buscar_por_rol=buscar_por_rol, usar_inferencia=usar_inferencia,
            asociaciones_max=asociaciones_max,
            sustantivos_clave=sustantivos_clave,
            contexto_vigencia=contexto_vigencia, usar_correcciones=usar_correcciones,
            contexto_ruta=contexto_ruta, local_stdio=local_stdio, cortical_cache=cortical_cache, latent_routes=latent_routes,
            route_shown=route_shown,
        )
