# Mapa y auditoría de la ayuda MCP

Inventario de **46 herramientas** del servidor local stdio, con la configuración por defecto. Se inspeccionó el registro y el esquema publicado por FastMCP, sin ejecutar las herramientas ni abrir una memoria de trabajo. Los parámetros se muestran en orden de publicación; **negrita** significa requerido por el esquema, no que el resto sea opcional en todos los flujos. El catálogo no incluye recursos ni prompts, que son superficies distintas.

Las herramientas de corrección y planificación de actualizaciones también aparecen en el catálogo sin stdio local, pero su ejecución está restringida. **Estar listada no significa estar habilitada**.

## Orden del catálogo

`tools/list` muestra primero recuperación, guardado, consolidación, edición, vínculos y los pasos de corrección. Después aparecen las consultas auxiliares, coordinación, puentes e integraciones; las operaciones de mantenimiento quedan cerca del final. Los alias de compatibilidad aparecen al final. Es un orden por flujo de trabajo, no por tráfico medido. El cliente puede reordenar el catálogo; todavía no se ha medido su efecto sobre la selección de herramientas por un modelo.

## Retirada gradual de alias

| Operación | Nombre recomendado en MCP | Alias de compatibilidad MCP | Comando CLI (sin cambios) |
|---|---|---|---|
| Recuperar recuerdos | `recordar` | `buscar`: mismo motor, firma más corta; migrar argumentos por nombre | `biorag buscar` |
| Guardar un recuerdo nuevo | `aprender` | `guardar`: delega en la misma implementación; migrar argumentos por nombre | `biorag guardar` |

Con `BIORAG_MCP_LEGACY_ALIASES=0` y un reinicio, el servidor publica **44 herramientas** en vez de 46. Los alias se incluyen por defecto para no romper clientes o automatizaciones existentes. El CLI tiene un contrato distinto; no se renombra ni se elimina ningún comando. No se retiran otras herramientas solo por parecer similares.

Alias exactos adicionales: `estado` → `introspeccion`, `corteza` → `mapear`, `asociar` → `vincular`. Se conservan por compatibilidad; no se deduce su uso real de una inspección estática.

## Dónde debe ir cada instrucción

- **Descripción de la herramienta, al principio:** decisión «úsala si… / si buscas otra cosa, usa…», y si consulta o cambia algo. Debe entenderse sin que el cliente muestre el prompt global.
- **Descripción del parámetro:** formato, unidad, valor por defecto y efecto. Si requiere otro parámetro o solo aplica en cierto modo, decirlo junto al campo. Un valor que técnicamente tiene default puede seguir siendo obligatorio para cierto flujo.
- **Respuesta:** confirmar lo que ocurrió según el resultado (propuesto no es confirmado, planificado no es instalado). Ante resultado ambiguo o ausente, no inventar éxito.
- **README:** ejemplos completos y mapa para humanos; no poner allí la única advertencia necesaria para tomar una decisión.

**Prioridad alta:** corrección frente a relevancia o hub; modificación frente a consulta; confirmación, borrado, ejecución y exportación. **Después:** solapamientos entre consultas e inspección, y sobrecarga de parámetros. **Validación siguiente:** presentar solo el catálogo real a un modelo pequeño y medir elección, parámetros y abstención de escrituras. Inspeccionar el esquema no demuestra que el modelo interprete bien la guía.

Ejemplo neutral: «¿qué puerto usa hoy el servicio en producción?» → consulta contextual si existe evidencia aprobada; «cambió de 8080 a 8443» → corrección si hay evidencia de sustitución; «encuentra el procedimiento cuando pregunto cómo recuperar archivos» → hub solo si hace falta un puente hacia una referencia; «¿cuál de estos resultados explica la restauración?» → recuperar y comparar, sin escribir.

## `communication`

**Qué vigilar y dónde corregir:** Distinguir envío, consulta y acuse. Leer mensajes personales ya los marca; la cartelera requiere acuse explícito. Advertirlo al inicio de `leer_mensajes`.

### `comunicar`

