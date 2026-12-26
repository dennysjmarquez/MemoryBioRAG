# Replay cortical en sombra

```sh
OPENBLAS_NUM_THREADS=1 python scripts/experimentos/medir_neurona_cortical.py \
  --db /ruta/memoria.db --cases /ruta/casos.json > informe.json
```

Usar el entorno Python de BioRAG. El origen se abre en solo lectura y se congela con `sqlite3.backup`. Cada consulta base recibe su propia copia del corpus, y el injerto se enseña en otra copia. No subir el JSON ni el informe a Git si contienen datos privados. El informe incluye IDs.

Formato: lista de objetos como el siguiente (valores ilustrativos, no evidencia real):

```json
[
  {
    "target": "incidente_confirmado",
    "train": {"text": "formulación que falló", "context": "contexto disponible entonces", "anchors": ["recuerdo_previo"]},
    "heldout": {"text": "otra formulación de evaluación", "context": "contexto disponible en esa evaluación"},
    "hard_negatives": ["distractor_confirmado"],
    "negatives": [{"text": "consulta parecida que no busca incidente_confirmado"}]
  }
]
```

`context` y `anchors` son opcionales. Los anchors son IDs ya conocidos al consultar, no inferidos desde el objetivo. `target` y `hard_negatives` deben ser IDs activos. Verificar por fuera del script que el objetivo es correcto, los distractores no son respuestas válidas y la consulta reservada no repite la pista clave ni filtra la respuesta por el contexto. El script rechaza textos de entrenamiento y evaluación con la misma secuencia de tokens, pero no certifica independencia semántica. `train_diagnostic` permite auditar el supuesto fallo original; no entra en el conteo de rescates.

## Qué compara

- Motor base: `buscar_por_frase` con parámetros normales y límite 5. `raw_pool_hit` conserva la medición anterior (`last_todos` más resultados públicos). `pool_hit` ahora indica pertenencia al ranking puntuado inmediatamente antes de paginar. Un candidato bruto filtrado antes de ese punto no tiene un score final que se pueda sumar.
- Brazo A: overlay contextual del piloto con frase enseñada y pista adicional del contenido. Reporta propuestas propias; no cambia el ranking del motor.
- Modelo: scorer lineal de trigramas con cuatro señales: consulta y contexto frente a la firma (`concepto`, `sinonimos`, `sustantivos_clave`) y frente al contenido, por separado. Fase A: margen firma↔contenido del mismo nodo contra candidatos negativos de una ventana determinista de hasta ocho nodos, excluyendo objetivos registrados de esa fase. Los negativos de preentrenamiento son aproximados, no confirmados. Fase B: ajuste por margen con `train` y `hard_negatives` confirmados. Umbral fijo .05. `anchors` se conserva en el formato, pero el scorer actual no lo usa. Las rutas PPMI, ejes y grafo quedan congeladas en `e0d9dad`; no se ejecutan en esta ronda.

`exclusive` exige objetivo en top 5 del modelo, ausente del pool bruto base y de las propuestas del injerto. `top5_rescue` exige objetivo en pool base pero fuera del top 5 base, y presente en el top 5 de sombra; no implica que se amplió el pool. La contaminación resumida mide el objetivo prohibido por cada negativo, no juzga si todos los demás resultados son pertinentes. Para auditar esas otras propuestas, revisar los IDs completos del informe. Los top 5 de sombra son independientes, no una fusión con producción.

Se vuelve a construir y entrenar con dos extensiones separadas: 32 nodos con texto ajeno y 32 nodos que repiten textos de entrenamiento. Las aristas del relleno son internas a cada extensión. La colisión es de contenido, no enseñanza de 32 aliases nuevos. El informe contiene cambios de top 5 del modelo, filas inspeccionadas, mediciones de tiempo y ticks aproximados de VM del SQL base. El informe incluye pares y pesos de ambas fases. La cohorte de preentrenamiento se fija a los IDs activos del respaldo inicial (menos objetivos); se reajustan los pesos con esa misma cohorte mientras se reconstruye la búsqueda sobre todo el corpus aumentado. Esto no prueba invariancia si se elige otra cohorte de entrenamiento. Cero cambios de top 5 sigue siendo un criterio a verificar. El scoring es exhaustivo, así que inspeccionar más filas al crecer el corpus es esperable y **no pasa una exigencia de trabajo invariante**. Todavía no se prueba LSH/SDM ni se afirma una mejora real.

## Fusión aditiva en sombra

