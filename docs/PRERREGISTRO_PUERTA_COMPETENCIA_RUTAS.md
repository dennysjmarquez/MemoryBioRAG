# Prerregistro exploratorio final — puerta de competencia

**Propuesta anterior a datos.** No ejecutar la captura v2 ni activar rutas,
no abrir sellados anteriores y no usar el banco v1 ni bancos anteriores como
insumos. No alterar el motor, sus puntuaciones, la paginación, los umbrales
v1 ni los valores por defecto de la rama. No es autorización de despliegue.

## Dos brazos pareados: Actual y una sola puerta nueva

La regla Actual produce las sugerencias con sus guardas habituales. La puerta
solo puede vetar una sugerencia ya autorizada. Para cada propuesta calcular:

- `sim_base`: similitud entre la consulta y el **contenido original** del
  primer resultado de la búsqueda base, sin encabezados ni metadatos.
- `sim_ruta`: similitud entre la misma consulta y la **formulación fallida**
  de la ruta que apoya la sugerencia (no la reformulación exitosa).

Reutilizar literalmente el Jaccard de trigramas de
`core/memory/scoring.py::_calcular_jaccard`, una señal existente del motor,
no su score híbrido ni una métrica nueva. Recortar ambos comparandos y la
consulta a los primeros 1024 caracteres antes del cálculo. Abstenerse si
`sim_base > sim_ruta`; igualdad no veta. Si apoyan la sugerencia varias
rutas, compararla con la **mayor** similitud entre sus formas fallidas; no
sumar votos. Sin primer resultado, original válido o forma legible,
registrar comparación no evaluable y **no atribuirle un veto**. No buscar
candidatos nuevos ni reemplazar una propuesta vetada. Hipótesis: el primer
resultado puede ser un competidor más convincente que la forma fallida en
negativos; también puede ser un señuelo convincente en positivos.

## Banco, cobertura y controles

Semilla nueva `217035`. Mantener la cuadrícula de longitudes 4–6, escenarios
favorable/neutro/adverso de cobertura (máscara por signo con streams
independientes y probabilidades `3/4–1/4`, `1/2–1/2`, `1/4–3/4`) y dos tipos
de competencia en la base. **900 pares**: 50 familias nuevas por celda,
30 desarrollo y 20 sellado (540/360). Un negativo plausible por positivo,
con objetivo distinto y activo según N1/N2. No seleccionar ni construir
textos leyendo el resultado de `sim_base > sim_ruta`: verificar la etiqueta
a partir del dato pedido. Los niveles de cobertura no son prevalencias reales.

Construir competidores del mismo tema con evidencia documental del dato
solicitado o de otro dato cercano; contrabalancear sus papeles entre signos.
No copiar la consulta como texto del competidor ni insertar frases para
cruzar artificialmente la comparación. Si un nivel de dificultad no se
realiza, conservar el déficit; no regenerar el banco. Usar solo búsqueda
base en preflight (primera sin objetivo, segunda con objetivo, reservada
sin objetivo en Top 5). Congelar corpus, consultas y páginas originales,
IDs, orden y campos, entorno, semilla y score; mismas páginas para ambos
brazos. Verificar ausencia de fuga entre familias antes de abrir una división.

Antes de puntuar una división, publicar por signo y escenario la distribución
de `sim_base - sim_ruta` (negativa, cero, positiva, no evaluable) sobre las
propuestas de Actual a las que podría aplicarse la puerta. Esta comprobación
se hace congelado el conjunto, no se usa para seleccionar casos. Exigir
al menos **10 oportunidades de veto en negativos** en neutro y, por separado,
en adverso, además de 10 errores y 10 aciertos de Actual por escenario para
comparar. Si falta señal o integridad, cerrar no concluyente; no añadir casos.

## Decisión y parada

En **neutro y adverso por separado**, conservar **≥90 % de los aciertos** de
Actual, reducir **≥25 % los errores relativos**, introducir cero negativos
erróneos nuevos y no alterar ninguna página base (IDs, orden, campos y
contratos de paginación probados). No compensar pérdidas pareadas con nuevos
aciertos. Favorable y totales mezclados solo descriptivos. Reportar tablas
2×2, denominadores, vetos, aciertos perdidos, errores evitados y deriva por
escenario. No usar un cero por falta de oportunidad como señal de éxito.

