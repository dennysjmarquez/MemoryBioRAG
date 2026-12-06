# MemoryBioRAG: estado de validación técnica

**Producción v1: corte cerrado sobre la base validada `0e403a7`.**
La [bitácora integral v36.3](CIERRE_VERSION_36_3.md) enlaza la evidencia y el procedimiento futuro de Stable.
La [nota del corte](releases/PRODUCCION-v1.md) fija C3 y Fuerza activos y deja
los filtros de pertinencia y la pista opcional fuera de producción. Los seis
casos restantes de comunicaciones y la comparativa completa con HippoRAG
quedan en v1.1, fuera de este cierre. No implica certificación ni despliegue ejecutado.

| Frente | Evidencia disponible | Validación posterior o experimental (fuera de v1) |
|---|---|---|
| Regresión canónica | Gate aprobado: 921 casos cargados, 875 consultas de recuperación, R@5 100 %, 0/40 falsos positivos. C3 y Fuerza activos; ranker no entrenado. | Repetir en la configuración final si cambia el motor o se activa el ranker. |
| Recuperación por pistas | Tevrana: fragmento verificado en dos llamadas frente a no recuperado por el histórico. | Validación independiente: rescate nuevo, cero pérdidas protegidas y sin aumento de falso soporte, con máximo tres llamadas. |
| Nacimientos en comunicaciones | Contraste pareado en sombra. El selector encontró 81 pares disjuntos en este snapshot bajo las exclusiones del piloto. | Completar desarrollo y, si hay candidata, confirmación. Ampliar la muestra con otro snapshot autorizado para evaluar el límite de pérdidas. |
| Dormidos | De 103 raíces, 4 cambiaron top‑5 tras despertar y 1 perdió un vecino; ningún manual perdido. | Verificar por MCP la fuente y la abstención en la llamada posterior al despertar. |
| Comparación competitiva | Piloto con HippoRAG oficial: hubo victorias y derrotas por caso. | Misma máquina, BioRAG completo, escalas 1×/10×/100× y medición pareada de evidencia, recursos, costo y latencia; controles BM25 y denso. |

## Regla de publicación

Publicar manifiestos y versiones, configuración, comandos, resultados por
caso sin contenido privado, pérdidas y resultados negativos. No publicar una
candidata como ganadora si no supera los criterios fijados antes de evaluar.
Para una certificación externa se necesita un evaluador y un alcance definidos;
un gate interno aprobado no los sustituye.

- [Protocolo de comparación y gate oficial](PROTOCOLO_COMPARACION_MEMORIA_ASOCIATIVA.md)
- [Comunicaciones, auditoría de dormidos y seguimiento por MCP](PILOTO_FUERZA_VINCULO_MCP.md)
- [Auditoría de ruido y evidencia](TRIAGE_RUIDO_RECORDAR.md)

## Sonda MCP con cinco plazas ocupadas

`python scripts/qa_pista_adicional_real.py` conserva los cinco vecinos en
los tres brazos. La pista local número seis lleva al fragmento en el brazo
opcional; el histórico no lo recupera y el verificador rechaza el documento
cuando se retira el fragmento en el control negativo. La [traza sintética](../scripts/fixtures/pista_adicional/resultado_sonda.json)
permite reproducir la comparación. Los pesos se fijan en la fixture y la
pista se obtiene con un render local en sombra: no es una validación de
nacimientos, ni una evaluación de falso soporte de un agente libre, ni una
función activada en producción.

**Control de dos saltos.** `python scripts/qa_pista_adicional_real.py
--context-control` usa una variante sintética con una arista directa entre
la pista y el documento, a dos saltos de la raíz. En esa variante el contexto
normal de MCP (`context_window=2`) entrega el fragmento en una llamada sin usar
el selector. El control sin fragmento sigue sin verificar. No contar este
caso como ganancia de la pista opcional. La variante tiene una arista extra;
no es una comparación causal aislada de `context_window` con la sonda base.
[Traza del control](../scripts/fixtures/pista_adicional/resultado_contexto.json).

**Transferencia sintética sin retocar el selector.** Dos casos nuevos, no
usados para ajustar la política, con negativos pareados. Fixture
SHA‑256 `a4061a2d58c81c61258beef6fa3b5d051dc30970b0193e2835d277399458a22f`.