`fusion_summary` compara `score_base + alpha * max(0, score_modelo)` para `alpha` fijo de 0, .05, .1, .25, .5 y 1. Una captura opt-in toma IDs, scores y orden de la misma llamada al motor, inmediatamente antes de la paginación. No hay replay con límite ampliado ni scores inventados. `zero_bonus_drift` compara alpha cero con el corte del ranking capturado; `public_page_drift` compara ese corte contra la página pública, que puede cambiar por convergencia, reordenamiento u otros procesos posteriores (incluido SRL de respaldo). Si hay deriva pública, no interpretar la diferencia frente a la página pública como efecto aislado del bonus. `fusion_target_scored` indica que el objetivo recibió una evaluación cortical; `observed_pool` cuenta candidatos brutos y `fusion_scored_pool` cuenta IDs con score del motor antes del corte. La fusión reporta rescates, regresiones, falsos positivos del objetivo y cambios ante relleno. El piso es de puntuación, no una garantía de posición. No usar la misma lista reservada para elegir alpha y anunciar una validación independiente.

## Unión cortical independiente en sombra

`summary.modelo.prepage_discard_rescue` cuenta consultas reservadas donde el objetivo estaba en el pool bruto, no llegó al ranking puntuado ni a la página pública, y el scorer independiente lo puso en su top 5. No se suma a `exclusive`.

`union_summary` conserva los primeros cinco resultados públicos en su orden original. Hasta cinco IDs corticales distintos, ya evaluados entre recuerdos activos, aparecen como **sugerencias suplementarias**; pueden ocupar huecos de una página corta, pero no desplazan resultados. Una sugerencia no confirma relevancia ni valida filtros que el motor original haya aplicado antes de paginar. Se reportan por separado rescates del pool puntuado, descartes pre-página y casos fuera del pool bruto, tanto dentro del top 5 como en las sugerencias. Esta última categoría no aplica la exclusión del Brazo A que sí exige `exclusive`. El informe también mide contaminación y cambios de orden con el relleno, incluso en las sugerencias cuando el top 5 no cambia.

El límite de cinco es de salida, no de trabajo: la puntuación cortical sigue siendo exhaustiva. Antes de acotar la búsqueda, verificar en local el aporte y la invariancia de ambas vistas.

## Ruta acotada

Usar `--budget 64` (por defecto) para comparar la nueva ruta con el scorer exhaustivo de referencia. Añadir `--bounded-only` para omitir la referencia y la fusión diagnóstica: ninguna consulta cortical puntúa entonces toda la DB. El motor base y el entrenamiento fuera de la consulta siguen teniendo sus propios costos.

Se reconstruye un índice invertido de trigramas por cada corpus. Por consulta se leen hasta 32 listas de hasta ocho IDs (máximo 256 entradas), se seleccionan por votos hasta `--budget` candidatos y se aplica el mismo scorer de margen. Consulta y contexto se truncan a 1024 caracteres cada uno en esta ruta. Las colisiones pueden cambiar las listas o expulsar un candidato; el presupuesto no garantiza recall ni invariancia. `index_ms` mide la construcción por separado. `bounded_summary` da trabajo máximo, cambios de trabajo/orden y latencia p50/p95 del tramo cortical, además de rescates conservados frente a la referencia cuando está habilitada. `union_summary` corresponde a la ruta acotada; `union_reference` por fila conserva la comparación exhaustiva. No tomar el tiempo cortical como latencia completa del motor.

Para evaluar cruce fuera del pool bruto, agregar al JSON casos **reales con ID confirmado** y consultas reservadas, bajo el mismo contrato. El denominador `bounded_summary.original.outside_raw_cases` cuenta solo los que el replay efectivamente deja fuera (`raw_pool_hit=false`); si es cero, no hubo prueba real de ese cruce. El numerador está en `rescues.outside_raw_pool`. No sustituir esos casos por manipulaciones del pool o consultas sintéticas.

### Sondas ponderadas y diagnóstico de pérdidas

Las listas ahora distinguen firma y contenido; antes de truncar se priorizan los campos cortos. La prioridad de sonda combina el peso positivo aprendido del campo con frecuencia documental real (antes de truncar) y normalización por cantidad de trigramas de la entrada. Los votos de preselección usan esa misma prioridad. No cambia el scorer final ni los techos 32/256/64 por defecto. La frecuencia puede variar ante colisiones: no se presume invariancia.

En consultas reservadas, `bounded_audit` localiza el corte del objetivo (sin afectar selección ni latencia reportada): solapamiento ponderado, sondas, truncado de lista, presupuesto de candidatos o scorer. Con la referencia activada, `legacy_bounded_audit` reproduce además la preselección de `7c90442`; `stage=scorer` allí solo indica que el objetivo llegó al scorer antiguo, no que entró a su top 5. La auditoría no forma parte del camino cronometrado.

### Calibración del umbral

