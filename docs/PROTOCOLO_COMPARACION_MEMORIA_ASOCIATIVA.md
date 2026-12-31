# Comparación de memoria asociativa por evidencia verificada

**Estado: borrador para revisión, no es una corrida ni una regla de promoción.**
No abre exámenes sellados, no cambia el gate oficial y no modifica C3.

## Pregunta

¿Puede el agente llegar a más respuestas respaldadas por los recuerdos, o a las
mismas con menos trabajo, cuando usa las asociaciones del canal 2?

## Diseño propuesto

- Separar los ejemplos ya vistos (desarrollo) de episodios nuevos. Agrupar
  paráfrasis, variantes y preguntas sobre un mismo episodio para no contarlas
  como observaciones independientes. No usar la base privada para calibración.
- Antes de ejecutar, fijar el corpus, episodios, fuentes aceptables, presupuesto,
  versiones de cada motor, política del agente, métrica primaria y criterio de
  promoción. Registrar hashes y revisar el diseño antes de congelarlo.
- Comparación interna: histórico, manual estable, C3 y C3 con selección guiada
  por la pregunta. Mantener iguales la consulta inicial, el corpus, la política
  del agente (salvo la selección que se compara) y el presupuesto. Comprobar el
  orden de resultados primarios. El selector no recibe la respuesta esperada.
- Comparación externa: un motor asociativo como HippoRAG, con el mismo contenido
  de origen, preguntas y política de verificación. No igualar a la fuerza su
  índice al grafo de BioRAG. Reportar por separado indexación e inferencia,
  incluidas llamadas externas y tokens si existen; una llamada MCP y una llamada
  al otro motor no son necesariamente equivalentes en coste.
- Incluir preguntas distintas sobre una misma raíz, paráfrasis nuevas, pistas
  indirectas, distractores plausibles y casos sin evidencia que requieran
  abstención. Evitar un formato fijo que delate la respuesta.

## Qué registrar

Por episodio: respuesta y cita verificadas, llamadas consumidas (incluido el
presupuesto agotado), latencia, raíces, aristas incidentes y traza de evidencia.
Por idioma: éxitos pareados y discordantes, R@1/R@5/MRR@5 del canal 2 cuando haya
un vecino esperado, entradas/salidas de top-5 y candidato esperado ausente.
Para el resultado final, resumir incertidumbre agrupando por episodio, no por
paráfrasis. No comparar el coste únicamente entre los casos que tuvieron éxito.

Clasificar la primera barrera observada: raíz no recuperada, pista fuera del
pool, pista elegible omitida del top-5, pista visible no elegida, consulta
secundaria fallida o evidencia insuficiente. Una ruta alternativa válida puede
verificar la respuesta; no imponer un único camino cuando existan varios.

## Reproducción del desarrollo (no evaluación externa)

```sh
python scripts/qa_orden_canal2.py --distractores --invertir
python scripts/qa_pista_reformulacion_c2.py --pistas-naturales --parafrasis --variantes
```

El segundo comando usa reglas de desarrollo ajustadas a paráfrasis conocidas;
no es material de confirmación. La cota `--techo-visible` conoce la pista correcta
y no cuenta como el resultado de un agente. El comparador externo y el corpus
nuevo todavía no se han ejecutado.

## Criterio de aceptación y estado de aprobación

- Primaria: diferencia pareada en proporción de respuestas verificadas dentro
  de un presupuesto idéntico de llamadas. Contar los fallos y abstenciones
  incorrectas en el denominador; evaluar separadamente abstención correcta.
- Para declarar mejora de calidad frente al histórico, proponer que el límite
  inferior del intervalo de confianza del 95 % de esa diferencia sea mayor
  que cero, con remuestreo por episodio (no por consulta). El control manual
  estable permite atribuir la diferencia a C3 y no solo a la estabilidad.
- Informar por separado todas las pérdidas de respuestas verificadas, salidas
  de top-5 y coste total. No usar una reducción de llamadas como prueba de
  mejora si también se pierden respuestas.
### Protección top-5 confirmada por Dennys — 2026-12-05

Una variante candidata no puede perder ningún acierto top-5 de **C3 congelada**
en los casos pareados de protección. Hay pérdida si el objetivo gold estaba en
el top-5 de C3 y ya no aparece en el top-5 de la variante, aunque la variante
compense con más entradas en otros casos. Registrar las pérdidas por ID e
idioma. Esta protección no redefine la comparación de C3 contra el histórico:
en esa comparación se informan también sus pérdidas frente al histórico.

