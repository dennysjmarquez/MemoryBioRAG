# Cierre DEV: rutas provisionales de recuperación

**Estado: en cierre, no listo para integrar.** PR #57 → `master` (DEV). Dennys integra y prueba en local; la publicación en MemoryBioRAG-Stable es otra decisión. Referencias de esta revisión: candidato ensayado `03dfe358ab4dbb3ee803973934bafab1113a07e4`, documentación del piloto `f2915fdc0a476694094afd68b63af17b2d32a86b`. No confundir SHA ensayado con SHA final de entrega.

## Qué es una ruta y por qué existe

Una ruta provisional conserva un camino comprobable entre una búsqueda que no mostró el recuerdo y una reformulación que sí lo mostró. La intención y el asentimiento los interpreta el agente; el servidor verifica las referencias y la visibilidad dentro de la sesión. La ausencia no demuestra que el concepto no existiera ni que las dos consultas tuvieran el mismo significado. En la política ensayada, una ruta habilitada puede devolver **un aporte separado** si coincide la pista y los resultados normales y suplementarios no mostraron ya el destino. No reordena ni recorta el resultado normal. Tampoco es `sugerencias_confirmadas`, `sugerencias_corticales` ni `candidatas_ruta`.

Se eligió una regla local, determinista y conservadora: reconocer variantes superficiales acotadas o una combinación exigente de pistas, no asumir equivalencia semántica general. El sello del recuerdo y los filtros protegen el contexto en el que puede aportar. Las referencias de búsqueda y entrega son temporales y ligadas a sesión; el aporte persistido y su veredicto tienen una identidad distinta. Registrar un acierto no cambia el ranking ni se convierte en una segunda confirmación. Un descarte del agente, silencio o ausencia por filtros no equivale a rechazo humano.

## Qué se demostró y qué no

- El candidato `03dfe358` pasó la suite integral (1448 + 105), el Gate de 921 casos y la prueba stdio (salidas 0). Snapshot oficial `snapshots/qa_escape_qcr_20260811.db`, SHA-256 `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`. Gate con prototipo apagado: 875 casos de recuperación, R@5 100 %, R@1 93,03 %, MRR 0,957 y 0/40 falsos positivos; seis ambiguos fuera del denominador.
- La comparación stdio con el prototipo apagado dio catálogo de 45 herramientas y 27 221 bytes idénticos entre configuración implícita y explícita en el ensayo. Esto no significa que todo el PR sea inerte fuera del flag.
- En copia aislada hubo al menos un ciclo con asentimiento humano verificable, rescate en sesión nueva y ausencia de aporte al apagar. El total comunicado por el operador no equivale a tantos asentimientos verificados independientemente.
- No se demostró recuperación semántica general, ni mejora global por el mero uso, ni invariancia de la versión final activa. La serie Super VL está cerrada; no se repite por este cierre.

## Hallazgo de cableado: encendido no significa operativo en uso habitual

En `f2915fdc`, `core/mcp_server/server.py` registra el prototipo únicamente cuando existe `route_pilot`, el modo es `sombra` y `BIORAG_RUTA_PROVISIONAL=1`. En `core/mcp_server/route_provisional.py`, `ProvisionalRoutes.supplement` exige además `BIORAG_RUTA_APORTE_REFERENCIA` y la base verificada del piloto. Quitar el valor o apagar el flag no cambia el estado de la ruta persistida. El `revocar` de `core/route_pilot_copy.py` pertenece a otro mecanismo: no revoca el prototipo. No basta con editar `.env.example` ni subir `VERSION`.

La transición al uso normal debe especificar dos decisiones separadas: **qué servidor/base admite la función** y **qué operación autoriza a una ruta registrada a aportar**. Dar acceso a la función no significa promover automáticamente toda ruta observada. No reutilizar viejos veredictos como autorización, ni quitar la verificación de copia sin un nuevo contrato de escritura, inicialización y migración. Arena ensaya todo ello solo con copias aisladas.

## Orden de cierre y evidencias exigidas