`threshold_calibration` reevalúa una rejilla de umbrales sobre los scores ya calculados (sin repetir la búsqueda). `feasible_interval` indica el intervalo semiabierto `[min_inclusive, max_exclusive)` que elimina los objetivos prohibidos de los negativos de `original` sin perder los rescates presentes con .05. `null` indica que estos scores no se separan con un umbral global, o que no hubo rescates que calibrar. La rejilla reporta por separado unión, contaminación e invariancia en `original`, `unrelated` y `collision`. `--min-score` permite fijar un valor antes de una corrida reservada nueva; por defecto sigue en .05 y el filtro acepta solo scores estrictamente mayores. `bounded_audit` describe el camino con el umbral de referencia .05. No seleccionar y validar el umbral en los mismos casos.

Para ampliar la prueba fuera del bruto, usar consultas fallidas del historial cuyo episodio se confirmó después, y separar el texto reservado antes de ejecutar. Confirmar los negativos por evidencia, no por ausencia en el top 5. Registrar los casos tal como se observaron: no borrar el objetivo ni forzar filtros para obtener `raw_pool_hit=false`. Reportar denominador y rescates `outside_raw_pool` por separado de los descartes pre-página.

### Trabajo 1: control de trigramas vs. firma exacta + trigramas

Ejecutar con `--compare-hybrid --budget 64 --min-score 0.30`. Ambos brazos comparten casos, copias, pesos y scorer. El híbrido reserva hasta 8 de las 32 sondas para palabras completas de la firma (`concepto`, `sinonimos`, `sustantivos_clave`), priorizadas por frecuencia documental; reserva hasta un cuarto del presupuesto de candidatos para esos hits. Sondas y cupos no usados se pueden ocupar con trigramas. El total sigue limitado a 32 sondas, 256 entradas y 64 evaluaciones **por brazo**. Comparar `bounded_summary` con `hybrid_summary` y sus respectivas uniones. `hybrid_audit` indica si una sonda exacta leyó el objetivo. La comparación ejecuta ambos brazos: la latencia por brazo no es el tiempo total del replay.

### Trabajo 2: protocolo separado para salir del pool bruto

Preparar un banco local de fallos observados: Q1 fallida, Q2 y/o éxito confirmado con ID, contexto disponible en cada turno y distractores confirmados; reservar Q3 (otra formulación) y un negativo cercano antes de ajustar. Aplicar las mismas consultas y filtros al motor, al control firma/trigramas y al brazo de rutas de corrección cuando exista. Reportar `outside_raw_pool / outside_raw_cases` en Q3, sin forzar la exclusión del motor; si el denominador es cero, está sin evaluar. Distinguir Q3 de episodios enseñados de pruebas con episodios nunca usados para ajuste; para estos últimos separar por ID todo entrenamiento supervisado. No usar Q3 ni su contexto futuro para crear la ruta o calibrar puertas. Comparar contaminación, regresiones, top 5 ordenado y trabajo tras reconstruir con relleno ajeno y colisiones. Este commit no implementa ni valida rutas de corrección.

### Banco sintético de cortes del selector

`OPENBLAS_NUM_THREADS=1 python scripts/experimentos/diagnosticar_agujas_corticales.py --train 1024 --test 256`

Diagnóstico aislado: no llama a la búsqueda pública ni usa el respaldo del usuario.
Aquí `rescues` significa objetivos emitidos por el selector, no rescates sobre una
página base medida. Los episodios tienen IDs y contextos distintos entre particiones,
pero comparten plantillas; esto no mide transferencia a otros temas o idiomas.

Con 256 positivos y 256 negativos reservados, los pesos de referencia llevaron los
256 objetivos a la lista acotada. Cortar al top 5 antes de imponer la evidencia
independiente dejó 0 emisiones; aplicar la misma guardia y el mismo umbral antes del
corte permitió 256. Con 1024 pares supervisados de desarrollo y la guardia antes del
corte se obtuvieron 224; los restantes 32 no superaron 0,30. Los tres brazos dieron
0 sugerencias en los negativos de este banco. La guardia de copias se aplica a los
tres brazos antes de indexar. No se habilita ningún brazo nuevo en producción.

Contraste no repetitivo: `OPENBLAS_NUM_THREADS=1 python scripts/experimentos/diagnosticar_agujas_corticales.py --docs`.
Seis preguntas y seis negativos redactados para desarrollo sobre 54 secciones de
cuatro documentos del repositorio, sin datos de la base privada. Ambos brazos:
3/6 objetivos en la lista acotada y 0/6 emitidos. Dos objetivos perdidos en el
presupuesto de sondas, uno sin solapamiento ponderado y tres bajo el corte 0,30.
Cero sugerencias en los seis negativos. Validar antes de cortar no aporta aquí:
no hay pérdidas en ese corte. No extrapolar el resultado favorable del banco
repetitivo al respaldo real ni tomar estas etiquetas de desarrollo como benchmark ciego.
