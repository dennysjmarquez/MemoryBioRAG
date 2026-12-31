# Prerregistro exploratorio: banco de desarrollo de rutas

**Antes de generar o inspeccionar datos.** El reloj v2/v2.1 no arranca.
Este banco no confirma utilidad real ni autoriza cambios de producción.
No usar casos, consultas, objetivos, negativos ni resultados del v1 como
insumos. Una auditoría local de exclusión puede usar sus huellas solo para
impedir el solape, no para generar o elegir casos.

## Cuatro brazos en total, incluidos el control y los candidatos

1. **Actual**: comportamiento existente, incluida la exclusión del Top 5.
2. **C50**: cobertura de al menos 1/2 de una formulación.
3. **C67**: cobertura de al menos 2/3 de una formulación.
4. **Repetición R90**: similitud de edición normalizada de al menos 0,90 con
   la consulta fallida registrada; calcular `1 - distancia Levenshtein /
   max(longitudes)` sobre secuencias de `words()` recortadas a 1024 caracteres
   por entrada, no cadenas vacías, y exigir además los guardas vigentes.

C50/C67 usan la definición del v2: pistas únicas, por formulación, sin sumar
contexto o reformulaciones; política aplicada antes de votos y ambigüedad.
R90 filtra la evidencia de cada ruta antes de votos y no sustituye contexto,
autorización ni vigencia. Los cuatro operan sobre los mismos estados y
presupuestos. Predicción: cobertura y repetición reducen errores a costa de
aceptar menos paráfrasis; R90 pierde más en consultas alejadas de la fallida.

Las seis políticas solicitadas no caben en cuatro brazos. Se reserva el
cuarto a repetición por ser una hipótesis diferente de cobertura. **Top-K**
se mide por estratos (posición 6–10, 11–20, fuera de Top 20; Top 5 excluido),
no como filtro operativo. **Mostrar siempre para confirmar** no es un brazo:
se registra el costo hipotético de confirmación, no se expone nada al usuario.
Probar ambas políticas como brazos requeriría otro prerregistro y otro banco.

## Generación, etiquetas y división

- Primero, sintético: factorial de 4 niveles de vocabulario compartido
  (25/50/75/100 % planeados), 3 posiciones de pista (inicio/medio/final),
  3 niveles de reformulación (literal/cambio local/paráfrasis sin el ancla
  directa) y 2 densidades (2/8 vecinos). Cinco familias independientes por
  celda: **360 pares**, cada uno con consulta positiva y negativo plausible.
  Semilla fija `217031`; publicar generador y orden antes de la ejecución.
  Documentar niveles realizados y desviaciones, sin reasignar según resultados.
- Separar por familia: tres réplicas de cada celda para desarrollo (216),
  dos para comprobación interna sellada (144). No compartir plantillas de
  familia, documentos ni objetivos. Fijar archivos y huellas antes de evaluar.
- Variante local posterior: copiar SQLite consistentemente, trabajar sobre
  derivados y tomar hasta **360** pares nuevos verificables de recuerdos
  reales, en orden determinista por grupo/ID estable. Congelar etiquetas y
  consultas antes de evaluar rutas. Mantener grupos de un mismo tema/fuente en
  una sola división por hash estable (60/40); mínimos: 120 y 80 pares válidos.
  Si faltan, reportar alcance parcial sin elegir regla para ese corpus.
  No exportar textos, IDs, ejemplos, huellas privadas ni logs.
- Elegibilidad: comprobar **solo búsqueda base**, sin rutas ni cortical,
  mismo Top 5 y pistas: objetivo ausente en consulta inicial, presente en
  reformulación y ausente en la reservada. Etiquetas de objetivo exacto y de
  negativo se fijan sin observar propuestas. N1/N2 del protocolo v1 se
  referencian como método, no como datos: proximidad temática, otro objetivo
  activo y verificable, contexto utilizable; nunca elegir por emisión.
- Vecinos: búsqueda base por contexto fijo, Top 20, primeros K objetivos
  activos, distintos del objetivo, deduplicados en orden base (K=2 u 8 según
  celda; K=8 en variante local). No rellenar con vecinos elegidos a mano.
  Si no hay suficientes, registrar déficit. La plausibilidad del negativo
  se verifica antes de mirar rutas; cercanía automática sola no es etiqueta.

## Reporte, selección y parada