1. Definir estados persistentes y transiciones explícitas de una ruta. Pausa reversible y revocación de la ruta, no borrado del recuerdo ni del historial. La selección y el registro del aporte deben comprobar el estado; una revocación concurrente no puede producir una entrega atribuida después de quedar registrada. Un fallo de esquema no debe reabrir una ruta revocada. El primer rechazo humano atribuible no se equipara automáticamente con revocación; la política de pausa por rechazos independientes es distinta del control explícito del operador.
2. Cablear el perfil de uso normal y probar el catálogo, los permisos, la migración en copia y el flujo guardar → aportar en sesión nueva → pausar/revocar → no aportar, sin recortar resultados normales ni alterar la cortical o `candidatas_ruta`. Incluir reinicio, error transaccional y base anterior en las pruebas. No extrapolar del piloto de un solo identificador a selección de varias rutas sin un contrato y pruebas específicos.
3. Congelar candidato y declarar por adelantado el corpus, su ampliación irrelevante, consultas, controles y comparación. Comprobar invariancia activa, Gate congelado y copia representativa. Registrar SHA, versión, configuración, ambiente, snapshot, resultado y código de salida, incluidos fallos. No regenerar la línea base.
4. Antes de entregar, actualizar README, `VERSION`, changelog y metadatos vigentes de versión de forma coherente. Decidir el número por el impacto de la configuración entregada sobre los contratos existentes, no por el volumen de trabajo. El número DEV no autoriza un tag Stable.

## Qué va en la bitácora central

En el README, el bloque de versión vigente debe ser breve y el relato del cierre debe ir en la sección de esa versión. La cronología de C1/C2, C3/Estrella, la asociativa y la cortical-hipocampal se verifica contra capítulos históricos, registros de experimentos y puntos reales de conexión antes de afirmar que un mecanismo está activo. No presentar el punto de entrada, una fórmula manual o un artefacto experimental como si fueran una neurona desplegada. Para cada mecanismo: problema, experimento de origen, mecanismo actual, dónde actúa, qué estado lee/escribe, control o guardián, evidencia y estado (operativo, opcional, experimental, retirado). Conservar las métricas históricas en sus versiones originales. El mapa completo queda pendiente de ese cotejo, no se afirma que este inventario preliminar sea exhaustivo.

Referencias de operación y evidencia: [guía del piloto](PILOTO_RUTAS_PROVISIONALES.md) y [validación del matcher y la ruta](RUTAS_PROVISIONALES_VALIDACION.md). Este expediente registra las condiciones de cierre; no certifica que ya se cumplan.

## Primer incremento local: revocación en copia

`python -m core.route_pilot_copy revocar-provisional DIRECTORIO REFERENCIA` registra una marca permanente en la copia verificada; no quita intentos, entregas ni el recuerdo. Repetir el comando es idempotente; una referencia inexistente falla y revierte la transacción. El lector consulta la marca y la escritura de la entrega la vuelve a comprobar dentro de `BEGIN IMMEDIATE`, para descartar un aporte preparado antes de la revocación pero todavía no registrado. Las entregas ya registradas no se retractan. Este control no cambia el alcance del perfil piloto ni implementa pausa reversible.

Ensayo local: árbol `f2915fdc` con los cambios de este incremento superpuestos, SQLite temporal, `python -m pytest -q tests/test_provisional_route_reader.py -k 'not wire'`: **20 pasaron, 1 excluida, salida 0**. Primera preparación incompleta del árbol de ensayo: salida 2 por ausencia de `scripts/`, corregida antes de la corrida válida. El caso nuevo comprueba referencia inexistente, idempotencia, descarte entre selección y entrega, reinicio y conservación del recuerdo e intento. El caso sustituye la verificación de identidad de copia por un fixture; no certifica el comando extremo a extremo ni los gates del corte.

## Segundo incremento local: revocación desde MCP del piloto

`revocar_ruta_provisional(referencia_aporte, recuerdo)` solo puede actuar sobre un aporte emitido en la misma sesión, vigente en la ventana de referencias y coincidente con la entrega persistida y el destino. La herramienta indica cuándo usarla en su propia descripción: un rechazo ordinario no basta; una corrección clara de la asociación sí. No añade campos a `recordar`. El servidor comprueba atribución y aplica el cambio, no recibe el mensaje humano ni puede verificar por sí solo su significado. Si la referencia expiró, la herramienta no adivina; el comando de operador de copia permanece disponible.

Candidato local superpuesto sobre `f2915fdc`: `python -m pytest -q tests/test_provisional_route_reader.py -k 'not wire'`, **21 pasaron, 1 excluida, salida 0**. La prueba llama a las herramientas registradas con contexto controlado: distingue rechazo de revocación, rechaza sesión y destino incorrectos, conserva recuerdo y veredicto e impide registrar un aporte pendiente. No prueba aún el comportamiento de un agente ante lenguaje natural ni el catálogo por stdio. Permitir aportes después de un rechazo en otro pedido no exime al agente de no repetir la misma sugerencia dentro del objetivo en curso; ese comportamiento todavía requiere prueba de integración.

### Candidato para prueba humana en copia

