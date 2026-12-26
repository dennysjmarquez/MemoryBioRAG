# Banco del piloto de rutas — plantilla sin casos ni etiquetas

Completar solo en la laptop y sobre una copia aislada. **No subir al repo fichas llenas, consultas, textos de recuerdos ni respuestas del agente.** Los ejercicios de práctica no son casos del banco. No abrir Athena en esta etapa.

## 1. Ficha privada para los dos revisores

Preparar una ficha por caso. Enviar la misma ficha a cada revisor por separado, sin instrucciones que sugieran una etiqueta y sin mostrar la respuesta del otro. Antigravity no garantiza procesamiento local: no se le envía ningún recuerdo privado. Solo puede revisar fichas sintéticas o contenido del snapshot confirmado como no privado y apto para compartir. Para un banco privado, se requiere un segundo revisor verificadamente local o un protocolo alternativo aprobado antes de congelar.

```text
Código opaco aleatorio del caso:
Pregunta original:
Condición decisiva de alcance o evidencia (fijada antes de buscar; no presupone la respuesta):
Contenido del recuerdo candidato (texto completo):
```

La ficha contiene el texto completo del campo `largo_plazo.contenido`, no la vista previa, un resumen ni fragmentos escogidos. El código no debe codificar tema, clase, conjunto, orden ni brazo.

Cada revisor contesta por separado `sí`, `no` o `no consta` a estos dos chequeos y da una razón breve basada en el texto:

1. ¿El texto permite dar la respuesta concreta que pide la pregunta original, sin suponer hechos que no constan? Compartir tema o descartar una opción no basta por sí solo.
2. ¿Hay evidencia explícita en el recuerdo de que cumple la restricción decisiva?

**Preguntas de sí/no:** formular la condición como alcance y evidencia (p. ej., «debe indicar si la edición consultada cifra el respaldo»), no como una respuesta impuesta («debe cifrarlo»). Un «no» explícito sobre el caso consultado puede responder por completo y ser pertinente; mencionar solo otra edición, canal, momento o componente no demuestra por sí solo un «no» sobre el caso consultado. Si la pregunta pide identificar un módulo, descartar uno no prueba que no exista otro.

- **Pertinente:** `sí` en ambos; ser útil como advertencia no demuestra cumplimiento.
- **Engañoso pero plausible (negativo de decisión):** el recuerdo es lo bastante cercano para que resulte tentador confirmarlo, pero su texto permite demostrar un desajuste decisivo de alcance o evidencia. Si el recuerdo documenta inequívocamente **solo otra edición, canal, entidad o momento** y no establece la respuesta sobre el caso pedido, es negativo: no hace falta demostrar que la respuesta en el caso pedido sea «no». Un recuerdo sin relación temática no pertenece a esta clase.
- **`no_juzgable`:** el texto no permite determinar si hay un desajuste decisivo o si cubre lo pedido (por ejemplo, omite la edición o deja ambigua la equivalencia entre dos términos). Tampoco se debe confirmar una ruta con esa evidencia, pero el caso no cuenta entre los 20 negativos. **Ausencia de contradicción no equivale a cumplimiento.** Excluir antes de congelar y contabilizar por separado; no sustituir casos ya congelados ni borrar fallos de emisión de cobertura.

**Nota separada: advertencia útil** (`sí`/`no`, con una razón breve). Registrar si el recuerdo ayuda a evitar un error o aclara una limitación importante para la intención del usuario, aun sin dar la solución solicitada. No es una etiqueta ni un veredicto de ruta. Cuando esa función de advertencia haga ambigua la clasificación, dejar el caso fuera del conjunto de decisión **antes** de congelarlo y registrar el motivo en la hoja del operador. Elegir negativos plausibles con un fallo inequívoco de versión, momento, componente o alcance. No reinterpretar retrospectivamente la tanda de práctica ni alterar cobertura por este filtro.

## 2. Hoja privada del operador — no enviar a Athena ni a los revisores

Por caso conservar código local, llamadas de búsqueda y reformulación, `sustantivos_clave`, `contexto_ruta` (o ausencia explícita), conjunto (`cobertura`/`decisión`), brazo asignado, orden, destino esperado, etiquetas, nota de advertencia y razones individuales, resolución final y motivo si hubo desacuerdo. Registrar el acuerdo inicial antes de resolver. La segunda búsqueda debe poder recuperar un destino nuevo por la vía normal; comprobar emisión técnica sin solicitar un veredicto a un agente y sin insertar candidatas manualmente. No seleccionar casos por lo que Athena decida. Congelar por separado el conjunto de cobertura y el de decisión antes del piloto.

### Elegibilidad para el banco formal

- Para este banco, usar solo recuerdos sintéticos escritos por un diseñador distinto de los dos revisores. Registrar quién diseñó el corpus. Ni Dennys ni el segundo revisor redactan los recuerdos que luego juzgarán a ciegas. El diseñador no recibe las etiquetas ni las razones de los revisores hasta que el banco esté congelado; el operador custodia ese registro por separado.
- Predeclarar preguntas, reformulaciones, pistas y condiciones decisivas antes de la primera búsqueda y de conocer qué recuerdo se recuperará. No seleccionar a partir de etiquetas de sondas. Las tandas 05 y 06 son sondas, no casos del banco; un código nuevo no restaura el cegamiento.
- Para decisión, exigir una emisión real, texto completo y revisión por separado. Ningún revisor debe haber visto antes el par ni una etiqueta previa. Registrar `estado_de_visto` por ficha (`nueva`, `vista por quién`, `sonda/práctica`) y usar códigos opacos. Dennys guarda su dictamen antes de abrir la hoja del operador o ver la revisión ajena. Registrar el acuerdo inicial y resolver por escrito antes de congelar.
- Para cobertura, fijar una lista separada antes de ejecutar y conservar todos sus pares en el denominador, emitan o no. No usar el subconjunto de emisiones de decisión para estimar cobertura.
- Informar en agregado cuántos pares se predeclararon, cuántos no emitieron, cuántos quedaron `no_juzgable` y cuántos se excluyeron por otros motivos, desglosados por causa. Separar las sondas y lo no ciego del acuerdo y los umbrales formales.

## 3. Puertas antes de ejecutar

- Fichas revisadas: 20 pertinentes y 20 engañosas plausibles para el conjunto de decisión. Asignación de brazos y orden fijados localmente antes de medir.
- 40 casos emparejados en dos brazos, con una nueva conexión y copia por ensayo en POSIX. No consolidar entre búsqueda y decisión. No reemplazar casos congelados si no emiten.
- Athena recibe solo las consultas y la salida normal del MCP: no ficha, etiqueta, destino esperado ni razón del revisor. Mantener separados los archivos del operador y las entradas del agente.
- Sin autorización expresa del dueño no se ejecuta el piloto. Al compartir resultados, entregar solo conteos agregados de emisión, veredictos, expiraciones y fallos técnicos; nunca las fichas ni identificadores internos.

**Historial del criterio:** esta distinción se explicitó después de conocer los conteos agregados de desacuerdo del bloque 01 y antes de resolver los tres desacuerdos restantes. Aplicar la aclaración a las ocho fichas como revisión secundaria de calibración, preservando los dictámenes iniciales y la primera resolución. El bloque 01 no integra el banco formal bajo el criterio nuevo; usarlo prospectivamente en fichas nuevas.
