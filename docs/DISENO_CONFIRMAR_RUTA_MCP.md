# Diseño pendiente: confirmar una candidata de ruta en MCP

**Estado:** diseño para después del sello, no implementado ni prerregistrado. El sello actual prueba la señal de `vincular` y no valida esta interfaz. No cambiar ejecutores, banco, umbrales ni corrida. Antes de implementar, revisar resultados, dependencias y autorización; acordar criterios de evaluación antes de medir.

## Por qué y para qué

Al reformular, `recordar` puede detectar que apareció un nodo nuevo, pero no saber si resuelve la pregunta original. Queremos que el agente pueda indicarlo sin molestar al usuario ni inventar un vínculo. `vincular` une recuerdos; `feedback` refuerza o debilita un recuerdo según su utilidad. Se descarta sobrecargar ambas herramientas: sus contratos quedan intactos. La herramienta nueva, `confirmar_ruta`, registra únicamente un veredicto sobre una candidata; no conecta nodos, no cambia pesos y no promueve al instante.

## Un aviso y un dato estructurado, con el mismo vocabulario

En `core/mcp_server/search.py`, `recordar` antepone los avisos de `_warnings` al JSON. Añadir a esa lista, solo cuando se emita una candidata nueva y una vez por ID, siguiendo el estilo español existente: emoji, etiqueta en mayúsculas y acción breve. Conservar los demás avisos, su orden relativo y el separador actual; anexar el nuevo aviso sin sustituir avisos de brecha, fecha u otros. No emitirlo en respuestas donde no haya candidata accionable. **Ninguna llave literal en el prefijo**, incluso si un título contiene llaves: usar un aviso fijo y dejar los datos variables en el JSON. Agrupar los textos en constantes para una traducción futura, sin introducir un sistema de traducción ahora.

> 🛤️ CANDIDATA DE RUTA — AÚN NO APRENDIDA. Revisa si el recuerdo de candidatas_ruta responde tu pregunta original. Si responde, llama a confirmar_ruta con su candidata_id y veredicto confirmar: al consolidar, BioRAG puede aprender a sugerirlo ante una búsqueda parecida. Si no responde, usa descartar. Si no estás seguro, no confirmes.

En el JSON local, `candidatas_ruta` acompaña a `sugerencias_confirmadas` sin alterar el Top 5, sus campos u orden. Cada entrada lleva el ID emitido por el servidor, referencia al recuerdo, consulta original, reformulación y argumentos de llamada para ambas opciones, sin un veredicto preseleccionado. No duplicar el cuerpo del recuerdo ni exportar consultas o IDs a registros, métricas o informes. Las sugerencias ya aprendidas son pistas y **no requieren confirmación**: identificarlo brevemente en los metadatos del suplemento, sin modificar resultados base ni romper consumidores. Repetir los términos `candidata`, `candidatas_ruta`, `confirmar_ruta` y `candidata_id` en el aviso, JSON y descripciones de ambas herramientas. Una pista no es evidencia.

## Contrato de `confirmar_ruta`

- Exactamente dos campos obligatorios: `candidata_id` (cadena opaca, formato y longitud validados) y `veredicto` (exactamente `confirmar` o `descartar`). Rechazar campos extra, faltantes, tipos incorrectos, valores alternativos y coerciones. Sin valores por defecto.
- Validar contra el registro del servidor, no contra texto aportado por el agente: candidata existente y vigente, mismo episodio, mismo agente, misma memoria y mismo nodo observado. La comprobación y el registro deben ser atómicos. Repetir el mismo veredicto no duplica efectos; un veredicto distinto para un ID ya resuelto se rechaza. Un ID ajeno se trata como no disponible, sin revelar si existe.
- `descartar` cierra la candidata sin penalizar el recuerdo. `confirmar` registra la señal para `sueno`; el motor aplica las guardas vigentes y puede abstenerse. Una ruta promovida se ve en `rutas listar` y se puede quitar con `rutas revocar`. No cambiar las búsquedas base, `feedback`, `vincular` ni los umbrales.
- Respuestas claras: estado estructurado para el cliente y texto breve al estilo de los avisos, sin llaves en el prefijo. Error: qué falló, valores válidos y siguiente acción, sin eco de consultas ni datos de candidatas ajenas. Si MCP rechaza el esquema antes del handler, conservar el error visible del protocolo y probarlo; no prometer que ese error externo tenga nuestro formato. Éxito: «✅ VEREDICTO REGISTRADO — La ruta aún no está aprendida; se decide al consolidar». Descarte y repetición indican expresamente que no hubo aprendizaje nuevo.

## Verificación antes de activar

- Casos separados para ID omitido, mal formado, inexistente, ajeno por agente, episodio o memoria, vencido; veredicto omitido, tipo inválido o valor no permitido; campo extra; repetición y conflicto de veredictos. Verificar cero cambios ante rechazos y cero duplicación ante repetición, incluso en llamadas concurrentes.
- Compatibilidad: con y sin otros avisos (brecha y fecha incluidos), prefijo sin llaves y JSON extraíble desde su primera llave; aviso una vez por ID; rutas aprendidas sin solicitud de confirmación; sin cambios de Top 5, campos, orden, `feedback` ni `vincular`.
- Mecanismo, en copias y casos nuevos: candidata correcta, descarte y reformulación sin confirmar. Medir promoción, rescate ante consulta reservada, revocación, deriva y sugerencias indebidas. Incluir una candidata engañosa técnicamente válida confirmada por error: si se promueve, contar falso aprendizaje. Validar el ID no demuestra pertinencia semántica.
- Usabilidad con agentes reales: mezclar candidatas pertinentes y engañosas con etiquetas fijadas previamente. Contar confirmaciones correctas, confirmaciones falsas, descartes correctos y omisiones por separado. Solo resultados agregados. Comparar si el aviso ayuda sin inducir confirmaciones por inercia; no inferir adopción a partir del banco provocado.

Si se autoriza y termina el trabajo, documentar en README y MCP con un ejemplo y una figura: búsqueda → candidata → veredicto → sueño → promoción o abstención → revocación. Explicar qué resolvió, fallos, límites y resultados, enlazando protocolo y conteos. Mantener separado lo probado con `vincular` de lo probado con `confirmar_ruta`.