```sh
python scripts/qa_pista_adicional_real.py --cases scripts/fixtures/pista_adicional/transferencia.json
```

| Caso | Histórica (fragmento, llamadas) | Pista opcional (fragmento, llamadas) |
|---|---|---|
| Muelle | No, 1 | Sí, 2 |
| Archivo (paráfrasis) | No, 1 | No, 1 |
| Muelle negativo | No, 1 | No, 2 |
| Archivo negativo | No, 1 | No, 1 |

Los cinco vecinos servidos se conservaron en los cuatro pares. El selector
léxico no propone la pista cuando permiso y credenciales no comparten una
palabra distintiva. En el muelle negativo se gastó una llamada adicional
sin verificar evidencia. Es transferencia entre casos sintéticos de QA, no
un corpus real adjudicado por un equipo independiente. El verificador
literal no estima falso soporte de un agente que redacta respuestas.
[Resultados por brazo](../scripts/fixtures/pista_adicional/resultado_transferencia.json).

## Contraste en corpus mixto congelado: no pasa para activación

`python scripts/qa_torneo_ampliado.py --pista-opcional` comparó por MCP los
nueve casos del [torneo mixto](../scripts/fixtures/torneo_ampliado/README.md),
con seis extractos CPython y 27 documentos sintéticos. Las consultas y
etiquetas son anteriores al selector; el corpus ya se examinó en otros
ensayos, así que no es un holdout ciego ni una adjudicación externa. Los
brazos comparten presupuesto, verificador, coincidencia de referencias y
borrador determinista; solo cambia el acceso a dos candidatos después del
top‑5 cuando el inicial sirve exactamente cinco. No se cambia el top‑5.

| Métrica | Control | Pista opcional |
|---|---:|---:|
| Fuentes con fragmento (6 positivas) | 4 | 5 |
| Falso respaldo en negativas (3) | 1 | 2 |
| Abstenciones en negativas (3) | 2 | 1 |
| Llamadas en total (9 casos) | 11 | 13 |

`tempfile` gana una fuente en la segunda llamada; en `budget` el borrador
opcional cita el comportamiento de limpieza de Darsena como supuesto
respaldo de una pregunta de precio, que no responde. Los demás casos
conservan el mismo resultado. El aumento de falso respaldo incumple el
criterio aunque se recupere una fuente adicional. **Mantener en sombra.**
La coincidencia de título prueba identidad del documento, no que el texto
responda a la pregunta. Un verificador de pertinencia deberá probarse en
casos nuevos; no ajustar al caso de precio y volver a contar este corpus
como confirmación. [Traza por caso](../scripts/fixtures/pista_adicional/resultado_corpus_mixto.json).

## Control de pertinencia de citas de seguimiento (sombra)

El selector no cambia. `qa_pertinencia.py` añade una comprobación después de
identificar un documento por título: la consulta debe pedir una relación
reconocida y debe encontrarse una única frase declarativa compatible. El
control devuelve esa frase literal en vez del documento entero. Si no
reconoce la relación, detecta ambigüedad o no hay afirmación, no cita ese
resultado. No recibe la etiqueta gold ni tiene regla específica de precio.

Se probaron 12 casos sintéticos nuevos: cinco citas válidas y siete controles
negativos (otra relación con la misma duración, modalidad, negación,
incertidumbre, intención desconocida, pregunta múltiple y conflicto). También
se verificó la integración en el borrador sin etiquetas y con títulos que no
coinciden. Esta es una política léxica conservadora en inglés, no inferencia
semántica general. No garantiza vínculo de entidad dentro de un documento
con varios sujetos, ni cubre todas las paráfrasis. Solo gobierna citas de
seguimiento: no corrige las citas directas previas.

```sh
python -m pytest -q tests/test_qa_pertinencia.py tests/test_qa_pista_adicional.py tests/test_qa_pista_adicional_mcp.py tests/test_anchor_c2.py tests/test_peso_nacimiento_asociativo.py
python scripts/qa_torneo_ampliado.py --pista-opcional --pertinencia
```