El umbral τ no está fijado por esta confirmación. Antes de ejecutar la fase
confirmatoria faltan el corpus y sus hashes, el presupuesto y la política de
recorrido congelados. Este registro no modifica los artefactos congelados, no
se aplica retroactivamente a pruebas de desarrollo y no autoriza 4A.4 ni abrir
exámenes sellados.

## Siguiente pieza: Fuerza de vínculo (separada de C3)

No conectar directamente `Juez` ni `estado()` al recorrido de `recordar`:
`estado()` reconstruye y persiste el artefacto si falta o dejó de estar vigente;
`Juez.peso()` está diseñado para decidir el peso de nacimiento y devolver un
peso de respaldo, no para distinguir una señal ausente de una puntuación válida.

Primera prueba propuesta: construir el artefacto explícitamente en una copia
sintética de laboratorio, congelar su versión y huella y cargarlo en modo solo
lectura. Exponer el juicio como diagnóstico por candidato sin mutar pesos,
aristas ni resultados del canal 1. Verificar cobertura, finitud y coste de la
señal antes de definir cómo mezclarla con C3. Antes de comparar una variante,
fijar la regla de mezcla y ejecutar sobre los mismos candidatos y episodios;
si falta el artefacto o la señal no es válida, conservar C3. No ajustar la
mezcla sobre los episodios confirmatorios. No activar una variante que pierda
un objetivo de protección que C3 ya muestra en su top-5.

### Peso de nacimiento: prueba en sombra (desarrollo)

`python scripts/qa_peso_nacimiento_sombra.py` ejecuta la rutina real de
coocurrencia sobre una base sintética, y calcula la propuesta después de activar
`PRAGMA query_only`. Las dos aristas de la sonda conservan sus pesos persistidos
(0,400 y 0,500); ambas propuestas fueron 0,962. Una cruza el mínimo de 0,50.
Esto demuestra un cambio contrafactual de elegibilidad por peso, no utilidad.

Separar tres decisiones: qué pares merecen una arista, qué peso se les asigna al
nacer y cómo cambia ese peso después. El primer ensayo solo toca, en sombra, la
segunda decisión sobre aristas automáticas recién nacidas; no crea pares nuevos,
no reescribe manuales ni aristas preexistentes (`test`, `legacy_csv` incluidos),
y no modifica refuerzo, decaimiento ni C3. La conversión vigente de fuerza tiene
piso 0,50 y por tanto una propuesta válida no baja de ese filtro. No adoptar el
piso como política general sin medir el efecto sobre cobertura y ruido.

Separar señal de exposición, seguimiento y verificación. No usar una pista no
mostrada como ejemplo negativo; un seguimiento verificado tampoco atribuye por
sí solo todo el éxito a una sola arista. Cualquier exploración para corregir ese
sesgo debe tener presupuesto y realizarse primero en un brazo de laboratorio.

### Antecedente histórico verificado — octubre de 2026

- Experimento 11: evaluó la asociación entre pares, antes de cablear el motor.
- El 24 de octubre a las 22:18 UTC, `dd85fcf` conectó el peso de nacimiento a
  `auto_vincular` y `vincular_por_sinonimos`, no a la rutina de coocurrencia
  de consolidación auditada en diciembre. No creaba ni cortaba enlaces.
- En el experimento 12, las 921 consultas dieron los mismos resultados caso
  por caso con y sin el cambio y con 13.114 sinapsis automáticas repesadas en
  una copia. La evaluación local de los seis vecinos de mayor peso sí cambió:
  pares marcados útiles 11 → 14 de 29, pares negativos 13 → 9 de 29 y AUC del
  peso 0,628 → 0,738. Esto no midió verificación de respuestas por el agente.
- `76fe11c` revirtió el cableado el 25 de octubre a las 00:15 UTC. El mensaje
  del commit registra que el peso no movió la QA y que se rechazó dejar a
  la neurona solo poniendo el peso. No fue una regresión en esa QA.

Fuentes: `experimento_11_neurona_asociativa/README.md`,
`experimento_12_neurona_en_el_motor/README.md` en `docs/Mi neurona en el sistema/`,
y los commits de GitHub `dd85fcf7e77c2189a4909bb1147bf22650ea64bb` y
`76fe11c13b70475c5772df4578af5bbdb627633b`.

### Alcance del cableado de nacimiento en esta rama

