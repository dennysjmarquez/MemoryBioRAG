# Prerregistro exploratorio: observación oculta de rutas en uso real

**Diseño, no activación.** Independiente del banco de desarrollo y del reloj
v2/v2.1. Excluir casos del v1 y otros expuestos. No se muestran sugerencias,
no se enseñan rutas para el estudio y no se altera ranking, salida, CLI ni
contrato MCP. Requiere autorización explícita para instrumentar uso real.

## Qué se puede medir sin mostrar una sugerencia

En stdio local, calcular la propuesta de la regla actual en las consultas
normales elegibles; guardar el evento en un registro privado separado, no en
la memoria. Una propuesta oculta **solo se puede etiquetar si el mismo
recuerdo aparece después por una vía independiente y recibe feedback
explícito** dentro de la misma tarea. No pedir feedback para provocar una
etiqueta, no mandar la propuesta al agente cliente y no contar ausencia de
feedback como `util=False`. El uso independiente no atribuye el acierto a la
ruta ni demuestra un rescate causal.

Unidad: propuesta de objetivo por consulta, deduplicada por evento y objetivo.
Emparejar localmente por agente/sesión, tarea y objetivo, dentro de 30 minutos
posteriores a la emisión y solo si una recuperación base posterior mostró el
objetivo antes del feedback. Usar el feedback exitosamente registrado más
cercano que cumpla el orden; un feedback no etiqueta más de una propuesta
(asignar a la propuesta válida más reciente). Si no hay identificador fiable
de sesión/tarea, hay atribución ambigua, conflicto o no se vio el objetivo
por otra vía: **sin etiqueta**. No inventar correlación por proximidad sola.

- Precisión observada **entre etiquetadas**: `util=True / (util=True +
  util=False)`, con N e intervalo Wilson bilateral 95 %. No mide precisión
  de todas las emisiones: el feedback falta de manera selectiva.
- Cobertura de etiquetas: etiquetadas / propuestas únicas. Reportar `True`,
  `False`, ambiguas y sin feedback; para todas las propuestas, dar cotas
  descriptivas `[True / total, (True + sin etiqueta) / total]`.
- Reportar tasas de emisión por consulta elegible, errores del observador,
  latencia adicional y controles de página base intacta. Predicción: el
  subconjunto etiquetable será menor que el total; pocas etiquetas cierran
  la observación sin estimación útil, no como cero errores.

## Cambio mínimo de código y compatibilidad

Ya existe un **adaptador experimental opt-in** en
`core/memory/correction_routes.py` que deja intacto el resultado público y
permite reutilizar el cálculo protegido. **No hay modo sombra stdio completo
reutilizable** que oculte la emisión y la una a `feedback util=True`. El
camino actual de `search.py` genera `sugerencias_confirmadas` para el cliente;
no se activa tal cual para este estudio. Tampoco se reutilizan como etiquetas
los experimentos de sombra de otros canales.

Cambio propuesto, aún no implementado: indicador local opt-in por defecto
apagado; reutilizar el cálculo autorizado de rutas y mandar el resultado
solo a un observador local, suprimiéndolo de toda salida y traza al cliente.
Registrar también exposición base y, en el manejador **existente** de
`feedback` (`core/mcp_server/synapses.py`), copiar el booleano únicamente
tras un feedback normal exitoso. No llamar feedback artificialmente ni
cambiar su efecto sobre la memoria. Propagar metadatos internos de sesión y
correlación si ya son fiables; si no se pueden obtener sin cambiar el
contrato público, no iniciar la observación. No añadir tools, parámetros,
HTTP/SSE ni requerir un cliente concreto. El observador falla cerrado y
no impide responder con base.

## Privacidad y cierre

Registro separado con permisos de propietario; correlación local con claves
opacas de campaña, sin consultas, cuerpos ni motivos. Sin exportar eventos o
identificadores; solo agregados. Borrar registro de eventos al consolidar el
informe o al vencer el plazo, lo que ocurra primero, conservando conteos.
Probar primero con datos sintéticos: paridad byte a byte de salida, ausencia
de propuestas en cliente y logs públicos, opt-out, revocación, emparejamiento
inequívoco y error del observador. Sin pruebas no se activa.

Fijar commit y fecha antes de activar. Ventana fija de **28 días desde
activación**, con máximo 2.000 consultas elegibles recolectadas por orden
natural; cerrar al primer límite, dejando hasta 30 minutos para el último
emparejamiento. Parar antes ante fuga, deriva base, fallo de aislamiento o
rebasar el presupuesto de observación (máximo 10 ms adicionales p95 en el
ensayo local previo, sin cola ilimitada). No parar por la tasa observada.
Menos de 20 etiquetas o menos de 20 % de cobertura: **no concluyente**;
conservar conteos y cotas. Aun con más evidencia, el resultado es
exploratorio y no autoriza mostrar sugerencias, fusionar ni publicar.

## Adenda previa a datos: inventario y auditoría del propietario

**Primero, inventario.** En el equipo local, contar sobre una copia
consistente reciente de la base operativa, sin abrir su base activa desde el
auditor: filas confirmadas no revocadas del ámbito local, y cuántas conservan
original activo y sello válido. Reportar solo esos conteos y fecha de la copia;
si el esquema falta, decir «no evaluable», no cero. Si no hay rutas utilizables,
reportar **0** y no iniciar la observación ni crear rutas solo para habilitarla.
Sin ese inventario no hay activación.

**Dos etiquetas, dos denominadores.** `util=True` por recuperación base
posterior excluye por construcción los rescates que sean **exclusivos** de la
ruta durante toda la tarea: no ofrece etiqueta para ellos. Retirar el mínimo
de cobertura del 20 %: no corrige ese sesgo. Mantener mínimo 20 etiquetadas
para estimar la precisión condicionada; informar siempre la cobertura y las
cotas. Aun con cobertura alta, el resultado no representa a todas las
propuestas.

**Muestra aleatoria independiente.** Tras el cierre, y solo con autorización
expresa, el propietario revisa offline hasta 50 propuestas, muestreadas
uniformemente sin reemplazo de todas las propuestas únicas (semilla `217032`,
orden de eventos fijado antes del sorteo). Sin ver feedback o brazo, juzga
según la intención registrada y el original: «corresponde», «no corresponde»
o «no juzgable». No muestra propuestas durante el uso real ni modifica
el feedback. El propietario resuelve localmente los originales y el contexto
ya disponibles; no ampliar la telemetría ni persistir textos para cubrir
faltantes. Reportar tamaño seleccionado, juzgable y sin juicio, proporción
correcta entre juzgables (Wilson 95 %) y cotas sobre toda la muestra. No
sustituir casos no juzgables. Con menos de 20 juzgables, solo conteos y cotas
como resultado no concluyente. Mantener esta auditoría separada del feedback;
puede revisar propuestas sin recuperación base posterior, pero no mide
utilidad causal. El registro opaco queda privado hasta la revisión o como
máximo siete días desde el cierre; luego borrar eventos y conservar agregados.
Esta regla sustituye el plazo de borrado al cierre solo para esa revisión
consentida. La parada temporal y los límites operativos no cambian.

## Inventario y decisión de activación

Inventario informado por el operador local sobre copia consistente del
`2026-12-11T02:48:58Z`, esquema verificado y `quick_check` correcto:
**0 rutas confirmadas no revocadas; 0 rutas con original activo y sello
válido**. Estado: **no activable**. No crear rutas para arrancar el estudio,
no instrumentar el uso real y no iniciar el reloj de observación.