En el **replay de regresión conocido** con MCP real y el control aplicado a
ambos brazos: 4/6 vs 5/6 fuentes con respaldo, 1/3 vs 1/3 falsos respaldos
negativos, 11 vs 13 llamadas, top‑5 inicial idéntico. El rescate `tempfile`
se conserva y `budget` vuelve a abstenerse; `inventor` sigue dando falso
respaldo en ambos por otra ruta. La consulta extra de `budget` todavía se
consume. [Traza reproducible](../scripts/fixtures/pertinencia/resultado_corpus_mixto.json).
El replay no es confirmación externa ni autoriza subir el selector a
producción. Se cierra la implementación y prueba del control en sombra;
la promoción sigue bloqueada hasta una evaluación ciega de extremo a
extremo en corpus real, incluidas citas directas y preguntas parafraseadas.

## Evaluación con etiquetas separadas y fuentes reales nuevas

**Decisión: no activar el control léxico.** En 16 preguntas sobre cuatro
extractos nuevos de CPython v3.11.9 (`queue`, `sqlite3`, `shutil`, `logging`),
el gate de seguimiento perdió un respaldo correcto y no eliminó ninguno de
los falsos respaldos negativos. Extenderlo a las citas directas produjo
abstención en los 16 casos; no se considera una mejora de seguridad útil.

| Brazo (mismas recuperaciones) | Respaldos correctos / 8 positivas | Falsos respaldos / 8 negativas | Abstenciones / 16 |
|---|---:|---:|---:|
| Borrador base | 4 | 2 | 9 |
| Gate solo en seguimiento | 3 | 2 | 10 |
| Gate también en citas directas (diagnóstico) | 0 | 0 | 16 |

Dos de los ocho negativos compartían la misma pregunta sobre `queue` con
distinta ruta prevista, y ambos recuperaron el documento directamente:
los dos falsos respaldos no constituyen fallos independientes. En citas
directas positivas, la base verificó 3/4 y el gate extendido 0/4. De las
cuatro paráfrasis positivas previstas como laterales, solo `logging` abrió
un índice y realizó seguimiento: la base encontró la frase correcta, pero
el gate no reconoció la intención. Las otras tres recuperaron el documento
sin paso lateral; no se les forzó una pista después de observar resultados.
Son 17 llamadas MCP totales, compartidas por los tres borradores. Esta prueba
mide elección de cita una vez recuperado el texto; no mide activación de la
pista opcional ni falso respaldo de un agente libre.

Los extractos son reales; las preguntas, índices y alias son de QA. Se
congelaron entradas y etiquetas antes de predecir. La primera preparación
no emitió predicciones: MCP rechazó términos de índice demasiado largos;
se acortaron los términos y se congeló el ajuste en `fa45dd9` sin tocar
preguntas, etiquetas, fuentes ni gate. `predict` no abre `gold.json`; el
paso de puntuación consume predicciones ya guardadas. Ciego para el
predictor, **no** adjudicación externa. El gate quedó congelado (SHA‑256
`901e8f20030c539d118e2599cb635c905f68612bfff4f4ba6a894f6eaef624ea`).

```sh
D=scripts/fixtures/pertinencia_ciega
python scripts/qa_pertinencia_ciega.py predict "$D/entradas.json" > /tmp/predicciones.json
python scripts/qa_pertinencia_ciega.py score /tmp/predicciones.json "$D/gold.json"
```

[Entradas y procedencia](../scripts/fixtures/pertinencia_ciega/entradas.json),
[predicciones](../scripts/fixtures/pertinencia_ciega/predicciones.json) y
[resultado por caso](../scripts/fixtures/pertinencia_ciega/resultado.json).
El gate de 921 y la configuración de producción no se modificaron.

## Corroboración con señales del motor (sombra)

**No se activa.** Se volvió a usar el conjunto congelado de 16 entradas y
las mismas etiquetas, sin entrenar ni seleccionar umbrales con ellas. La
política no inspecciona palabras: si el borrador tiene una cita, envía la
pregunta original en modo estricto con sus sustantivos originales (MCP los
exige). No usa el nombre descubierto para esa comprobación. Exige que el
recuerdo citado sea el primer resultado y que el motor le asigne su nivel
existente `evidencia_directa`. Registra score base, score servido, nivel y
convergencia cuando están disponibles. No interpreta un score de recuperación
como una probabilidad de que la cita responda la pregunta.