La delegación activa por defecto se limita a las dos inserciones de
`_auto_generar_co_ocurrencia` en `core/memory/consolidation.py`: sesión y
comunicaciones. Se consulta el juez solo si no existe la arista dirigida.
No se aplica a los `UPSERT` de refuerzo. Ante fallo se conserva el piso exacto
por ruta; el peso propuesto se limita a 0,90 para respetar el techo histórico.

Inventario fuera del cableado: `core/sinapsis.py` (autovinculación y sinónimos),
`core/memory/synapses.py` (manuales), `core/lexical_learning.py` (léxico),
`core/memory/rafaga.py` (evocación), `core/dmn_engine.py` y
`core/sueno_vacios.py` (sueño), `core/dmn_reflexion.py` (restauración), y las
aristas latentes. No son una única política de peso: unas protegen decisiones
explícitas o restauran un peso previo, y otras codifican resultados de su
algoritmo. No extender el juez a ellas sin una evaluación aislada por ruta.

`python scripts/medir_nacimientos_asociativos.py` amplía la sonda de sesión a
12 pares sintéticos: seis del mismo tema y seis cruces con vocabulario genérico.
Nacieron los mismos 12 pares y tipos con y sin la delegación. En esta construcción
los pesos históricos fueron 0,60 y 0,50 por grupo, pero todas las propuestas se
persistieron como 0,634: ninguna saturó el techo ni cruzó el umbral, y la señal
no distinguió esos grupos. No usar esos tiempos aislados como estimación de
latencia; el brazo activo preconstruye su artefacto, cuyo coste se reporta aparte.
Esta sonda no valida la calidad de los vecinos ni la utilidad del agente.

### Control exploratorio: arista manual con tipo oculto

`python scripts/auditar_manual_oculta_c3.py RUTA_DB` abre el origen en solo
lectura, modifica exclusivamente una copia en memoria y emite agregados. Exige
que el ancla haya puntuado y que el objetivo estuviera en el pool. Compara
histórico, estable y C3, ocultando tipo manual y opcionalmente neutralizando su
peso con la mediana superior. El ZIP externo reportaba 43 raíces; en la copia
local autorizada se seleccionaron 71. Por ello es una comprobación independiente
con el mismo principio, no una reproducción exacta del conjunto externo.

En las seis condiciones subió MRR@5 frente a histórico y estable en la copia
local; frente a estable entraron entre 8 y 31 objetivos al top-5 y salieron entre
3 y 6. Las seis condiciones reutilizan las mismas raíces; el objetivo manual
es un proxy de asociación, no de utilidad para una pregunta. No estima
respuestas verificadas, no abre artefactos sellados y no mide el cambio de peso
al nacer. Para confirmación, etiquetar episodios por pregunta e incluir objetivos
no manuales, raíces de distinto grado y búsquedas sin evidencia.

### Preparación de episodios confirmatorios (propuesta, sin ejecutar)

- Separar el fichero de entrada del gold. La política ve pregunta, sustantivos
  iniciales y respuestas MCP; nunca nombres de pistas esperadas ni evidencia
  gold. La evaluación verifica al final la fuente y el fragmento. No parar
  un recorrido usando coincidencias con gold: eso sería un oráculo.
- Usar una llamada inicial y hasta dos de seguimiento como presupuesto
  propuesto. Una consulta repetida no genera otro candidato; si se hace,
  cuenta igual. Registrar respuestas no verificadas y abstenciones.
- En la comparación de orden, aplicar la misma política de seguimiento en
  histórico, estable y C3, sobre copias del mismo índice ya construido.
  Congelar Fuerza de vínculo al construir la fixture para no mezclar cambios
  de nacimiento con cambios de orden. El brazo `asociados:false` es una
  ablación separada, no el histórico.
- Mantener las 71 raíces de arista oculta, el cofre y el telescopio fuera del
  conjunto confirmatorio. Antes de correr, verificar que ninguna respuesta
  marcada como dependiente de pistas ya venga en el resultado principal y
  registrar exclusiones sin escoger según el brazo que ganó.

### Referencia canónica disponible

La corrida histórica `run_qa_suite.sh --qa-only` sobre copia del snapshot
completó `evaluar_qa.py`: `[GATE] OK`, R@5 100 %, R@1 93,03 %, MRR 0,9566,
0 falsos positivos en 40, 921 casos totales (875 consultas en recuperación).
El envoltorio shell emitió un error después de la exportación; `bash -n` del
archivo actual pasa. No confundir el gate del evaluador con un exit exitoso
del envoltorio, ni con la evaluación del enriquecimiento MCP.

