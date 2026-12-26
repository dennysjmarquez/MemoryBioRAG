# Diseño para revisión — captura local y consentida de rutas

**No iniciado.** No modifica el motor, la salida, el ranking, el aprendizaje
ni la revocación. No crea rutas para obtener datos. El inventario anterior
fue cero; si sigue en cero, se informa falta de oportunidades, no se simulan.
No reabrir bancos, no reutilizar datos expuestos y no incorporar este registro
a la memoria de BioRAG. Es observación, no un v2 confirmatorio.

## Consentimiento y límites

Opt-in explícito del propietario antes de iniciar; apagado por defecto.
Acordar ámbito local, duración, acceso, borrado, qué propuestas se pueden
revisar y qué se exporta. Solo sesiones/agentes que el propietario habilite.
Parar y eliminar el registro local si retira el consentimiento. No iniciar
si no se puede correlacionar sesión y consulta sin nuevo contrato MCP. No
habilitar exposición de sugerencias ocultas, rutas ni herramientas nuevas
para producir etiquetas. El protocolo no autoriza abrir o modificar la base
activa fuera del uso normal; auditorías de inventario en copia consistente.

## Eventos y atribución

Registro auxiliar privado, append-only durante la ventana, con permisos 0700
para el directorio y 0600 para el archivo. Esquema versionado: hora UTC, tipo,
id opaco de evento, campaña, agente/sesión/tarea opacos si verificables, y
referencias de correlación. Derivar claves opacas locales con HMAC y secreto
por campaña; no registrar texto, contenido, vector, motivo libre, rutas de
archivo ni IDs originales. No subir el registro ni su secreto.

| Evento | Cuándo se emite | Campos mínimos adicionales |
|---|---|---|
| `route_created` | Tras confirmar la transacción normal que crea la ruta | Clave de ruta y destino; tipo de origen manual o acción explícita |
| `proposal` | Tras superar los guardas vigentes | Id de consulta y propuesta, ruta y destino opacos, exposición `visible` u `oculta`, métricas de solo observación o motivo de indisponibilidad |
| `proposal_label` | Decisión explícita vinculada a esa propuesta, o al cerrar su plazo sin decisión válida | Id de propuesta; `accepted`, `rejected` o `unlabeled`; origen de etiqueta y motivo codificado si falta atribución |
| `route_revoked` | Tras confirmar la transacción de revocación | Clave de ruta; referencia de creación si fue observada |
| `route_lookup_error` | Una consulta devuelve `trazabilidad.rutas_correccion.estado = error_lectura` | Id opaco de consulta y código fijo `error_lectura`; sin detalle de excepción |

Contar este estado por separado de `sin_coincidencia`: es una lectura no
evaluable, no evidencia de ausencia de rutas ni una propuesta sin etiqueta.
No incluirlo en denominadores de lecturas evaluables o propuestas; publicar
solo el conteo agregado de fallos. Esto no activa el observador ni reabre la
puerta de inventario.

No emitir creación/revocación por cambios no confirmados. Deduplicar por
propuesta y destino en una consulta; permitir varias rutas de soporte sin
contar la misma propuesta dos veces. Distinguir rutas preexistentes de altas
observadas. No reconstruir eventos previos ni aplicar feedback artificial.

Una aceptación/rechazo exige decisión explícita con atribución inequívoca.
El `feedback util` normal solo puede servir si se puede vincular al recuerdo
mismo, la tarea y el evento; no deducir aceptación por silencio, por haber
mostrado el recuerdo o por usar un vecino. Para una propuesta oculta, el
feedback tras recuperación independiente se registra como **utilidad
observada por otra vía**, no como aceptación de la propuesta. Si no hubo
esa recuperación, un rescate potencialmente exclusivo queda sin etiqueta
por feedback. Una revisión offline autorizada y separada puede dar un juicio
de pertinencia, no utilidad causal; publicar ambos tipos por separado.

## Dos observaciones sin efecto en la búsqueda