Por brazo: aciertos de objetivo exacto sobre positivos con fallo base,
negativos con sugerencia equivocada sobre negativos plausibles, pérdidas de
aciertos pareadas, abstenciones y tablas 2×2. Curvas por cada nivel de
vocabulario, posición, reformulación, densidad y rango base; mostrar N de cada
punto (celdas locales <10 se agrupan en insuficientes). Costos hipotéticos por
100 pares: `1 × emisiones a revisar + 5 × negativas erróneas + 2 × aciertos
base-regla perdidos` (la última referencia es el brazo Actual). No son costos
humanos medidos. Verificar página base intacta en todas las comparaciones.

En desarrollo solo puede avanzar un candidato que reduzca errores ≥25 %
relativo y conserve ≥90 % de los positivos acertados por Actual, sin nuevos
negativos erróneos ni deriva base. Exigir al menos 10 errores y 10 aciertos
de Actual para interpretar. Elegir el menor costo, empatando C50, C67, R90 en
ese orden. Abrir la comprobación interna una sola vez; el candidato elegido
debe repetir los mismos mínimos. Reportar los cuatro brazos sin sustituir
al candidato si falla. Analizar corpus sintético y local por separado; no
combinar proporciones ni llamar «confirmatorio real» al conjunto sellado.

Parar al completar el banco fijo o si falla una condición del entorno, de
paridad, aislamiento o separación. No agregar pares para salvar la decisión,
ni abrir la división sellada si no hay candidato. Si falta evidencia, cerrar
como no concluyente; si hay evidencia y falla el criterio, no hay candidato.
No iniciar variante local hasta verificar el ejecutor y completar la fase
sintética. Nada se fusiona ni cambia de valor por defecto.

## Adenda previa a datos: representatividad y sensibilidad

**Solape real como ponderación, no como etiqueta.** En copia local, entre los
primeros 360 objetivos activos no expuestos ordenados por ID estable, obtener
vecinos por el mismo Top 20 de contexto fijado antes de medir. Usar Jaccard
entre `route_cues` de los primeros 512 caracteres de cada original y su
primer vecino válido. Agrupar en `[0,.375)`, `[.375,.625)`, `[.625,.875)`,
`[.875,1]` (nivel sintético más cercano; empate al superior). Registrar
conteos por nivel, objetivos sin vecino y pares no medibles. Aplicar esos
pesos marginales a las tasas sintéticas de cada nivel, conservando balance
sobre los otros factores; publicar también los resultados sin ponderar.
No imputar niveles con datos faltantes ni renormalizar celdas ausentes para
obtener un ganador. Si falta un nivel con peso positivo, solo reporte
parcial ponderado; la decisión primaria sigue siendo la comparación
balanceada ya fijada. Los pesos no estiman la distribución conjunta.

**Costos.** Además de la combinación primaria `(1,5,2)`, reportar
`(1,2,2)`, `(1,10,2)`, `(1,5,1)` y `(1,5,5)` para revisión, negativo erróneo
y pérdida de acierto, respectivamente. Mostrar si cambia el orden; no cambiar
el candidato elegido por el costo primario. No interpretar como costos reales.

**Consultas locales.** Reutilizar solo historial no expuesto con dos
consultas reales de la misma tarea, evidencia de objetivo exacto y contexto
previo verificable. Conservar literalmente primera consulta y reformulación.
El operador redacta una sola reservada mirando el original y la intención,
no resultados del buscador: conservar el dato pedido, cambiar la redacción y
no copiar una frase identificadora del recuerdo. La negativa se toma de una
consulta histórica de otro objetivo activo entre los vecinos mecánicos, con
N1/N2 y orden cronológico allí fijado. Si no existe, marcar déficit. Sellar
consultas, intención, contexto y etiquetas antes de las comprobaciones base.
No editar una consulta tras ver su página. Usar solo conteos al exportar.

**Frecuencia observada de repetición.** En historial local parseable y no
expuesto, contar consultas fallidas con evidencia de objetivo ausente y, por
separado, cuántas tienen una consulta posterior de la misma tarea en ≤60 min
con R90. Cada fallo aporta como máximo un caso; incluir repeticiones exactas
y declararlas también por separado. Reportar numerador y denominador,
casos sin tarea verificable y huecos de parseo; no contar como «sin repetición»
los casos cuyo horizonte no esté cubierto. Es alcance potencial, no precisión
ni motivo para reajustar R90. No se envían consultas o identificadores.

## Ejecución sintética y parada

Desde la raíz, con las dependencias del proyecto instaladas:

```bash
OPENBLAS_NUM_THREADS=1 python scripts/experimentos/evaluar_banco_desarrollo_rutas.py > informe-sintetico.json
```