Ejecutar desarrollo una vez. Solo si pasa ambos escenarios, abrir el sellado
una sola vez y aplicar los mismos criterios al mismo candidato. Si no alcanza
el criterio o es no concluyente en cualquiera de las etapas, **«no activable
todavía» y fin de los bancos sintéticos para esta hipótesis**. No repetir,
retocar ni sustituir el candidato. El siguiente paso será diseñar y acordar
**captura de casos reales con registro explícito de rutas** (creación,
propuesta, aceptación/rechazo o sin etiqueta, y revocación), local y consentida,
sin reutilizar datos expuestos. Esta propuesta no autoriza iniciar esa captura.
Si supera el sellado, la puerta solo sobrevive a este ensayo exploratorio:
también requiere evidencia real antes de habilitarse.

## Precisiones de longitud y separación, antes de generar datos

**Longitud fijada.** Construir originales y competidores como notas completas
con frases y detalles del mismo tema, no como listas de palabras, consultas
pegadas ni relleno repetido. Fijar tres bandas de longitud del contenido
original: **480–639, 640–799 y 800–960 caracteres**. Repartirlas en cada
celda y partición en orden cíclico por réplica (sin asociarlas a un signo).
Cada original y vecino debe tener al menos **seis veces** la longitud de la
formulación fallida de su familia. Este rango modela notas cortas a medianas;
no representa documentos de longitud arbitraria. Verificar y publicar por
escenario, signo y banda los conteos, mínimo, mediana y máximo de longitud
completa y recortada del primer resultado base, longitud de la forma fallida
y cociente de longitudes. Si no se cumplen las bandas del corpus generado o
el múltiplo, cerrar sin puntuar; no corregir textos después de observar
similitudes. **No cambiar Jaccard, el recorte, la desigualdad ni los umbrales.**

**Distribución y solapamiento.** Antes de puntuar cada partición abierta,
publicar por signo y escenario los conteos de diferencias no evaluables y
el histograma de `sim_base - sim_ruta` sobre propuestas de Actual, con cortes
fijos `-1, -.5, -.2, -.1, 0, .1, .2, .5, 1` (intervalos cerrados a la
izquierda, abiertos a la derecha salvo el extremo 1; ceros en categoría
separada). Añadir mínimo, mediana y máximo observados. Por escenario, calcular
el solapamiento de histogramas normalizados como la suma del mínimo de ambas
frecuencias relativas en cada intervalo, e informar por separado si los rangos
observados se intersectan. No estimar solapamiento con un signo vacío. No
agrupar escenarios para esconder diferencias y no elegir otros cortes a la
vista de los resultados.

Marcar **separación perfecta** si todas las propuestas negativas evaluables
son vetables (`delta > 0`) y ninguna positiva evaluable lo es (`delta <= 0`),
con ambos signos presentes; informar también cualquier separación de rangos
independiente del corte y cuántas propuestas no fueron evaluables. Una
separación perfecta se declara **éxito por construcción del generador**, no
prueba de utilidad real. No modifica los criterios en neutro y adverso, no
habilita publicar y no da derecho a otra corrida. Se mantiene una sola
corrida de desarrollo, sellado cerrado salvo que se superen ambos escenarios
y fin de los bancos sintéticos si falla o no hay evidencia suficiente.

## Cierre por regla de parada

[Preflight completo](resultados_rutas/competencia_preflight.json): 540/540
pares de desarrollo elegibles, ninguna infracción de longitud. Las únicas
propuestas observadas tuvieron `sim_base - sim_ruta < 0`, con rangos de
positivos y negativos intersectados en los tres escenarios. Hubo **cero**
oportunidades de veto en neutro y **cero** en adverso (mínimo 10 en cada uno).
Resultado **no concluyente / no activable todavía**. No se congeló un artefacto
para puntuar, no se ejecutó el desarrollo comparativo, no se abrió el sellado
y no se añadieron casos. Se cierra la serie sintética según el prerregistro;
el siguiente paso es el diseño de captura real con registro explícito de rutas,
no otro banco sintético. No se toca motor ni v1.

### Interpretación del cero de oportunidades

El **100 % de las propuestas evaluables** dio `Δ < 0`. Jaccard divide la
intersección de trigramas por la unión. Contra un documento completo más
largo y léxicamente variado, los trigramas adicionales agrandan esa unión
sin necesariamente añadir coincidencias con la consulta. La formulación
fallida corta no sufre la misma penalización. Usar longitudes de notas más
realistas introdujo y acentuó esa asimetría en vez de aliviarla; no fue un
incumplimiento del generador. Es una propiedad estructural del comparador
entre textos de tamaños distintos, **no** una demostración de que alargar
cualquier texto reduzca siempre Jaccard ni una estimación del efecto de
longitud aislado. El resultado no refuta la idea general de competencia.
No cambiar la métrica, repetir el ensayo ni abrir otro banco sintético.