1. **Similitud latente consulta–destino.** Coseno de dos vectores ya
   disponibles del **mismo** espacio y versión, ambos finitos y de norma no
   nula, con identidad vigente del original. Registrar escalar, versión y
   disponibilidad, nunca vectores. Si la ruta de uso normal no tiene esos
   vectores en caché, el registro marca `unavailable`; no entrenar, generar
   embeddings, hacer llamadas externas ni calentar un índice desde la
   consulta. No sustituir este campo por Jaccard o por score base.
2. **Cobertura de consulta normalizada por la consulta.** Con `route_cues`
   sobre los primeros 1024 caracteres de la consulta, dividir el número de
   pistas únicas presentes en el texto léxico del original entre el número
   total de pistas únicas de la consulta (registro `numerador/denominador`).
   Usar solo pistas del original ya disponibles en lectura autorizada; si
   falta evidencia, marcar `unavailable`. Consulta sin pistas: no evaluable.
   No usar la longitud del documento en el denominador ni sumar múltiples
   coincidencias de una pista. Esto evita la penalización de la unión de
   Jaccard, **no** elimina el sesgo de que textos largos ofrecen más lugares
   donde coincidir. Registrar por separado cuánto original se examinó,
   con presupuesto fijo de hasta 1024 caracteres, sin ventanas seleccionadas
   por el resultado.

Las observaciones nunca se usan para decidir propuesta, orden, aceptación,
revocación o refuerzo. Calcular fuera del camino crítico sobre evidencia ya
capturada de forma acotada y efímera; si no se dispone, omitir. No persistir
texto ni capturar más del necesario para intentar recuperar un dato faltante.

## Implementación mínima propuesta y verificación previa

Observador local opt-in en los puntos de commit de ciclo de vida y de
propuesta, más un receptor local de decisiones explícitas. Cola acotada con
conteo de pérdidas, fallo del observador sin alterar respuesta ni transacción
normal. No hace falta cambiar CLI/MCP público ni enviar nada a un cliente
concreto. Deducir disponibilidad de los vectores tras inspeccionar el cableado
real antes de implementar ese campo. No iniciar hasta comprobar en copias y
fixtures técnicos: rollback sin evento, opt-out, paridad de página y traza
pública, revocación, aislamiento entre tareas, caducidad de etiquetas, falta de
vectores y cola saturada. No son otro banco sintético de eficacia.

**Propuesta de cierre** (a fijar antes de activar): hasta 28 días, máximo
2.000 consultas elegibles por orden natural y hasta 30 minutos para resolver
atribución posterior al último evento. Detener antes ante fuga, deriva de
salida, atribución no fiable o retiro del consentimiento. No extender por
pocos casos. Exportar solo agregados con denominadores: altas, bajas,
propuestas por consulta, visibles/ocultas, aceptadas/rechazadas/sin etiqueta,
juicios offline aparte y métricas disponibles/ausentes. Mostrar distribuciones
por tipo de etiqueta sin afirmar causalidad ni confundir silencios con errores.
Borrar eventos y secreto tras consolidar los conteos; si hubo revisión offline
consentida, como máximo siete días después del cierre. No iniciar ninguna
captura hasta revisar este diseño y fijar consentimiento y versión.

## Tres precisiones para aprobación antes de implementar

### 1. Volumen mínimo y cierre

En la ventana propuesta de 28 días no se amplía el plazo por falta de datos.
Para analizar pertinencia se requieren **al menos 30 juicios válidos** dentro
de la muestra primaria de 50. Para analizar por separado el feedback
explícito se requieren **al menos 20 propuestas etiquetadas válidamente**
por esa vía; no completar un denominador con etiquetas de la otra vía.
Si no se alcanza el mínimo correspondiente, el dictamen es **«sin volumen
suficiente; se detiene y se documenta»**. Publicar solo conteos descriptivos
(incluidos sin etiqueta y causas de indisponibilidad); no inferir precisión,
utilidad, generalización ni ajustar rutas. Aun si ambos mínimos se cumplen,
la observación no prueba utilidad causal.

### 2. Fuente principal: revisión offline ciega

