# Piloto de rutas provisionales: guía del operador

Código validado: `03dfe358ab4dbb3ee803973934bafab1113a07e4`. En el PR #57, `bbb174e8` solo actualiza artefactos de métricas respecto de ese código. Esta función experimental es para una copia aislada; no requiere actualizar el agente habitual.

## Preparación

Desde el checkout del candidato, usa un respaldo SQLite consistente y un directorio de destino nuevo, fuera del repositorio. Nunca uses la base viva como entrada del piloto.

```sh
python -m core.route_pilot_copy preparar "$RESPALDO" "$COPIA"
python -m core.lifecycle --db "$COPIA/rutas-piloto.db"
```

Comprueba restauración, esquema, integridad y claves foráneas. Configura solo el MCP de prueba para arrancar con `python -m core.mcp_server.server --stdio`, con `BIORAG_PATH` apuntando a la ruta absoluta de `rutas-piloto.db`, `BIORAG_RUTAS_MODO=sombra`, `BIORAG_RUTAS_CORRECCION=1` y `BIORAG_RUTA_PROVISIONAL=1`. Deja sin definir `BIORAG_RUTA_APORTE_REFERENCIA` y `BIORAG_RUTAS_PERMITIR_PROMOCION_EN_COPIA`. Verifica el commit efectivo, la base del proceso y que el catálogo incluye `registrar_ruta_provisional` y `evaluar_aporte_ruta`. Mantén desconectado el MCP habitual de la sesión de prueba para evitar escrituras cruzadas.

## Instrucción de sesión para el agente

> Tu propósito es ayudar a la persona a volver a un recuerdo que reconoce como suyo. Busca con `recordar` y conserva las referencias de intentos del mismo objetivo. Cuando la persona confirme inequívocamente el recuerdo en su propio mensaje, registra la referencia de la respuesta que realmente lo mostró y, en `intentos_previos`, las referencias de los intentos fallidos anteriores del mismo objetivo. Pasa referencias, no textos. Anuncia el guardado solo con el recibo `guardada_en_observacion`. Si el resultado vino por `aporte_ruta`, evalúa esa entrega en lugar de registrar otra ruta. Deja la habilitación y el apagado al operador y limita las escrituras al MCP de la copia.

La sesión y las referencias, los destinos mostrados y las operaciones efectivamente registradas son comprobaciones del servidor. Que varios intentos buscaban lo mismo y que la persona confirmó son declaraciones del agente sobre la conversación, no hechos autenticados por el servidor. No confundas el contenido de un recuerdo con un mensaje de confirmación.

## Registro, aporte y apagado

1. Conserva la `ruta_provisional.referencia` de la consulta fallida; luego reformula sin cambiar de objetivo. Cuando aparezca el destino por búsqueda normal o cortical y la persona lo confirme, llama a `registrar_ruta_provisional` con el concepto exacto, la referencia exitosa y `intentos_previos` ordenados antes de ella. Las referencias caducan a los 300 segundos y no sobreviven al cierre de la sesión. Si caducan, reproduce los intentos de forma explícita; no los inventes. No fabriques un fallo si acertaste a la primera: puedes registrar, pero sin un intento fallido enlazado no se puede demostrar este rescate.
2. Reinicia solo el MCP de prueba con `BIORAG_RUTA_APORTE_REFERENCIA` igual a la referencia persistida del recibo. Repite la pregunta fallida sin agregar la pista exitosa. El rescate se acredita a la ruta solo si aparece `aporte_ruta` con `tipo: introdujo` y el destino correcto; una recuperación normal o cortical no cuenta como aporte.
3. Ante una confirmación o rechazo explícito de la entrega, `evaluar_aporte_ruta` recibe `referencia_aporte`, `recuerdo` y `veredicto` (`acierto` o `rechazo`). No crea ni refuerza una ruta y no la pausa ni la revoca.
4. Quita la referencia habilitada y reinicia para comprobar que desaparece `aporte_ruta`. Para apagar también el registro y las herramientas, pon `BIORAG_RUTA_PROVISIONAL=0`. Deshabilitar no borra ni revoca. Este prototipo carece de revocación individual soportada; `core.route_pilot_copy revocar` corresponde al flujo anterior. Ante una anomalía, detén el MCP de prueba, conserva los recibos y, si hace falta, parte de otra copia. No edites SQLite para simular una revocación.

## Evidencia de cierre y límites

- Arena, clon Git real, snapshot oficial `qa_escape_qcr_20260811.db`: suite integral salida 0, 1448 pruebas y 105 subpruebas; Gate 921 casos, Recall@5 100 %, Recall@1 93,03 %, MRR 0,957, falsos positivos 0/40. Provisional apagado, modo `off`, correcciones existentes encendidas y sin permiso de promoción. Snapshot intacto.
- Arena, MCP real en sombra sin referencia habilitada: salida 0; apagado implícito y explícito dieron el mismo catálogo y respuesta byte a byte en la consulta probada. Encendido añadió únicamente las dos herramientas nuevas y `ruta_provisional`; no hubo `aporte_ruta`.
- Piloto local en copia: confirmación humana real, recibo de registro, rescate por `aporte_ruta` en otra sesión y desaparición del aporte al apagarlo. El operador también reportó escrituras auxiliares en la memoria habitual: no fueron parte de la prueba de rutas y no se debe describir la sesión completa como de solo copia.
- El lector estricto rescata variantes de escritura; la evidencia de transferencia por paráfrasis sigue limitada (1/6 en los dos juegos reservados). No se ejecutó el ensayo semántico. Consulta [la regla y su validación](RUTAS_PROVISIONALES_VALIDACION.md) para las distinciones y límites del comparador.