## Torneo: baselines y controles antes de congelar

| Brazo | Pregunta que responde |
|---|---|
| FTS5/BM25 sin grafo | ¿Qué aporta la búsqueda léxica sola? |
| Recuperador denso sin grafo | ¿Qué aporta la similitud semántica sin pistas explícitas? |
| BioRAG con canal 2 oculto | ¿Qué recupera BioRAG sin mostrar pistas, con el mismo canal 1? |
| BioRAG con canal 2 aleatorio | ¿Qué aporta el orden frente al azar dentro del mismo pool elegible de C3? |
| BioRAG con C3 congelada | ¿Cuánto cambia la recuperación de fuentes al mostrar sus pistas ordenadas? |
| Un externo asociativo, candidato HippoRAG | ¿Cómo se compara con otra arquitectura completa? |

El brazo aleatorio permuta antes del corte, con semillas registradas; conserva
el pool, la prioridad manual, el cupo de sinónimos y el límite de cinco. No
baraja solo los cinco que C3 ya eligió. Verificar misma recuperación primaria
en los brazos internos. Este control atribuye el contraste al **orden de C3**,
no al peso de nacimiento de Fuerza de vínculo. Medir este último por separado.

Primera ronda: comparadores locales y denso con versión, modelo y segmentación
fijados. Segunda ronda: **un** externo reproducible, con código y configuración
verificados y requisitos de ejecución disponibles. HippoRAG, HeLa-Mem, Synapse y
EngramRAG son candidatos, no participantes confirmados; no sustituir un motor
indisponible por una reimplementación aproximada. Registrar coste de ingestión
por separado, incluso si un externo requiere llamadas de modelo para indexar.

- Elaborar el conjunto nuevo desde los documentos, sin mirar el grafo ni
  rankings; revisión independiente de preguntas y fragmentos aceptables antes
  de congelar. Separar desarrollo de evaluación por episodio y documento;
  no usar recuerdos privados ni exámenes sellados.
- Estratificar directas, de seguimiento y sin evidencia en el corpus. Misma
  consulta inicial, hasta dos seguimientos y mismo generador/verificador en
  los brazos que produzcan respuestas. El brazo sin pistas puede reformular:
  no se le niegan las dos llamadas adicionales. Registrar llamadas de búsqueda,
  llamadas a modelos, tokens y latencia con y sin arranque, no equipararlas.
- Primaria del torneo: fracción de preguntas contestables que recuperan un
  fragmento de una fuente aceptable **dentro del presupuesto**. Secundarias:
  evidencia inicial vs posterior, respaldo falso y abstención correcta en
  negativos, respuesta final respaldada si se mide con juicio separado.
  Un candidato débil en un negativo no es por sí solo un falso respaldo.
- Publicar diferencias pareadas y casos ganados/perdidos. Repetir brazos
  estocásticos con semillas fijadas y separar su variación del tamaño del
  conjunto: remuestrear episodios completos para intervalos pareados, no
  tratar semillas o paráfrasis como casos independientes. Para el piloto,
  presentar conteos e incertidumbre, no una proclamación de superioridad.

Siguiente entregable antes de correr: manifiesto versionado con corpus, gold,
particiones, modelos, semillas, política de seguimiento y hashes. Este diseño
no modifica el motor ni el gate; aún no hay resultados comparativos externos.

### Primera ejecución: prueba de funcionamiento del comparador local

Fixture congelada en `65279cc` (ocho documentos sintéticos, dos consultas
con referencia, una directa, una negativa). [Diseño y trazas](../scripts/fixtures/torneo_memoria/).

| Brazo | Fuentes contestables | Llamadas contestables |
|---|---:|---:|
| BM25 FTS5 sencillo (texto, OR, top‑1) | 1/3 | 5 |
| BioRAG sin canal 2 | 3/3 | 5 |
| BioRAG con C3 | 3/3 | 5 |
| BioRAG aleatorio (11, 29 y 53; cada semilla) | 3/3 | 5 |

BioRAG gana Vermina y Dalmera frente a este baseline mínimo y empata Neralia.
No hay ganancia incremental de pistas ni de orden: la referencia ya está en
el texto primario y el pool no llena cinco plazas. Todas las variantes hacen
dos llamadas en el negativo; no hay generador, por lo que no se miden
abstención ni falsos respaldos. Los enlaces se anotaron a mano; la muestra
solo valida el arnés. No usar para afirmar superioridad. Faltan el denso y el
rival externo, y un corpus independiente con casos que discriminen orden y
presupuesto. Motor y gate intactos.

