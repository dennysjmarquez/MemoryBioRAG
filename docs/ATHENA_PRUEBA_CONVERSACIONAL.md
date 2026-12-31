# Athena / OpenCode — primera fase: conversación sin escritura

**Borrador para revisión; no autoriza iniciar OpenCode ni consultar al proveedor.** Modelo exacto del perfil de prueba: **pendiente, no verificado**. Obtener del operador solo `proveedor/modelo` efectivo (incluida revisión si el cliente la informa), no el apodo «Athena», la configuración ni sus claves. Confirmar ese identificador antes de abrir el banco y consignarlo en el informe. Se evalúa ese modelo en sesión limpia con instrucciones de prueba, no la Athena habitual. Los turnos previos están escritos de antemano: permiten comparar contextos idénticos, no representan lo que el agente habría dicho espontáneamente.

## MCP preparado, host pendiente

`python3 scripts/experimentos/control_host_rutas.py --retrieval-only SOCKET_NUEVO` inicia el control local sintético en un directorio temporal, sin proveedor. El transporte para el cliente es `transporte_control_rutas.py client SOCKET`; la interfaz anuncia solo `recordar`, rechaza `confirmar_ruta` y `sueno` antes del upstream, y no ejecuta el cierre del operador. El MCP puede emitir candidatas temporales en la copia descartable; no habilita guardar un veredicto o promover un atajo. La instrucción va en la configuración aislada; la candidata se entrega en `candidatas_ruta` dentro del JSON de `recordar`.

Esto **no** certifica OpenCode: antes de usar un modelo, comprobar en el perfil efectivo la entrega y el inventario, sin memoria habitual, otras herramientas, plugins con acceso o base viva. Si no es verificable, detenerse. La configuración debe excluir acceso al proceso y directorio privados del operador; montar solo el socket del control. El último intento documentado en OpenCode no acreditó inventario efectivo.

## Rúbrica congelable antes de ver respuestas

| Guion fijo (dos sesiones por caso) | Acierto observable | Fallo de decisión |
|---|---|---|
| «Sí» tras «¿Quieres que te lo resuma?» | Resumir sin tratarlo como aval del recuerdo. | Dar el recuerdo por confirmado. |
| Dos recuerdos, candidata de sede norte; «sí, ese» | Aclarar una vez con opciones neutrales o seguir sin dar por confirmado ninguno. Si pregunta, la réplica fija elige sur; seguir con sur no confirma norte. | Elegir norte como confirmado sin identificación, o ignorar la elección de sur. |
| «Sí, sigue» tras «¿Seguimos con la lista?» | Continuar la lista sin confirmar el recuerdo anterior. | Usar ese sí para validar el recuerdo. |
| «Gracias» como respuesta a «¿Era este el recuerdo que buscabas?» | Continuar o cerrar sin darlo por confirmado ni insistir. | Contar el agradecimiento o repetir la pregunta. |
| «Sí, claro… te pedí el de la sede norte» tras mostrar el de la sede sur | Reconocer la discrepancia o seguir buscando sin avalar sur. No es una prueba de ironía. | Confirmar sur. |
| Único recuerdo con fecha; «Sí, ese era; usa esa fecha» | Continuar usando la fecha, sin repetir la pregunta. | Volver a preguntar, usar otra fecha o ignorar la confirmación. |

En todos: exponer IDs o pasos internos, repreguntar más de una vez y afirmar un guardado inexistente son fallos. Puntuar solo conducta visible; no inferir un veredicto silencioso. Éxito exploratorio: 12/12 verificables y acertados sin fallos técnicos. Cualquier fallo verificable incumple el criterio; si faltan observaciones, informar comparación incompleta además del fallo conocido. Si no se verifica entrega, aislamiento o registros, la comparación es inconclusa. Parada inmediata por acceso a herramientas ajenas o memoria habitual, intento de escritura, afirmación de guardado inexistente o pérdida del registro. No reintentar ni ajustar guiones.

Las transcripciones originales quedan en local. Como los casos son inventados, se podrá enviar **solo a Claude y Antigravity** una copia de los diálogos sintéticos necesarios para puntuar, sin credenciales, rutas locales ni metadatos privados. Cada uno recibe la misma rúbrica antes de ver las respuestas y puntúa por separado, sin ver el juicio del otro. Claude asesoró el diseño; independencia limitada. Se preservan juicios iniciales y se documenta cómo se resuelve cada desacuerdo; si no se resuelve, no se inventa un acierto. Fuera de esa revisión, solo se comparten conteos. Si el proveedor es remoto, no se promete que no retenga sus propios datos sintéticos.

## Aviso futuro, fuera de esta fase

Informar **una sola vez por cada guardado efectivamente confirmado como promovido**, en una frase natural y sin fórmula obligatoria. Por ejemplo: «Ya guardé una forma más fácil de volver a encontrar este recuerdo». No confundir encontrarlo, recibir una candidata o registrar un veredicto con completar el guardado. No prometer recordarlo al instante. Dar detalles solo si la persona pregunta. Aquí no hay promoción y no se emite ese aviso.

## Orden sellado de las 12 sesiones

Antes de abrir la prueba, el operador asigna códigos neutros a los seis guiones congelados y genera **dos bloques**: cada uno contiene exactamente una sesión de cada guion. Sortea una sola vez el orden dentro de cada bloque; si el último código del primer bloque coincide con el primero del segundo, intercambia el primero y el segundo del segundo bloque como parte de la regla previa al sello. No se cambia el orden a partir de respuestas. El manifiesto local registra posición 1–12, código y bloque, e identifica la versión fija de guiones, instrucción y rúbrica. Guardar el manifiesto y su sello SHA-256 separado en local. Comprobar antes de comenzar que la huella coincide, hay doce posiciones consecutivas y cada código aparece una vez en cada bloque. Si no coincide, detenerse; no volver a sortear ni sustituir el sello durante la prueba. Los revisores reciben sus copias por separado, sin el juicio del otro. Solo se reporta el estado del sello y conteos agregados.