[Registro y descripciones](../../core/mcp_server/communication.py#L19).

- **`destino`**: destino: QUIÉN RECIBE. QUÉ HACE: entrega el mensaje a ese agente, o a 'todos' para la cartelera compartida. QUÉ NO HACE: NO acepta espacios, tildes, comillas ni símbolos de SQL — solo [A-Za-z0-9_.-] hasta 64 caractere…
- **`mensaje`**: mensaje: EL CONTENIDO del texto. QUÉ HACE: guarda el cuerpo del mensaje tal cual. QUÉ NO HACE: NO acepta vacíos ni más de 20000 caracteres. Escribí como si el receptor no tuviera contexto de la conversación — incluí l…
- **`origen`**: origen: QUIÉN ENVÍA. QUÉ HACE: registra el remitente. QUÉ NO HACE: NO acepta espacios ni símbolos — solo [A-Za-z0-9_.-] hasta 64 caracteres. SIEMPRE poné tu identificador real de remitente (ej: 'agente_documentacion').

### `marcar_como_leido`

[Registro y descripciones](../../core/mcp_server/communication.py#L69).

- **`ids`**: Lista de IDs de mensajes a marcar como leídos. Ejemplo: [42, 43]
- `agente`; por defecto `None`: Tu nombre (ej: 'agente_revision'). Si se omite, usa AGENT_NAME.

### `leer_mensajes`

[Registro y descripciones](../../core/mcp_server/communication.py#L99).

- `no_leidos`; por defecto `False`: no_leidos: True = solo mensajes nuevos que nadie leyó. False = los últimos mensajes sin importar si ya se leyeron. Default: False.
- `ultimos`; por defecto `10`: ultimos: Cuántos mensajes traer. Los más recientes primero. Default: 10, mínimo 1.
- `para`; por defecto `None`: para: Si ponés tu nombre (ej: 'agente_1'), solo ves los mensajes que te llegaron a vos. Si se omite, ves todos los mensajes de todos los agentes.

## `catalog`

**Qué vigilar y dónde corregir:** Consultar opciones antes de escribir o filtrar. Distinguir categoría, dimensión y tipo en las primeras líneas; no inventar valores.

### `listar_categorias`

[Registro y descripciones](../../core/mcp_server/catalog.py#L17).

Sin parámetros.

### `listar_dimensiones`

[Registro y descripciones](../../core/mcp_server/catalog.py#L34).

Sin parámetros.

### `listar_tipos_dimension`

[Registro y descripciones](../../core/mcp_server/catalog.py#L73).

Sin parámetros.

### `listar_dimensiones_por_tipo`

[Registro y descripciones](../../core/mcp_server/catalog.py#L110).

- **`tipo`**: Nombre del tipo o tipos separados por coma: emocion, entidad, accion, cualidad, coordenada, intencion, dominio, cualia, epistemia, escala_abstraccion, centralidad_identitaria, textura_experiencial, modalidad. Ej: 'emo…

## `synapses`

**Qué vigilar y dónde corregir:** Aclarar si cada acción deja cambios y qué tipo de relación toca. No usar para resolver vigencia ni para empujar artificialmente el ranking.

### `feedback`

[Registro y descripciones](../../core/mcp_server/synapses.py#L18).

- **`concepto`**: Nombre del concepto/nodo a retroalimentar (snake_case).
- **`util`**: True si la memoria fue útil para resolver la tarea; False si fue irrelevante o errónea.
- `motivo`; por defecto `None`: Motivo u observación opcional sobre el feedback.

### `vincular`

[Registro y descripciones](../../core/mcp_server/synapses.py#L43).

- **`a`**: a: Nombre del primer nodo (snake_case). Debe existir en la memoria.
- **`b`**: b: Nombre del segundo nodo (snake_case). Debe existir en la memoria.

### `desvincular`

[Registro y descripciones](../../core/mcp_server/synapses.py#L94).

- **`a`**: Primer concepto (clave normalizada).
- **`b`**: Segundo concepto (clave normalizada).
- `autor`; por defecto `None`: Nombre del agente que reporta el falso positivo (para trazabilidad).
- `query`; por defecto `None`: Query que generó el falso positivo (para trazabilidad).

### `asociar`

[Registro y descripciones](../../core/mcp_server/synapses.py#L128).

- **`a`**: Primer concepto (clave normalizada).
- **`b`**: Segundo concepto (clave normalizada). La asociación es bidireccional.

## `concept_hub_tools`

**Qué vigilar y dónde corregir:** Puentes entre formas de preguntar y una referencia; no correcciones. Hacer visible qué herramientas solo consultan, cuáles modifican y qué carga el inicializador antes de recomendarlo.

### `concept_hub_crear`

[Registro y descripciones](../../core/mcp_server/concept_hub_tools.py#L20).

- **`hub_id`**: ID único del hub en snake_case (ej: 'cache_invalidacion_distribuida')
- **`canonical_node`**: Nombre del nodo canónico existente en BioRAG (ej: 'mi_nodo_canónico')
- `description`; por defecto `''`: Descripción clara del significado conceptual del hub
- `bridges`; por defecto `None`: Lista de EXACTAMENTE 5 bridges con los 5 ángulos oficiales: [{'text': '...', 'angle': 'sinonimo'}, {'text': '...', 'angle': 'problema'}, {'text': '...', 'angle': 'solucion'}, {'text': '...', 'angle': 'situacion'}, {'t…

### `concept_hub_agregar_bridges`

[Registro y descripciones](../../core/mcp_server/concept_hub_tools.py#L98).

- **`hub_id`**: ID del hub existente (ej: 'morpheus_conciencia_ia')
- **`bridges`**: Lista de 5 bridges dicts: [{'text': '...', 'angle': 'sinonimo'}, {'text': '...', 'angle': 'problema'}, {'text': '...', 'angle': 'solucion'}, {'text': '...', 'angle': 'situacion'}, {'text': '...', 'angle': 'ingenuo'}]

### `concept_hub_listar`

[Registro y descripciones](../../core/mcp_server/concept_hub_tools.py#L141).

Sin parámetros.

### `concept_hub_buscar`

[Registro y descripciones](../../core/mcp_server/concept_hub_tools.py#L154).

- **`query`**: Query a evaluar contra los hubs

### `concept_hub_eliminar`

[Registro y descripciones](../../core/mcp_server/concept_hub_tools.py#L172).

- **`hub_id`**: ID del hub a eliminar (ej: 'hub_biorag_v10')

### `concept_hub_cargar_iniciales_tool`

[Registro y descripciones](../../core/mcp_server/concept_hub_tools.py#L191).

Sin parámetros.

## `introspection`

**Qué vigilar y dónde corregir:** Separar inspección general, diagnóstico, mapa y métricas. Indicar cuál empezar a usar y cuándo conviene una consulta específica en vez de volcar el mapa.

### `introspeccion`

[Registro y descripciones](../../core/mcp_server/introspection.py#L20).

Sin parámetros.

### `estado`

[Registro y descripciones](../../core/mcp_server/introspection.py#L54).

Sin parámetros.

### `mapear`

[Registro y descripciones](../../core/mcp_server/introspection.py#L65).

Sin parámetros.

### `corteza`

[Registro y descripciones](../../core/mcp_server/introspection.py#L97).

Sin parámetros.

### `metricas_historial`

[Registro y descripciones](../../core/mcp_server/introspection.py#L106).

- `n`; por defecto `10`: Número de ciclos de sueño a incluir en el análisis (más recientes primero). Default: 10. Aumentar para tendencias históricas más largas.

## `consolidation`

**Qué vigilar y dónde corregir:** Diferenciar persistir información de ejecutar un ciclo de mantenimiento. Trasladar alcance y efectos al inicio de ambas descripciones.

### `consolidar`

[Registro y descripciones](../../core/mcp_server/consolidation.py#L20).

Sin parámetros.

### `sueno`

[Registro y descripciones](../../core/mcp_server/consolidation.py#L64).

Sin parámetros.

## `daemon`

**Qué vigilar y dónde corregir:** Distinguir ejecutar mantenimiento de leer su estado. Advertir qué cambia al dar `force` y evitar recomendarlo para responder preguntas.

### `hormiguita`

[Registro y descripciones](../../core/mcp_server/daemon.py#L18).

- `max_nodos`; por defecto `5`: Sin descripción publicada.
- `nodo_especifico`; por defecto `''`: Sin descripción publicada.
- `force`; por defecto `True`: Sin descripción publicada.

### `hormiguita_estado`

[Registro y descripciones](../../core/mcp_server/daemon.py#L78).

Sin parámetros.

### `estado_dmn`

[Registro y descripciones](../../core/mcp_server/daemon.py#L99).

Sin parámetros.

## `session`

**Qué vigilar y dónde corregir:** Marcar inicio y cierre de sesión, no sustituir búsquedas puntuales. Hacer explícito qué queda registrado y con qué identidad.

### `contexto_inicio`

[Registro y descripciones](../../core/mcp_server/session.py#L20).

- **`agente`**: agente: Quién está hablando (ej: 'Agente 1', 'Agente 1', 'Agente 3', 'Etc..')
- `contexto`; por defecto `''`: Descripción breve del contexto o tarea de la sesión (ej: 'Refactor del módulo de autenticación', 'Análisis de logs de producción'). Ayuda al interceptor a categorizar correctamente los autoguardados.

### `contexto_fin`

[Registro y descripciones](../../core/mcp_server/session.py#L50).

- **`agente`**: Nombre del agente que cierra la sesión (ej: 'agente_1').
- `resumen`; por defecto `''`: resumen: Qué hiciste en la sesión en una línea (ej: 'Corregimos el bug de autenticación y actualizamos los tests'). Si está vacío no se guarda un resumen; aún se registra el cierre y puede consolidarse lo pendiente.

## `oracle`

**Qué vigilar y dónde corregir:** Distinguir inicialización de consulta y guiar hacia `recordar` si solo se necesita recuperar una fuente.

### `oraculo_inicio`

[Registro y descripciones](../../core/mcp_server/oracle.py#L112).

- **`agente`**: agente: Quién está hablando. Solo el nombre del agente (no importa mayúsculas). Si se omite o es inválido, la tool tira error.
- `contexto_adicional`; por defecto `''`: contexto_adicional: Contexto extra para que el oráculo sepa de qué va la sesión (ej: 'Refactor del módulo de autenticación'). Solo sirve si NotebookLM está configurado.

### `oraculo_preguntar`

[Registro y descripciones](../../core/mcp_server/oracle.py#L212).

- **`agente`**: Quién está preguntando. Solo el nombre del agente (no importa mayúsculas). OBLIGATORIO — sin esto, el oráculo no identifica al consultante.
- **`query`**: La pregunta a hacer al oráculo. Ejemplo: '¿Qué información hay sobre la arquitectura del sistema?'. OBLIGATORIO — no puede estar vacío.

## `sync`

**Qué vigilar y dónde corregir:** Distinguir estado de exportación. Describir qué datos incluye cada exportación y no tratarla como autorización para compartirlos.

### `sync_status`

[Registro y descripciones](../../core/mcp_server/sync.py#L19).

Sin parámetros.

### `export_sync`

[Registro y descripciones](../../core/mcp_server/sync.py#L45).

Sin parámetros.

### `export_full`

[Registro y descripciones](../../core/mcp_server/sync.py#L78).

Sin parámetros.

## `calibrar`

**Qué vigilar y dónde corregir:** Operación especializada, no remedio para una búsqueda concreta. Exponer alcance y consecuencias de `forzar` antes de los parámetros.

### `calibrar`

[Registro y descripciones](../../core/mcp_server/calibrar.py#L16).

- `alpha`; por defecto `None`: Garantía FP objetivo (0 < alpha < 1). Default: BIORAG_ALPHA_CONFORME o 0.10. Si es menor que 1/(n_negativos+1), se usa el mínimo alcanzable y se avisa (DECISION_ALPHA.md).
- `n_negativos`; por defecto `40`: Máximo de negativos a usar (hasta 40 disponibles en QA baseline).
- `forzar`; por defecto `False`: True = recalibrar aunque el corpus no haya cambiado. False (default) = reutilizar calibración vigente si no hay drift.

## `write`

**Qué vigilar y dónde corregir:** Separar alta, alias, consulta de etiquetas y modificación. No sobrescribir un dato anterior para representar un cambio de vigencia.

### `aprender`

[Registro y descripciones](../../core/mcp_server/write.py#L503).

- **`concepto`**: Nombre único del recuerdo. Se normaliza a snake_case minúsculas automáticamente (ej: 'Error HTTP 500' → 'error_http_500'). Usar nombres descriptivos y específicos del dominio.
- **`contenido`**: Texto o conocimiento a almacenar. Debe ser autocontenido — incluir suficiente contexto para que sea útil sin necesitar la conversación original. Recomendado: 100-1000 caracteres por nodo.
- **`dimensiones`**: 🚨🚨🚨 DANGER — LEÉ ESTO ANTES DE ELEGIR CUALQUIER VALOR 🚨🚨🚨
- `syn`; por defecto `None`: FIRMA DE BÚSQUEDA DEL CONTENIDO.
- `cat`; por defecto `None`: Categoría del recuerdo. Si se omite, se infiere del contenido automáticamente. Valores: System | Architecture | Project | Lesson | Profile | Personal | Principle | Protocol | Cognition | Relation | General. Usar lista…
- `predicados`; por defecto `None`: Estructura SRL (Semantic Role Labeling) de tripletas/cuádruplas causales.
- `valencia_somatica`; por defecto `None`: Valencia emocional/somática (0.0 a 1.0). Nodos con valencia >= 0.80 son inmunes al decaimiento por sueño y la poda.
- `bridges`; por defecto `None`: OBLIGATORIO — exactamente 5 frases estructuradas cubriendo los 5 ángulos semánticos.
- `sustantivos_clave`; por defecto `None`: SUSTANTIVOS CLAVE — QUÉ SON Y PARA QUÉ SIRVEN
- `busqueda_previa`; por defecto `False`: 🔒 OBLIGATORIO — Confirmación de búsqueda previa (Invariante Pre-flight Search).
- `vincular_con`; por defecto `None`: Lista o string de conceptos con los que vincular este nodo inmediatamente al crearlo (ej: ['nodo_a', 'nodo_b'] o 'nodo_a,nodo_b'). Establece sinapsis bidireccionales en el connectome.

### `guardar`

[Registro y descripciones](../../core/mcp_server/write.py#L780).

- **`concepto`**: Nombre unique del recuerdo (se normaliza a snake_case).
- **`contenido`**: Texto o conocimiento a almacenar.
- `syn`; por defecto `None`: Sinónimos separados por coma. Ver descripción en `aprender` para reglas y ejemplos. Ojo: sin syn el nodo queda invisible — mínimo 5 sinónimos.
- `cat`; por defecto `None`: Categoría. Ver aprender para valores válidos.
- `dimensiones`; por defecto `None`: 🚨 DANGER — LEE ESTO PRIMERO 🚨
- `predicados`; por defecto `None`: Estructura SRL (JSON o lista de dicts). Ver descripción en `aprender` para reglas y ejemplos de uso.
- `valencia_somatica`; por defecto `None`: Valencia emocional/somática (0.0 a 1.0).
- `bridges`; por defecto `None`: OBLIGATORIO — exactamente 5 frases estructuradas cubriendo los 5 ángulos semánticos. Ver descripción completa con ejemplos en `aprender`. Si se omite, la tool retorna error accionable con instrucciones exactas para re…
- `sustantivos_clave`; por defecto `None`: SUSTANTIVOS CLAVE — QUÉ SON Y PARA QUÉ SIRVEN
- `busqueda_previa`; por defecto `False`: 🔒 OBLIGATORIO — Confirmación de búsqueda previa (Invariante Pre-flight Search).
- `vincular_con`; por defecto `None`: Lista o string de conceptos con los que vincular este nodo inmediatamente al crearlo (ej: ['nodo_a', 'nodo_b'] o 'nodo_a,nodo_b'). Establece sinapsis bidireccionales en el connectome.

### `agregar_sustantivos`

[Registro y descripciones](../../core/mcp_server/write.py#L873).

- **`concepto`**: Nombre del nodo existente (se normaliza a snake_case).
- **`sustantivos_clave`**: Sustantivos Clave -> Pregunta que responde -> ¿DE QUÉ trata exactamente? -> Metáfora -> La huella dactilar o el rostro de alguien (específico, concreto, único).

### `sustantivos`

[Registro y descripciones](../../core/mcp_server/write.py#L975).

- **`concepto`**: Nombre del nodo a consultar (snake_case).

### `actualizar`

[Registro y descripciones](../../core/mcp_server/write.py#L1006).

- **`concepto`**: Nombre del nodo a actualizar (snake_case). Debe existir en largo_plazo.
- `contenido`; por defecto `None`: Nuevo contenido del nodo.
- `peso_sinaptico`; por defecto `None`: Nuevo peso sináptico (0.0 a 1.0).
- `estado`; por defecto `None`: Nuevo estado: activo, dormido, cuarentena.
- `sinonimos`; por defecto `None`: Nuevos sinónimos separados por coma.
- `sustantivos_clave`; por defecto `None`: Sustantivos Clave -> Pregunta que responde -> ¿DE QUÉ trata exactamente? -> Metáfora -> La huella dactilar o el rostro de alguien (específico, concreto, único).
- `dimensiones`; por defecto `None`: Clasificación dimensional (JSON string o dict).
- `categoria`; por defecto `None`: Nueva categoría del recuerdo.
- `sobrescribir`; por defecto `False`: Si es True, sobrescribe por completo el contenido y metadatos del nodo.
- `agente`; por defecto `None`: Nombre del agente (opcional, para compatibilidad).

## `search`

**Qué vigilar y dónde corregir:** Enseñar primero la ruta mínima. Explicar solapamiento y diferencias entre `recordar` y `buscar`; separar filtros, expansión, salida y vigencia en la ayuda.

### `recordar`

[Registro y descripciones](../../core/mcp_server/search.py#L1072).

- `query`; por defecto `None`: Texto o frase a evocar de la memoria. Usar sustantivos concretos del dominio (ej: 'error http timeout', 'patron singleton').
- `dimensiones`; por defecto `None`: Dimensiones Semánticas-> Pregunta que responde -> ¿QUÉ NATURALEZA tiene este recuerdo? -> Metáfora -> El sentimiento o la categoría ontológica (un momento de tensión, una regla que aprendí, una herramienta).
- `deep`; por defecto `False`: True = buscá también en nodos dormidos. False (default) = solo nodos activos. Usá True cuando la búsqueda normal no encuentra lo que esperabas.
- `cat`; por defecto `None`: Filtrá por una categoría (una a la vez). Mejor omitir — si la categoría está mal, perdés resultados. Solo filtrá si estás 100% seguro. Sin filtro = busca en todas.
- `completo`; por defecto `False`: Si True, devuelve el contenido completo de cada resultado sin truncar (ignora preview_chars). Usar solo cuando se necesita el texto íntegro — puede generar respuestas muy largas.
- `asociados`; por defecto `True`: Si True, incluye en cada resultado la lista de conceptos sinápticos asociados. Útil para explorar la red de memoria y encontrar conceptos relacionados.
- `asociaciones_max`; por defecto `None`: Límite de nombres planos de asociaciones visibles por nodo. El campo `asociaciones` se devuelve como objeto {total, items, truncada}: total es SIEMPRE el conteo real de conexiones del nodo (la información no se pierde…
- `limite`; por defecto `None`: Máximo de resultados a devolver. Default: 10 (configurable via BIORAG_LIMITE_MCP). Reducir para respuestas más compactas, aumentar para exploración exhaustiva.
- `preview_chars`; por defecto `None`: Caracteres de contenido a devolver por resultado. Default: 1500 (o 0 si completo=True). Reducir a 500-800 para respuestas compactas.
- `context_window`; por defecto `0`: Vecinos sinápticos a incluir alrededor de cada resultado (0=ninguno, 1=vecinos directos, 2=vecinos de vecinos). Aumenta recall semántico a costa de más tokens. Default: 0.
- `forzar_rafaga`; por defecto `False`: Ejecución explícita e inmediata del modo Ráfaga. Si es True, bypassea los filtros semánticos iniciales y ejecuta la ráfaga de forma deliberada sobre los 10-15 términos de `rafaga_palabras`.
- `rafaga_palabras`; por defecto `None`: Términos de ráfaga separados por coma, sin espacios extra (ej: 'error,fallo,excepción,bug,traza,timeout,conexión').
- `pagina`; por defecto `1`: Página de resultados (base 1). Usar junto con 'limite' para paginar resultados extensos. Ver campo 'paginas_totales' en la respuesta para saber cuántas hay.
- `parafrasis`; por defecto `None`: Reformulaciones del query separadas por coma (ej: 'fallo de red,error de conexión,timeout HTTP'). (ej: 'el gato se sentó, el felino descansó, el minino reposó'). Usar en PASO 2 y PASO 4 del flujo. NUNCA pasar string v…
- `dias`; por defecto `None`: Filtrar por últimos N días. Solo incluye recuerdos consolidados desde hace N días (basado en creado_en). Útil para 'qué aprendí recientemente'. Alternativa a 'desde'. No combinar ambos.
- `desde`; por defecto `None`: Fecha de inicio en formato YYYY-MM-DD (ej: '2026-06-20'). Solo incluye recuerdos consolidados desde esa fecha. Alternativa a 'dias'. No combinar ambos.
- `hasta`; por defecto `None`: Fecha de fin en formato YYYY-MM-DD (ej: '2026-07-04'). Solo incluye recuerdos consolidados hasta esa fecha. Combinable con 'desde' para rangos.
- `autor`; por defecto `None`: Filtrar por nombre del agente que creó el recuerdo (ej: 'agente_1'). Busca el nombre en concepto y contenido. Útil en memoria compartida para aislar recuerdos propios.
- `modo_estricto`; por defecto `False`: Si True, exige que TODAS las palabras de la búsqueda estén presentes en el resultado (búsqueda AND estricta). Default False = con al menos una palabra coincidiendo ya puede aparecer en resultados (OR, más recall). Usa…
- `buscar_por_rol`; por defecto `None`: Búsqueda por roles semánticos SRL (v16.0).
- `usar_inferencia`; por defecto `True`: Si True, utiliza inferencia transitiva sobre sinapsis latentes para aumentar recall semántico.
- `ordenar_por`; por defecto `'relevancia'`: Orden de los resultados después del scoring.
- `sustantivos_clave`; por defecto `None`: NÚCLEO TEMÁTICO DE LA INTENCIÓN — obligatorio cuando la consulta contiene texto.
- `contexto_vigencia`; por defecto `None`: Opcional con el prototipo temporal apagado: para consultar un dato actual con evidencia de correcciones confirmadas, enviar {entity, attribute, scope, at, intent}. Ejemplo: entity='servicio atlas', attribute='puerto',…

### `buscar`

[Registro y descripciones](../../core/mcp_server/search.py#L1535).

- **`query`**: Texto o frase a buscar en la memoria. Usar sustantivos concretos del dominio.
- `sustantivos_clave`; por defecto `None`: NÚCLEO TEMÁTICO DE LA INTENCIÓN — obligatorio cuando la consulta contiene texto.
- `contexto_vigencia`; por defecto `None`: Opcional con el prototipo temporal apagado: para consultar un dato actual con evidencia de correcciones confirmadas, enviar {entity, attribute, scope, at, intent}. Ejemplo: entity='servicio atlas', attribute='puerto',…
- `dimensiones`; por defecto `None`: Dimensiones Semánticas-> Pregunta que responde -> ¿QUÉ NATURALEZA tiene este recuerdo? -> Metáfora -> El sentimiento o la categoría ontológica (un momento de tensión, una regla que aprendí, una herramienta).
- `deep`; por defecto `False`: Si True, incluye nodos dormidos en la búsqueda.
- `cat`; por defecto `None`: Filtrar por categoría (string simple). REGLA: Es preferible omitir para evitar falsos negativos. Úsalo solo con certeza absoluta. Ver listar_categorias para valores válidos.
- `completo`; por defecto `False`: Si True, devuelve contenido completo sin truncar.
- `asociados`; por defecto `True`: Si True, incluye asociaciones sinápticas en cada resultado.
- `asociaciones_max`; por defecto `None`: Límite de nombres planos de asociaciones visibles por nodo. El campo `asociaciones` se devuelve como objeto {total, items, truncada}: total es SIEMPRE el conteo real (la información no se pierde); items se acota a est…
- `limite`; por defecto `None`: Máximo de resultados. Default: 10.
- `preview_chars`; por defecto `None`: Caracteres de preview por resultado. Default: 1500.
- `context_window`; por defecto `0`: Vecinos sinápticos a incluir (0=ninguno, 1-2=vecinos).
- `forzar_rafaga`; por defecto `False`: Fuerza ráfaga aunque haya resultados. Requiere rafaga_palabras.
- `rafaga_palabras`; por defecto `None`: Términos de ráfaga separados por coma. Obligatorio si forzar_rafaga=True.
- `pagina`; por defecto `1`: Página de resultados (base 1).
- `parafrasis`; por defecto `None`: Reformulaciones del query separadas por coma. Usar en PASO 2 y 4.
- `modo_estricto`; por defecto `False`: Si True, exige que TODAS las palabras de la búsqueda estén presentes en el resultado (búsqueda AND estricta). Default False = con al menos una palabra coincidiendo ya puede aparecer en resultados (OR, más recall). Usa…
- `buscar_por_rol`; por defecto `None`: Búsqueda por roles semánticos SRL (v16.0).
- `usar_inferencia`; por defecto `True`: Si True, utiliza inferencia transitiva sobre sinapsis latentes.

## `corrections`

**Qué vigilar y dónde corregir:** Explicar propuesta, revisión y confirmación como pasos distintos. No confirmar por similitud ni sin evidencia, alcance y fechas. Consultar después con contexto explícito.

### `registrar_correccion`

[Registro y descripciones](../../core/mcp_server/corrections.py#L18).

- **`id`**: Sin descripción publicada.
- **`mensaje`**: Sin descripción publicada.
- **`nodo_anterior`**: Sin descripción publicada.
- **`nodo_sucesor`**: Sin descripción publicada.
- **`observado_en`**: Sin descripción publicada.
- **`efectivo_desde`**: Sin descripción publicada.
- **`contexto`**: Sin descripción publicada.
- **`valor_anterior`**: Sin descripción publicada.
- **`valor_nuevo`**: Sin descripción publicada.
- `anterior_desde`; por defecto `None`: Sin descripción publicada.

### `revisar_correccion`

[Registro y descripciones](../../core/mcp_server/corrections.py#L48).

- **`id`**: Sin descripción publicada.

### `confirmar_correccion`

[Registro y descripciones](../../core/mcp_server/corrections.py#L57).

- **`id`**: Sin descripción publicada.
- **`digest`**: Sin descripción publicada.
- **`request_id`**: Sin descripción publicada.

## `maintenance`

**Qué vigilar y dónde corregir:** Planificar no instala. Poner el límite en la primera línea y remitir a la autorización y al comprobante del proceso externo.

### `planificar_actualizacion_sistema`

[Registro y descripciones](../../core/mcp_server/maintenance.py#L7).

- `channel`; por defecto `'dev'`: Sin descripción publicada.