| Brazo | Respaldos / 8 positivas | Falsos respaldos / 8 negativas | Abstenciones / 16 | Llamadas |
|---|---:|---:|---:|---:|
| Borrador base | 4 | 2 | 9 | 17 |
| Corroboración con motor | 0 | 0 | 16 | 24 |

En seis citas el líder coincidió, pero todas quedaron en certeza media;
el caso lateral `logging` no obtuvo corroboración estricta. Las citas en preguntas
negativas de `queue` (la misma pregunta repetida) y un respaldo válido de
`sqlite3` comparten score base **0.5055**. Reducir un umbral global sobre
ese score no los distingue. Los tres respaldos directos válidos no se
conservaron. Esto rechaza **esta política**, no todas las señales estructurales
ni un clasificador neuronal de pertinencia entrenado para otra tarea.

La neurona de ranking existente, cuando tiene campeón válido, reordena una
página y conserva los valores de score como conjunto; el score servido puede
cambiar de fila. Por eso se registra también el score base por identidad.
No se entrenó un campeón de pertinencia, ni se usó la asociación como
etiqueta de soporte. La evaluación canónica sobre el snapshot oficial es
el control de regresión de la configuración sin cambios, no una prueba del
filtro bajo activación. No se tocaron pesos, C3, criterios del gate ni API.

```sh
D=scripts/fixtures/pertinencia_ciega
python scripts/qa_pertinencia_ciega.py predict "$D/entradas.json" --motor > /tmp/motor.json
python scripts/qa_pertinencia_ciega.py score /tmp/motor.json "$D/gold.json"
```

[Predicciones y señales](../scripts/fixtures/pertinencia_ciega/predicciones_motor.json)
y [puntuación por caso](../scripts/fixtures/pertinencia_ciega/resultado_motor.json).

**Gate canónico reejecutado:** salida 0, `[GATE] OK`, 921 cargados, 875
consultas de recuperación, R@5 100 %, R@1 93.03 %, MRR .9566, 0 fallos de
recuperación y 0/40 falsos positivos canónicos; dos casos ambiguos fallidos
fuera del gate. C3 y Fuerza activos, snapshot oficial inalterado y sin
campeón de ranking entrenado. Tiempo: 1088.11 s. Las 26 pruebas dirigidas
pasaron y la puntuación de ambos brazos es reproducible desde sus trazas.
[Métricas canónicas](../scripts/fixtures/pertinencia_ciega/gate_921_motor.json).

```sh
env -u BIORAG_PATH BIORAG_QA_GATE=1 BIORAG_CANAL2_MODO=ancla_c3 \
  BIORAG_NEURONA_ASOCIATIVA=1 BIORAG_QA_METRICS=/tmp/pertinencia-921.json \
  bash scripts/run_qa_suite.sh --qa-only
```

### Guardias de cierre: qué significa el empate de .5055

| Consulta | Qué dice realmente el fragmento | Base | Bono multicampo | Score servido |
|---|---|---:|---:|---:|
| `sqlite3`: valor predeterminado de `arraysize` | El valor es 1; sí responde. | .5055 | .0460 | .5515 |
| `queue`: cuánto tiempo se retienen los ítems | Describe capacidad y bloqueo, no retención; no responde. | .5055 | .0487 | .5542 |

El empate es del **valor base archivado**, no de todos los rasgos del motor.
El bono de convergencia hace que la consulta sin respuesta incluso termine
con mayor score servido. Ambos quedaron en certeza media. No se atribuye
el empate a una única aguja: la traza no contiene su descomposición. Una
regresión de fixture verifica identidad, señales y veredictos opuestos.

**Cierre de la pieza:** los dos filtros quedan como QA reproducible,
excluidos de la ruta principal. No se baja el umbral de recuperación, no se
entrena una neurona para esta tarea y no se promueve la pista opcional con
estos resultados. Las guardias se mantienen separadas: 921 protege
recuperación; las trazas pareadas protegen evidencia y falso respaldo. Un
resultado verde en una no sustituye la otra. El contraste de nacimientos
sigue siendo un frente aparte y no condiciona este cierre de pertinencia.