```sh
python3 scripts/qa_torneo_memoria.py > torneo.json
```

### Congelación del lote mixto

Corpus, gold, presupuesto, modelos y semillas: [manifiesto y contrato](../scripts/fixtures/torneo_ampliado/)
(`a5fcf98`). Una invocación ejecuta todos los brazos locales y las tres semillas.
El agente de este lote es extractivo y determinista; no se ha dispuesto de un
backend generativo fijado para un LLM ni para HippoRAG. No se usa un sustituto
del rival. Los conteos de falsos respaldos se limitan al gold congelado.

Primer intento: el helper de ingestión no consolidó parte de los distractores;
abortó **antes de ejecutar brazos**. Se corrigió solo la carga del corpus en la
base temporal: inicialización de esquema con MCP e inserción exacta de los
nodos congelados, con triggers FTS. No se cambian textos, gold, pesos, modelos,
política ni semillas. Esto prueba recuperación, no ingestión natural.

### Resultado del lote mixto: tres repeticiones en una invocación

[Traza completa, por caso y semilla](../scripts/fixtures/torneo_ampliado/resultado.json).
Se ejecutaron 33 documentos (seis fragmentos reales de CPython con procedencia,
y 27 piezas sintéticas) y nueve preguntas. El primer y segundo intento
abortaron antes de los brazos por preparación del esquema/corpus; `c5d24b4`
corrigió la inicialización con un recuerdo temporal descartado. La ejecución
completa no alteró corpus, reglas, gold ni semillas.

| Brazo | Fuentes / contestables (por repetición) | Falsos respaldos en negativos | Falsos respaldos en contestables | Llamadas por repetición | Mediana por llamada, rango de las 3 medianas |
|---|---:|---:|---:|---:|---:|
| BM25 | 3/6 | 1/3 | 3/6 | 11 | 0,043–0,047 ms |
| Denso TF-IDF+SVD | 3/6 | 1/3 | 2/6 | 10 | 0,051–0,064 ms |
| BioRAG sin canal 2 | 3/6 | 1/3 | 3/6 | 9 | 27,657–30,203 ms |
| BioRAG C3 | 3/6 | 1/3 | 3/6 | 11 | 28,597–33,820 ms |
| BioRAG azar | 3/6 | 1/3 | 3/6 | 9 | 27,944–30,016 ms |

Todos respaldaron las tres preguntas directas (`secrets`, `unicodedata`,
`json`) y fallaron las tres laterales (`gzip`, `tempfile`, `collections`).
Todos citaron material no pertinente en `inventor` y se abstuvieron en
`budget` y `color`. En `tempfile` el denso se abstuvo donde los demás citaron
material insuficiente. No hubo victorias ni derrotas pareadas **en recuperación
verificada de fuentes**. C3 gastó dos llamadas más que el mismo canal 1 sin
pistas. La latencia es de recuperación y extracción de pistas, no una
comparación de servidores equivalentes: FTS/SVD corren en el proceso, MCP por
stdio. Construcción en ms: BM25 0,535, SVD 2,948, BioRAG 4.173 (incluye arranque,
esquema y carga, no una ingestión equivalente). No hay costes de LLM.

| Pista lateral | Pool | Primera barrera en C3 |
|---|---:|---|
| `gzip` | 8 | Visible y seguida; `calcedonia` devuelve el índice, no la fuente. |
| `tempfile` | 8 | Las cinco plazas manuales la excluyen; retirándolas entra en el corte. |
| `collections` | 7 | No candidata: no hay arista anotada al índice útil. |

Cero gold excluidos **solo por puntaje** en el diagnóstico C3 de estas raíces.
En todas las vistas emitidas (tres repeticiones, incluidos negativos y visitas
repetidas): C3 mostró `test` 6/96 y desconocidos 12/96; azar, `test` 17/90 y
desconocidos 17/90. Son tipos inyectados, no prevalencias de producción.
Bootstrap pareado por episodio, 5.000 remuestras: Δ de C3 frente a cada brazo
local **0 pp, intervalo empírico [0, 0] pp** porque todos los pares empatan.
El intervalo degenerado no establece equivalencia fuera de este lote. Tres
repeticiones no multiplican los seis episodios contestables.