El generador cubre 72 celdas con 5 réplicas (360 pares); la prueba de
estructura verifica 216/144 sin solape. El ejecutor genera y evalúa solo
la división de desarrollo hasta que haya un candidato. Usa microcorpus
SQLite descartables por caso y llamadas al buscador base para comprobar
eligibilidad y congelar páginas; ningún brazo cambia esas páginas. Las
rutas sintéticas se suministran al comparador como fixture, no se mide
aprendizaje ni se infieren tasas de uso. El informe conserva niveles
planeados y realizados, curvas y motivos de exclusión. Los resultados
balanceados no incorporan ponderación de recuerdos reales.

Dos ejecuciones consecutivas arrojaron JSON idéntico: 216 evaluados en
desarrollo, 197 elegibles, 19 excluidos porque la segunda consulta no
mostró el objetivo. Actual sugirió el objetivo en 132 positivos y erró
145 negativos; C50 y C67 igualaron ambos conteos. R90 eliminó los 145
negativos erróneos pero conservó 65/132 aciertos, por debajo del 90 %.
**Ningún candidato avanzó y la división sellada no se abrió.** No ajustar
los umbrales sobre este banco ni ejecutar la variante local como parte de
esta comprobación.

## Invalidación del primer instrumento y prerregistro del reemplazo

`0453e23` no informa sobre cobertura: en la formulación fallida, los negativos
realizaron solo 0 y 2/3, y los positivos 0, 2/3 y 1. Los filtros C50/C67
comparten el mismo lado de los cortes para todas esas observaciones; el
solape de documentos no arregla el defecto. Se conserva la corrida como
**instrumento inválido para esa hipótesis**, no como comparación nula.
La división sellada original sigue cerrada y no se abre ni se recicla.

Antes de generar casos, fijamos semilla nueva **217033** y un factorial de
longitudes L=4,5,6 con todos los grados de coincidencia de 0 a L, cruzados
independientemente para positivo y negativo. Cinco familias por celda:
**550 pares** (330 desarrollo, 220 sellados, 3/2 por celda). Incluye negativos
y positivos 1/4 y 2/5 además de puntos a ambos lados de cada corte. Cambian
solo las pistas incluidas de una formulación fallida sintética; la formulación
exitosa usa pistas disjuntas de ambas consultas de evaluación. Objetivo y
vecinos tienen contexto compartido; los negativos piden un dato del vecino.
La posición y densidad rotan por celda y réplica; no son el factorial primario
ni se interpretan causalmente. Los niveles de solape documental se registran
como realizados, no se confunden con cobertura de consulta.

Antes de evaluar políticas, comprobar en cada partición abierta que **cada
celda planeada se realizó con la multiplicidad fijada**, usando la misma
normalización y recorte de la regla. Tras el preflight base, abortar si se
perdió por completo alguna celda o si falta algún nivel en las curvas
marginales. Reportar exclusiones y niveles; no agregar casos ni retocar el
banco. Los cuatro brazos, sus costos, selección y criterio de parada se
mantienen. Ver los datos de desarrollo no autoriza regenerar una semilla.

Ejecutar el reemplazo con `--graded`. En la corrida de desarrollo, la
comprobación de cobertura encontró **110/110 celdas** con tres réplicas
cada una; los **330/330** pares pasaron el filtro base, sin celdas perdidas.
Actual conservó 276 aciertos y cometió 276 errores sobre los 330 pares;
C50 conservó 183/276 y emitió 183 errores; C67 conservó 129/276 y emitió
129 errores; R90 conservó 54/276 y emitió cero errores. Ningún candidato
mantuvo el 90 % de los aciertos de Actual. La división sellada de este
reemplazo tampoco se abrió. Estas tasas pertenecen al factorial artificial,
no describen prevalencia ni utilidad real. No reajustar cortes con el banco.

## Interpretación corregida del factorial simétrico

En `generate_graded`, `form[:p]` y `form[:n]` recorren la misma rejilla
completa e independiente para cada longitud. Con todas las celdas elegibles,
positivos y negativos tienen la **misma distribución marginal** de cobertura.
Como la formulación exitosa no coincide, un corte que solo mira cobertura
admite la misma cantidad de positivos y negativos: C50 **183 y 183**,
C67 **129 y 129**. Esto es una **diagonal nula de capacidad discriminativa
por cobertura** (un caso de estrés sin señal de separación marginal), no
una estimación de la distribución real ni un límite universal. Los recuentos
quedan intactos y la división sellada de ambos bancos anteriores sigue cerrada.

Siguiente experimento: [prerregistro separado](PRERREGISTRO_RUTAS_COBERTURA_Y_CONFIANZA.md),
sin reusar familias ni resultados como parámetros.
