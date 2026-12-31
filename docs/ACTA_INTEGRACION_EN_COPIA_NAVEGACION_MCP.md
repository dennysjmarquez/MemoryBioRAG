# Acta: integración en copia del lector de navegación

- Base exacta: rama `arena/8563c03b-memorybiorag`, commit `2dd6d5e2bd7c72759c7b29b13d38a2626008caee`.
- Candidato: `entregables/web/otros/integracion-navegacion-mcp.patch`, con aplicación en seco comprobada sobre un árbol limpio de esa revisión. El candidato se ejecutó en un árbol aislado para no pisar cambios locales del checkout. No se publicó, desplegó ni abrió el banco reservado.
- Flag: `BIORAG_RUTA_NAVEGACION=1` opt-in local stdio, apagado si se omite. `feedback_navegacion` solo aparece en el opt-in y está separado del `feedback` dopaminérgico; así los reintentos de navegación no repiten +LTP. Las puertas ya existentes se conservan y tienen precedencia. Las ofertas nuevas son suplementos, no candidatos de ranking.

## Evidencia en copia

- 16 pruebas focales aprobadas (adaptador nuevo + regresión de rutas v1). Cubren instalación dos veces, captura, competencia, ausencia de duplicados, retiro persistido, rechazo de sesión ajena/reinicio y crédito no duplicado.
- Humo stdio: instalación aditiva dos veces, `integrity_check` y FK, tres inicios (apagado → encendido → apagado), catálogo y `recordar`, conservación de una escritura posterior. Una segunda pasada terminó el rollback con el código previo `2dd6d5e2` sobre la misma copia ya migrada.
- Recorrido sintético Llanura por stdio real: dos `recordar`, captura con `feedback_navegacion`, luego entrega del campeón por `aporte_ruta`. No se usó el banco reservado.
- Los recibos se vinculan a una sesión emitida por el servidor; reenviar no suma crédito y reiniciar invalida la sesión anterior. La respuesta de un replay no es una reproducción literal del recibo histórico. Revisar esta diferencia con el contrato antes del piloto, así como la presentación del nuevo comando y su catálogo opt-in.

## Condiciones de ejecución de los gates

Se lanzaron la suite completa y Gate 921 en copia, con el flag apagado. Los resultados finales se anotan abajo. El calendario de promoción/retiro sigue siendo experimental. No habilitar ni abrir el banco si una prueba exigida falla o no concluye.

## Resultados de los gates

- **Gate 921: OK.** 921 casos procesados, métricas globales sobre 875 consultas elegibles: Recall@5 100 %, Recall@1 93,03 %, MRR 0,9566, 0 fallos globales y 0 falsos positivos de 40 negativos válidos. El informe registra aparte dos entradas de etiqueta contradictoria sin recuperación, fuera de la métrica global, y el gate salió 0.
- **Suite completa, primer intento:** 1529 pasaron, 109 subtests pasaron, 2 E2E del actualizador fallaron al intentar clonar el árbol exportado, que no tenía metadatos Git. Se preparó un fixture Git desechable con el mismo código candidato; el archivo de regresión del actualizador pasó **3/3**, incluidas las dos pruebas fallidas. No se alteraron las pruebas ni se excluyeron casos para ese resultado.
- **Suite completa en fixture Git:** **1534 pruebas y 109 subtests aprobados, cero fallos, salida 0 (11:07).** Banco reservado intacto y flag apagado por defecto.

## Qué hace el adaptador y qué falta en recibos

`feedback_navegacion` guarda nombre e ID de ruta, campeón, sello del contenido del campeón, consultas ejecutadas y sus preguntas originales, saltos en orden, nodo fuente, pista mostrada y puente declarado. Comprueba la sesión, el orden y el texto registrado, no la equivalencia semántica por sí sola. No guarda automáticamente paráfrasis o sinónimos que no figuren en el puente declarado. La huella se guarda en JSON en tablas separadas; el lector recorre las rutas elegibles y compara expresiones completas por rol (contexto, intención y distintiva), normalizando tildes, mayúsculas y puntuación. No usa el nombre de la ruta como disparador ni indexa la huella como recuerdo ordinario.

El campeón queda enlazado por su `concepto` y un sello del original activo, no por una arista en `sinapsis`. Con el flag local stdio encendido, en una búsqueda elegible, `aporte_ruta` aparece si las tres señales coinciden, queda un solo destino distinto vigente, el campeón no está ya entre los resultados o sugerencias ordinarios y no llegó antes un aporte de las rutas existentes. El nombre en el halo no equivale a entrega del contenido. No cambia el orden normal.

Pendiente: persistir el veredicto original del recibo junto con el consumo y el crédito en la misma transacción. Dentro de la sesión autorizada, un reintento idéntico debe reproducir ese veredicto sin sumar crédito; un reintento con sesión, destino o datos incompatibles debe rechazarse. Tras el reinicio la sesión anterior ya no es válida: hoy se rechaza el replay y se conserva el consumo, pero no se reproduce el recibo histórico. Fijar si se necesita una lectura histórica autorizada tras reinicio, separada de la operación de crédito. Probar concurrencia de duplicados y carrera revocación/feedback, asegurando que la auditoría no reabra ni vuelva a ofrecer la ruta.