**HippoRAG no ejecutado**: el repositorio oficial es accesible, pero en este
entorno no se disponía de un backend de modelo configurado y fijado para
indexación/consulta; no se sustituyó por una aproximación. El agente extractivo
sí redacta y cita, pero no mide variación de un agente LLM. Tampoco se presenta
la SVD como un encoder semántico preentrenado. No se cambiaron motor, pesos
productivos ni gate; no se ejecutó la QA de 921.

```sh
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python3 scripts/qa_torneo_ampliado.py > torneo-ampliado.json
```

### Cara a cara: adaptador para HippoRAG oficial

Implementación fijada: [OSU-NLP-Group/HippoRAG @ d5c8329](https://github.com/OSU-NLP-Group/HippoRAG/tree/d5c8329422e0a0b834a15874545cb6a74b4f9b26).
Se verificaron el README y las interfaces `index(docs=...)` y
`retrieve(queries=..., num_to_retrieve=1)` de ese commit. El adaptador exige
checkout limpio en ese SHA, no instala un sustituto y no reusa índices entre
semillas. Usa los mismos 33 textos y las nueve preguntas del lote mixto con
el mismo redactor/verificador, una consulta inicial y hasta dos seguimientos.
No pasa gold a HippoRAG. No se le importan las aristas anotadas de BioRAG:
construye su propio grafo. Se coteja el hash del corpus local y se emite el
delta por pregunta contra C3 y el control BioRAG sin canal 2. Un texto devuelto
sin correspondencia exacta invalida el brazo en vez de asignarle una fuente
aproximada. Esta comparación es de sistemas completos; las anotaciones
manuales de BioRAG siguen siendo una asimetría de este lote.

**Estado: bloqueado, sin resultados externos.** En este entorno no hay
backend LLM/embeddings configurado, servidor local disponible ni credenciales
configuradas para el backend oficial; la red de ejecución tampoco permite
llamar a los endpoints de modelos públicos. El acceso a GitHub no equivale
a disponibilidad de inferencia. No se ejecutaron `index` ni `retrieve` de
HippoRAG. Solo se verificaron la API fuente, sintaxis y CLI del adaptador.

Preparación en una máquina con backends compatibles, en un entorno aislado
con dependencias de HippoRAG y BioRAG. Fijar y registrar **antes** de correr
las revisiones de ambos modelos, versiones de servidores y de dependencias.
Los endpoints reciben el corpus público/sintético del manifiesto; no usar
una base privada para este adaptador. Las claves, si hacen falta, se configuran
localmente conforme a la documentación oficial y no van en el comando.

```sh
# En un checkout separado de HippoRAG fijado al SHA indicado e instalado
# según su README oficial, con ambos backends activos:
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python3 scripts/qa_hipporag_oficial.py \
  --checkout /ruta/al/checkout-oficial \
  --llm "$MODELO_LLM_FIJADO" --llm-url "$ENDPOINT_LLM" \
  --embedding "$MODELO_EMBEDDING_FIJADO" --embedding-url "$ENDPOINT_EMBEDDING" \
  > hipporag-torneo.json
```

El JSON registra tiempo de índice, tiempo por llamada externa de recuperación,
fuentes, falsos respaldos y deltas. No cuenta las llamadas internas a modelos
ni sus tokens; exportar telemetría del backend antes de comparar coste. Una
llamada al motor no equivale a una llamada al LLM. Los intervalos externos y
el barrido E3 de escala 1×/10×/100× siguen pendientes; no extrapolar el lote
mixto a esa prueba. No se cambia motor, pesos ni gate de BioRAG.

### Cara a cara ejecutado: HippoRAG oficial con Ollama

Esta corrida en el portátil del usuario **levanta el bloqueo anterior** para
esta configuración. La [traza de las tres semillas](../scripts/fixtures/torneo_ampliado/resultado_hipporag_ollama.json)
coincide en SHA-256 de corpus con la corrida local (`c8778e9d…`) y registra el
commit oficial `d5c8329`, `qwen2.5:1.5b` y `nomic-embed-text:latest` (IDs locales
observados `65ec06548149` y `0a109f422b47`). La salida de la corrida normal
quedó vacía: falló NER en 2/33 fragmentos. El reintento usó la configuración
oficial `BaseConfig(..., response_format={"type": "json_object"})`, sin cambiar
corpus, gold ni presupuesto; completó 11, 29 y 53. Para repetir, al comando
anterior, con ambos endpoints `http://127.0.0.1:11434/v1`, aplicar esa opción
al adaptador local. No es el mismo perfil que sin modo JSON. El log del
reintento aún contiene dos errores de parseo de `fact_after_filter`; no se
considera una ejecución sin advertencias.

| Caso | BioRAG C3 y sin canal 2 | HippoRAG (11 / 29 / 53) |
|---|---|---|
| `gzip` | no | no / no / no |
| `tempfile` | no | sí / sí / sí |
| `collections` | no | sí / no / no |
| `secrets` | sí | sí / sí / sí |
| `unicodedata` | sí | sí / sí / sí |
| `json` | sí | no / no / no |

HippoRAG recuperó 4/6, 3/6 y 3/6 frente a 3/6 en cada repetición de BioRAG.
Δ BioRAG − HippoRAG: −5,6 pp, IC95 bootstrap pareado por episodio
[−50,0; +44,4] pp (5.000 remuestras, semilla 913; media por episodio sobre las
semillas antes de remuestrear). Sin ganador general. Respuestas respaldadas
3/6 en cada semilla y brazo: HippoRAG sí recuperó `collections` en 11 pero el
redactor se abstuvo. Negativos: ambos citaron material insuficiente en
`inventor` y se abstuvieron en `budget` y `color` en las tres repeticiones.
En contestables, HippoRAG tuvo 2/6, 3/6 y 3/6 falsos respaldos; ambos brazos
BioRAG, 3/6 en cada repetición.

HippoRAG hizo 14/16/16 llamadas de recuperación, C3 11/11/11 y BioRAG sin
pistas 9/9/9. HippoRAG: 106–133 s de indexación por semilla y mediana por
llamada de 1,89–2,19 s en el portátil. Los tiempos BioRAG previos son de
**otra máquina y otro entorno**: no publicar un factor de velocidad ni coste
monetario. No se midieron tokens totales de backend ni se ejecutó E3 de
escala. Los 33 textos, anotaciones asimétricas y el modelo pequeño limitan
la generalización. No se cambió producción ni el gate de 921.

### Piloto posterior: mención frente a documento fuente

[Protocolo congelado y trazas](../scripts/fixtures/seguimiento_fuente/) (`5e92496`,
`6448875`). Un intento abortó por una clave inválida de seguimiento; `ad91ba9`
corrigió la extracción común, no el conjunto. La corrida completa comparó tres
brazos sobre copias aisladas vía MCP, con el mismo pool en los brazos top‑3.

| Caso | Normal top‑1 | Control top‑3 (primero) | Top‑3 con título único exacto |
|---|---|---|---|
| Corvena, mención | fuente | fuente | fuente |
| Meralba, prefijo compartido | fuente | fuente | fuente |
| Valserna, ausente | abstención | abstención | abstención |
| Cerunia, título duplicado | respaldo ambiguo | respaldo ambiguo | abstención |

Dos llamadas por caso en cada brazo. La búsqueda normal ya trajo las fuentes
positivas en primer lugar. La verificación reduce de 1/2 a 0/2 los falsos
respaldos en negativos, pero **no cumple el criterio de conseguir un rescate
nuevo**. El duplicado se detecta solo si ambas copias llegan al pool; no hay
verificación de unicidad mundial ni de respaldo semántico por el título.
No es una corrección demostrada para `gzip`, no autoriza integrar y no evalúa
ni cambia Estrella C3 o Fuerza. El barrido de escala está pendiente.

```sh
python3 scripts/qa_seguimiento_fuente.py > seguimiento.json
```

### Diagnóstico de `gzip`: la fuente sí era candidata

Repetición por MCP sobre el mismo manifiesto (`c8778e9d…`), con copias idénticas
por brazo y la consulta de seguimiento `calcedonia` tomada de la pista visible.
Solo cambia `limite` del seguimiento (1, 3, 5 o 10). La traza indica dos
candidatos en los cuatro brazos: primero el índice (0,2444) y, cuando se pide
más de uno, **la fuente en segundo lugar (0,0992), con el fragmento esperado**.
No apareció un tercero. No era una pista ausente ni un fallo de C3: el top‑1
del seguimiento ocultó una fuente recuperable. Este diagnóstico no promueve
la fuente con gold ni demuestra que una regla general pueda seleccionarla.
Tampoco atribuye causalidad a un componente del score híbrido.

[Traza](../scripts/fixtures/torneo_ampliado/diagnostico_gzip.json).

```sh
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python3 scripts/qa_torneo_ampliado.py \
  --auditar-gzip > gzip-diagnostico.json
```

Implicación: evaluar selección de fuente en un top‑3 de seguimiento, no un
umbral global de score. El caso conocido demuestra disponibilidad, no una
mejora independiente. Siguen pendientes la prueba confirmatoria sin pérdidas
protegidas, la comparación de escala en la misma máquina y el gate de 921.

### Segundo lote de selección top‑3, congelado

Fixture y criterios fijados en `0123207` antes de la corrida. [Trazas por brazo
con candidatos y citas](../scripts/fixtures/seguimiento_fuente/resultado_validacion_top3.json).

| Caso | Normal top‑1 | Control top‑3 (primero) | Top‑3 verificando título |
|---|---|---|---|
| Bravena, mención | fuente | fuente | fuente |
| Talmoria, prefijo compartido | fuente | fuente | fuente |
| Veldora, fuente ausente | abstención | abstención | abstención |
| Floravia, título duplicado | respaldo ambiguo | respaldo ambiguo | abstención |

Dos llamadas por caso y brazo. Cero pérdidas de fuente y un falso respaldo
evitado, **pero ningún rescate adicional**, porque ambas fuentes contestables
ya aparecieron en primer lugar. El caso Bravena no replicó el desplazamiento
visto en `gzip`. Estos episodios derivados no confirman generalización. Se
conserva la variante en sombra: no se promueve a producción ni se toca C3,
Fuerza o el gate. El gate completo y la comparación 1×/10×/100× en la misma
máquina no se ejecutaron en esta etapa.

```sh
python3 scripts/qa_seguimiento_fuente.py \
  --fixture scripts/fixtures/seguimiento_fuente/validacion_top3.json \
  > seguimiento-validacion.json
```

#### Repetición con selección por encabezado en sombra

El auditor `--auditar-gzip` repite también la regla del piloto de seguimiento:
entre los resultados del segundo `recordar`, selecciona un único encabezado
`Expediente NOMBRE.` con coincidencia exacta al alias de la pista. No utiliza
gold al seleccionar; fuente y fragmento se verifican después. Resultado:
top‑1 se abstiene; top‑3, top‑5 y top‑10 seleccionan `bench_source_gzip` y
recuperan el fragmento, en **dos llamadas totales**. Es un rescate del fallo
conocido, no una prueba nueva ni una selección integrada en el MCP.

En la misma sesión se repitió `sombra_referencias.json`: la protección por
nacimiento conservó Ildavia y Valdoria y volvió a rescatar Tersuna y Caldruna.
Son repeticiones diagnósticas con catálogo de laboratorio, no una garantía de
producción. El auditor de ruido volvió a dar cero para todas las variantes
`papa_pitufo` en el snapshot de QA, que no reproduce el falso positivo de la
copia local descrito en [el triage](TRIAGE_RUIDO_RECORDAR.md). La corrida
canónica se inició aparte, con métricas fuera del repositorio; no mezclar su
veredicto con los resultados exploratorios. La comparación oficial de escala
con todas las neuronas requiere una máquina con los dos motores y los
backends de HippoRAG; no sustituirlos ni extrapolar el lote pequeño.

### Revalidación canónica de 921 casos

`run_qa_suite.sh --qa-only` terminó con código 0 y **`[GATE] OK`** sobre el
snapshot canónico, SHA-256
`104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`.
Tiempo 645,64 s. Global (875 consultas de recuperación): R@5 100,00 %, R@1
93,03 %, MRR 0,9566, cero fallos; 0/40 falsos positivos. Dos fallos ambiguos
se informaron aparte. Dependencias directas de `requirements.txt`; C3 y peso
neuronal de nacimiento habilitados en el entorno, sin cambiar reglas. El
snapshot no tiene neurona de ranking entrenada: el gate mide su fórmula base,
**no** equivale a la prueba externa con las tres neuronas actuando.

```sh
env -u BIORAG_PATH BIORAG_QA_GATE=1 BIORAG_CANAL2_MODO=ancla_c3 \
  BIORAG_NEURONA_ASOCIATIVA=1 BIORAG_QA_METRICS=/tmp/biorag-cierre-921.json \
  ./scripts/run_qa_suite.sh --qa-only
```

## Evidencia separada: banco provocado de rutas episódicas

El [cierre de desarrollo y sello](CIERRE_BANCO_PROVOCADO_RUTAS.md) documenta el banco provocado de `vincular` seguido de `sueno`. No es una ejecución del diseño comparativo de este documento ni valida el uso diario. Los criterios congelados del banco no se modificaron.