Después del cierre, sortear **50 propuestas únicas** uniformemente y sin
reemplazo del conjunto local elegible, con orden por id opaco de evento y
semilla fija `217036`, antes de ver resultados o mediciones. Si hay menos de
50 propuestas, no sustituir el sorteo por una muestra variable para obtener
una conclusión: cerrar por volumen insuficiente y reportar el total.
Una persona autorizada por el propietario juzga localmente cada propuesta
como `pertinente`, `no_pertinente` o `no_juzgable` usando la intención de la
tarea y el recuerdo original que estén disponibles y autorizados por vías
existentes. No verá similitud latente, cobertura ni feedback, ni si se
mostró la propuesta. Si falta evidencia, no inferir la intención ni añadir
telemetría; marcar `no_juzgable`, sin reemplazo. La pertinencia se publica
como agregados de la revisión ciega, con denominador juzgable y cobertura
sobre 50. El feedback explícito se informa aparte, sin combinar denominadores.
Esto reemplaza el carácter secundario de la revisión offline descrito arriba.

### 3. Vías de creación existentes y expectativa a 28 días

En esta rama, si se instala y habilita el canal local, hay dos vías:

- Manual, en CLI: `biorag rutas confirmar <recuerdo> --fallo ... --exito ...
  --contexto ...`. Es confirmación explícita del operador; exige recuerdo
  activo y contexto independiente, y persiste al confirmar la transacción.
- Latente, en MCP stdio local: dos consultas de enseñanza del mismo agente
  y contexto dejan candidatos recién recuperados. Un **`vincular` nuevo**
  que identifica inequívocamente uno de ellos marca la acción; `sueno`
  consolida la ruta dentro de la ventana de cinco minutos si siguen válidos
  el original, su sello y los guardas. No crean rutas una consulta aislada,
  el silencio ni `feedback util=True`. Estas son vías existentes en el código,
  no una afirmación de que estén en uso en la instalación operativa.

El inventario de `2026-12-11T02:48:58Z` registró **0 confirmadas no revocadas
 y 0 utilizables**. No hay una tasa medida de altas naturales. Para planificar
28 días, la expectativa conservadora **sin altas naturales observadas es 0
rutas utilizables y 0 propuestas**; no es predicción estadística ni prueba
de que no pueda aparecer una. No se crearán rutas para el estudio. Antes
de montar el observador, comprobar en una copia consistente posterior si el
uso normal produjo altas o dejó rutas utilizables. Si la expectativa sigue
en cero, mantener **no activable** y no montar el observador.

**Estado de autorización:** pendiente de confirmación de las tres precisiones
por el propietario. No implementar, instrumentar ni activar antes de ella.

## Autorización y puerta de inventario

El propietario de la solicitud confirmó las tres precisiones de `686b4c9`.
La autorización actual es **solo para repetir el inventario en una copia
SQLite consistente nueva**; no autoriza instrumentar ni activar la captura.
Verificar el esquema y `quick_check`, y contar en el ámbito local las rutas
confirmadas no revocadas y, entre ellas, las que apuntan a un original activo
con sello vigente. Registrar solo fecha UTC de la copia, estado de las
comprobaciones y ambos conteos. Si no se puede verificar, indicar «no
evaluable», no cero. No usar la copia del inventario anterior ni consultar
la base activa desde el auditor.

- **0 utilizables:** registrar «sin oportunidades», no montar el observador,
  no crear rutas para el estudio y esperar altas de uso normal.
- **Más de 0 utilizables:** avanzar con pruebas previas aisladas del diseño.
  No activar sin confirmación posterior y consentimiento explícito del
  propietario. Ni la confirmación del diseño ni el inventario sustituyen ese
  consentimiento.

### Inventario nuevo: sin oportunidades

El operador local informó que la copia nueva de `2026-12-12T10:43:33Z`,
hecha por SQLite Backup API con fuente de solo lectura, pasó verificación
de esquema, `quick_check` e `integrity_check`. Inventario del ámbito local:
**0 rutas confirmadas no revocadas y 0 con original activo y sello válido**.
Decisión: **sin oportunidades; no activable**. No montar el observador, no
crear rutas para el estudio y no iniciar la captura. Esperar altas de uso
normal; no programar otro inventario sin un motivo nuevo.