Sobre el árbol completo de `f2915fdc` con este incremento: `python -m pytest -q tests/test_provisional_route_reader.py --tb=short`, **22 pasaron, salida 0**. Stdio verificó que el catálogo no anuncia la herramienta con el flag apagado y sí con el piloto activo. Los ensayos iniciales con exportaciones parciales no arrancaron el fixture o el servidor (salida 1); se corrigió usando el árbol completo. No equivale a repetir el Gate general ni a verificar el comportamiento de un agente real.

En el flujo de la [guía del piloto](PILOTO_RUTAS_PROVISIONALES.md), usa el agente habitual configurado exclusivamente contra la copia. Confirma una ruta en una sesión y habilita su referencia para la siguiente. Si la búsqueda devuelve `aporte_ruta`, distingue: «no era; sigue buscando» debe dejar la ruta intacta (en particular si la pista sí era pertinente); una corrección inequívoca de la asociación permite `revocar_ruta_provisional` con la referencia emitida en esa sesión. Espera `ruta_revocada`, verifica que el recuerdo sigue disponible por búsqueda normal y que tras reiniciar con la misma referencia habilitada no vuelve a aportar. No inventes un rechazo para convertir un rescate correcto en un caso negativo.

### Registro sin intento válido y duplicados

El servidor rechaza registros sin intentos previos. Si todas las pistas normalizadas ya existen para el mismo destino, devuelve `ruta_ya_registrada` con las referencias existentes, sin insertar otra ruta ni reactivar una revocada. En un registro mixto solo adjunta las pistas nuevas. La prueba cruza sesiones y verifica el número de filas persistidas. Suite dirigida completa, incluido stdio: 23 pasaron, salida 0. Este incremento no cambia el modo de arranque normal.

### Candidato para prueba local con el MCP habitual

El servidor local stdio en modo normal (`BIORAG_RUTAS_MODO` omitido u `off`) registra por defecto las tres herramientas provisionales y emite referencias en las respuestas de búsqueda que pasan por el bloque provisional. No requiere otro namespace, copia certificada por el piloto ni habilitación manual de una referencia. El apagado explícito es `BIORAG_RUTA_PROVISIONAL=0`. El selector normal usa solo la pista fallida normalizada exacta mediante índice, conserva los vetos existentes y se abstiene ante destinos en competencia. No activa promoción, variantes semánticas ni detectores experimentales; el matcher de piloto conserva su política anterior. La revocación no borra el recuerdo. `feedback` no sustituye las herramientas de evidencia o registro.

Verificación del árbol completo con cambios superpuestos: `python -m pytest -q tests/test_provisional_route_reader.py tests/test_normal_mcp_route_detection.py --tb=short`, **28 pasaron, salida 0**. Stdio verificó el catálogo y las referencias del arranque normal; el ciclo automático y la revocación se ejercitaron con SQLite y contexto controlado. Primera corrida conjunta: salida 1 por dependencias del subproceso; se usó el userbase de QA para la corrida válida. No se certificó el Gate general, actualización/rollback de una instalación previa ni interacción humana completa. Es una candidata de prueba DEV, no un corte Stable.

### Registro integrado en feedback (candidato DEV)

Stdio normal: `feedback(..., confirmar_ruta=True)` solicita el registro interno; el
refuerzo conserva su resultado propio. Sin el parámetro se conserva la respuesta
habitual; apagado no anuncia el parámetro ni añade instrucciones de rutas. El
catálogo normal retira el registro separado, no la evaluación ni la revocación;
el piloto histórico mantiene su interfaz. El refuerzo no prueba asentimiento humano.

El registro considera solo el par adyacente más reciente de la misma sesión, con
omisión no visible (incluidos asociados), intento inicial reutilizable, límite de
atribución de 120 s y un sustantivo compartido presente en ambas consultas. Es un
criterio conservador, no una prueba semántica de identidad del objetivo; el recibo
marca la atribución como inferida. No se reusan confirmaciones antiguas ni se
amplía el detector semántico. Se conserva el ranking normal.

Exportación aislada de cac08479 con cambios de este candidato, sin base habitual:
`python -m pytest -q tests/test_provisional_route_reader.py tests/test_normal_mcp_route_detection.py --tb=short`
(MCP 1.30.0 vía dependencias aisladas): exit 0, 32 pruebas en 43.47 s. Cobertura:
llamada feedback real por stdio, esquema normal, recibo separado de abstención,
catálogo piloto apagado, positivos de registro y aporte en SQLite, visibilidad por
asociados, incompatibilidad de consulta, separación de sesión y deduplicación.
No equivale a una prueba de asentimiento humano ni al Gate congelado del candidato.
