# BioRAG — Memoria Cognitiva Biomimética y Simbólica para Agentes de IA

**BioRAG es una memoria asociativa local que combina recuperación híbrida, un grafo de recuerdos y un agente que sigue pistas, sin depender de un modelo de embeddings preentrenado.** Guarda recuerdos en SQLite y permite recuperarlos por texto, señales semánticas y conexiones del grafo, desde la CLI o un cliente MCP. «Biomimética» describe la inspiración del diseño, no una simulación de un cerebro humano.

**Versión de trabajo: v36.3 (`36.3.0`), integrada en `master`.** Este es el repositorio de desarrollo. Si buscas una distribución publicada, consulta [MemoryBioRAG-Stable](https://github.com/dennysjmarquez/MemoryBioRAG-Stable). El merge de v36.3 no publicó una versión en ese canal.

[Instalar en Windows, macOS o Linux](#instalación-recomendada-windows-macos-y-linux) · [Usar el MCP](#servidor-mcp-model-context-protocol) · [Validación v36.3](#v363--corte-operativo-y-bitácora-de-validación) · [Historial](#historial-de-versiones)

### Tres piezas, tres momentos

| Pieza | Qué hace | Qué no hace |
|---|---|---|
| 🧠 **Neurona de ranking** | Reordena resultados de búsqueda cuando la memoria tiene un modelo entrenado compatible. | No ordena las asociaciones de cada resultado. |
| 🧠 **[Estrella C3](#-estrella-c3--neurona-de-ordenamiento-de-asociaciones)** | Ordena los vecinos del Canal 2. En MCP es el modo predeterminado cuando se piden asociaciones. | No crea enlaces ni demuestra que un vecino responda a la consulta. |
| **[Fuerza de vínculo](#fuerza-de-vínculo--estado-actual)** | Asigna el peso inicial de nuevas coocurrencias automáticas. | No decide qué pares se conectan ni reescribe los enlaces existentes. |

**Resultado de referencia, no garantía general:** en el gate del corte operativo se cargaron 921 casos; los 875 de recuperación obtuvieron 100 % en Top 5 y 93,03 % en Top 1, con 0/40 falsos positivos en el conjunto de negativos. El gate no mide por sí solo la calidad de los vecinos de C3, las citas de un agente ni el rendimiento en otras memorias.

**Para orientarte:** usa `biorag --help` o `python3 biorag.py --help` para ver la CLI (ayuda en inglés, identificadores de comandos existentes sin cambio). Para ensayar sin tocar tus datos, usa `BIORAG_PATH` con una base desechable. La [perspectiva temporal experimental](docs/PROTOTIPO_PERSPECTIVA_TEMPORAL.md) está apagada por defecto. Las integraciones externas opcionales no son necesarias para consultar la memoria local.

---

## 📊 Resultados históricos de la suite oficial (baseline v33.0 · 2026-10-14)

> **v34.0:** con una DB nueva, o sin campeón, la neurona no actúa y estos números se mantienen **idénticos** (son el piso). Con el campeón ya aprendido sobre la copia del snapshot (`despertar_neurona.sh`, 500 ciclos), la misma suite da **Recall@5 100.00 % · Recall@1 94.06 % (823/875) · MRR 0.964 · FP 0/40**, sin ninguna categoría por debajo del piso. Detalle en [La Neurona de BioRAG](#-novedades-de-la-versión-v340--la-neurona-de-biorag).
>
> **v35.0:** la QA oficial sale **idéntica** antes y después de todos los cambios de la v35 (Recall@5 100.00 % · Recall@1 91.89 % · MRR 0.950 · FP 0/40, misma máquina y semilla). Detalle en [La Neurona Asociativa](#-novedades-de-la-versión-v350--la-neurona-asociativa-sináptica).
>
> **Validación de v36.0 en copias temporales:** no se usó la DB viva. El recuento de pytest procede de una corrida aislada registrada previamente; la QA oficial se repitió sobre una copia fresca del snapshot durante esta revisión.
> - **Pruebas unitarias (registro previo):** `PYTHONHASHSEED=0 python -m pytest tests/` — 852 passed, 18 skipped (870 recopilados; 240.19 s), Python 3.11.2.
> - **QA oficial (re-ejecución aislada):** `bash scripts/run_qa_suite.sh --qa-only`, con `BIORAG_QA_GATE=1` y `PYTHONHASHSEED` sin fijar — 921 casos (875 de recuperación, 40 negativos y 6 ambiguos fuera del denominador global). R@5 **100.00% (875/875)**, R@1 **93.03% (814/875)**, MRR **0.9566**, FP **0/40**; `[GATE] OK` (719.53 s). El artefacto de esta corrida está en `scripts/qa_metrics.json`.
> - La copia medida no tenía un campeón de la neurona de ranking, así que esta no actuó. El archivo aislado `scripts/casos_fallidos.jsonl` contiene dos entradas de categoría `ambiguo`, aparte de las métricas globales de recuperación.
> - El snapshot de referencia es `snapshots/qa_escape_qcr_20260811.db` (SHA-256 `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`); la QA se ejecutó sobre una copia temporal. La tabla siguiente conserva métricas históricas del baseline v33.0, no resultados de v36.0. La integración y el tag de v36.0 en `master` siguen pendientes.
>
> **Cada base tiene su propia neurona.** La neurona aprende con los recuerdos de la base donde vive y se guarda dentro de ella. Esta tabla mide una copia del snapshot oficial, que no trae neurona entrenada: por eso muestra la fórmula a mano sola (el piso), aunque tu neurona esté trabajando en tu DB viva. La QA ahora lo dice antes de medir y nombra el parámetro para verla: `python scripts/evaluar_qa.py --con-neurona`. Detalle en [La neurona en la QA](#la-neurona-en-la-qa-cada-base-tiene-la-suya).

Evaluación sobre el snapshot congelado oficial canónico (**921 casos totales en suite QA**):
- **Archivo:** `snapshots/qa_escape_qcr_20260811.db`
- **SHA-256:** `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796` (Git blob `ecc15b7513ff6ddd1356e934a0aa13821337bca4`).
- **Composición del dataset:** **875 consultas de recuperación** evaluadas para Recall y MRR, **40 controles negativos** evaluados para tasa de falsos positivos, y **6 casos ambiguos** (consultas con etiquetas contradictorias) analizados por separado fuera del denominador de recuperación global.

| Métrica | Resultado observado | Contexto y Significado Científico |
|---|---:|---|
| **Recall@5 global** | **100.00% (875/875)** | **100% de cobertura en ventana de trabajo**: todo recuerdo gold ingresa al Top-5 del agente sin fallos de recuperación (0 fallos). |
| **Recall@1 (Top-1)** | **91.77% (803/875)** | **Precisión de primer resultado**: 803 de 875 casos quedan en primer lugar directo (métrica complementaria observada en benchmark). |
| **MRR (Mean Reciprocal Rank)** | **0.950** | Posición recíproca promedio ponderada (0.9497 sin redondear; métrica complementaria observada). |
| **Falsos positivos** | **0/40 (0.00%)** | Calibración conforme efectiva en los 40 controles negativos del benchmark (FP rate observada 0.00%). |
| **Casos ambiguos (contradictorios)** | **6 casos (2 con cobertura parcial)** | Evaluados por separado del Recall global; 2 casos no cubren al menos una de las etiquetas contradictorias. |
| **Pruebas unitarias de v36.0** | **852 passed · 18 skipped** | `PYTHONHASHSEED=0 python -m pytest tests/` en copia aislada (870 recopilados; 240.19 s; Python 3.11.2). Resultado registrado para el cierre. |
| **Smoke de Concept Hub (5 paráfrasis)** | **5/5 TOP-1** | Repetido sobre una copia aislada del snapshot oficial (851 nodos activos, 6 hubs y 30 puentes); evidencia focal, no sustituto de las pruebas de escala. |
| **Abismo léxico (EXP-Q)** | **3/3 Pool · 2/3 Top-5 · 1/3 Top-1** | 3/3 descubiertos en pool de grafo; 2/3 en Top-5 (pos #1 y #4) y 1/3 en Top-1 (pos #1). |
| **Sinónimos · Recall@5 / Recall@1** | **100% (55/55) / 56.36%** | Cobertura total en Top-5; el 43.64% restante queda entre Top-2 y Top-5. |
| **Por tema · Recall@5 / Recall@1** | **100% (65/65) / 63.08%** | Cobertura total en Top-5; ordenamiento Top-1 guiado por Jaccard y PPMI-SVD (MRR: 0.772). |
| **Pregunta natural · R@5 / R@1** | **100% (65/65) / 93.85%** | Alta precisión Top-1 en formulaciones conversacionales. |
| **Cruce de idioma · R@5 / R@1** | **100% (8/8) / 62.50%** | Rescate bilingüe en Top-5; Top-1 asistido por WordNet y Concept Hubs. |
| **Smoke multicampo en DB local** | **Objetivo #2 → #1** | Promoción de `version_actual_biorag` de #2 a #1 por convergencia multicampo. |
| **Tiempo de la evaluación global** | **~877 s** | Ejecución determinista de la suite QA de 921 casos en CPU local (sin GPUs ni APIs). |

> **Aclaración Metodológica — Umbrales de Gate vs. Métricas Observadas:**
> - Los **umbrales formales del Gate** de calidad (`_evaluar_gate()` en `scripts/evaluar_qa.py`) exigen: Recall@5 $\ge$ 97.0%, Fallos $\le$ 24, Tasa de Falsos Positivos $\le$ 15.0%.
> - **Recall@1 (91.77%)** y **MRR (0.9497)** son métricas complementarias observadas en el benchmark sobre este corpus congelado, no umbrales que el gate imponga ni garantías universales para cualquier consulta arbitraria.
> - **R@5 = 100.00% (875/875):** Demuestra empíricamente que el conjunto híbrido (FTS5 BM25 + Sustantivos Clave + Grafo Sináptico Hebbiano + PPMI-SVD + Concept Hubs + Reranker Multicampo) logra **cobertura completa (875/875) dentro de la ventana Top-5 de trabajo del agente en este corpus evaluado**.
> - **R@1 = 91.77% (803/875):** Refleja la precisión exacta del primer candidato. En tareas con solapamiento léxico directo (`literal`, `pregunta_natural`), R@1 supera el 95%–99%. En tareas donde el vocabulario difiere radicalmente (`sinonimo` 56.36%, `por_tema` 63.08%), el sistema ubica el recuerdo dentro del Top-5 pero no siempre en Top-1. R@1 representa el área de optimización continua para el desempate fino sin embeddings densos.

---

## v36.3 — Corte operativo y bitácora de validación

**Producción v1** congela la base `0e403a7` (v36.2) como referencia operativa;
**v36.3** registra el cierre en DEV, no cambia la fórmula ni publica Stable.
La [nota de producción](docs/releases/PRODUCCION-v1.md) fija
`BIORAG_CANAL2_MODO=ancla_c3` y `BIORAG_NEURONA_ASOCIATIVA=1`. C3 ordena
Canal 2 con un modelo lineal congelado de 17 entradas (ver
[Estrella C3](#-estrella-c3--neurona-de-ordenamiento-de-asociaciones)); Fuerza solo decide el peso inicial
cuando las reglas ya decidieron que nace una co-ocurrencia. No altera tipo,
creación ni refuerzo. Los controles y reversión están en [`.env.example`](.env.example).

| Frente | Resultado que queda en la bitácora |
|---|---|
| Gate canónico | En v36.2, 921 cargados, 875 de recuperación: R@5 100 %, R@1 93,03 %, MRR .9566, 0/40 falsos positivos canónicos; C3 y Fuerza activos, sin campeón de re-ranqueo entrenado. También pasaron 27 pruebas dirigidas del cierre. |
| Comunicaciones y fuentes | En Tevrana la puerta de capacidad en sombra conservó las plazas y recuperó el fragmento en dos llamadas. La validación amplia de nacimientos, el seguimiento de fuentes etiquetadas y los efectos de refuerzos quedan separados. |
| Dormidos | La búsqueda profunda despertó 11/15 dormidos en el control; 4 de 103 raíces mostraron un recién despertado en C3 y 1 perdió un vecino no manual. No equivale a pérdida de evidencia demostrada. |
| Pista opcional y dos saltos | Una pista fuera de un top‑5 lleno llegó al fragmento por MCP sin desplazar vecinos en una sonda. Si el contexto de dos saltos ya devuelve el fragmento, no se cuenta como rescate adicional. Presupuesto de QA: hasta tres llamadas. |
| Pertinencia | El piloto mixto ganó `tempfile` pero introdujo falso respaldo en `budget`. Ni el filtro léxico ni la corroboración por score superaron el criterio en el conjunto CPython nuevo. Se quedan en QA, igual que la pista opcional; no se entrenó una neurona para este fin. |
| Comparación | Piloto con BM25, denso, grafo aleatorio e HippoRAG oficial, con victorias y derrotas por caso. La comparación completa misma máquina 1×/10×/100× y el tramo pendiente de comunicaciones se difieren a Producción v1.1. |

[Informe integral, trazas, cifras y procedimiento para un futuro paquete Stable](docs/CIERRE_VERSION_36_3.md).
`biorag update` actualiza una instalación desde su canal; **no construye ni
publica** el paquete Stable. `stage_stable.py` aplica el manifiesto, no copia
la memoria viva ni todo el checkout; `release_stable.py` empaqueta únicamente
el árbol revisado. Los recursos de inferencia de C3 ya viven en el producto:
`core/memory/c3_data/*.json` (verificados por SHA-256 al cargarse), declarados en
`pyproject.toml` (`package-data`) y en `release_manifest.toml`, junto con
`core/memory/anchor_c2.py`, `c3_inference.py` y `c3_units.py`. Ya no dependen de
`docs/` (`ebcfa31`). Este corte no publicó Stable. El [ensayo local posterior](docs/releases/ENSAYO_STABLE_V12.md) comprobó C3 desde el wheel y el ZIP instalados, y restauración sobre una base sintética pequeña; no sustituye el ensayo representativo.

---

## 🛡️ v36.0 — Motor robusto, operación y evaluación

> **Resumen del cierre y estado para integración:** [Cierre técnico de v36.0](docs/CIERRE_VERSION_36.md).
>
> **En una frase:** v36 reúne correcciones acotadas de escala para la búsqueda y los Concept Hubs, herramientas de evaluación y cambios operativos: destino canónico en `~/.biorag/memory_biorag.db`, configuración MCP y daemon opt-in. v35.1, v35.2 y v35.3 no fueron releases publicadas; los rótulos que aún aparezcan en algunos artefactos son referencias de trabajo. Los cambios aceptados se documentan juntos aquí bajo v36.0. Las mediciones se limitan a sus copias y benchmarks; no prometen invariancia universal ni equivalencia literal con un cerebro.

| Pieza | Estado en v36.0 |
|---|---|
| **Recuperación a escala** | Cuatro correcciones para casos concretos de crecimiento: fallback guiado por términos desconocidos, ventanas de candidatos por parecido trigram, límite al escape de dimensiones inferidas y protección de palabras reales contra falsos matches difusos. `BIORAG_ESCALA=1` por defecto; límites y benchmark debajo. |
| **BM25 de referencia** | Cuando las tablas FTS de referencia están disponibles, la expresión BM25 se conserva con independencia de `BIORAG_ESCALA`; ese interruptor apaga solo las ayudas de escala, no todo el ranking ni la búsqueda textual. |
| **Concept Hubs a escala** | Motor `escala` e índice invertido por defecto; pondera la frecuencia de los puentes y compite por recuerdo. Las palabras de función aportan como máximo 1 bit, no abren candidaturas por sí solas y el ángulo `ingenuo` no penaliza. `BIORAG_HUB_ESCALA=0` es una ablación. |
| **Diagnósticos de QA y hub** | `scripts/diagnostico_fallos.py` y `scripts/diagnostico_hub.py` copian la base de entrada a un directorio temporal; no escriben en la base fuente. Pueden generar archivos de informe, así que su salida también debe dirigirse a una ubicación elegida. |
| **QA clásica y honesta** | La QA clásica conserva el gate; el análisis honesto separa etiquetas obsoletas/ambiguas y sus métricas suplementarias. La medición con ruido es una línea distinta y no forma parte de la QA normal registrada aquí. E2c/E2e fueron rechazadas/revertidas, no son funciones activas de v36. |
| **Cortex desacoplado (`~/.biorag/`)** | Ruta canónica de usuario fuera del repo; el instalador intenta migrar la base legacy y, si ya existe destino, crea copias de respaldo antes de resolver el conflicto. `BIORAG_PATH` y el fallback legacy siguen aplicando. |
| **Instalador (`install.py`)** | Automatiza la detección y escritura de configuración para clientes compatibles; el resultado depende del entorno y debe validarse en cada plataforma. |
| **Detección de API OpenCode** | Comprueba los paquetes locales y el schema disponible; si no hay evidencia, usa el fallback definido en código. |
| **QA de neurona de ranking** | `--con-neurona` compara el orden de la fórmula y el de la neurona; si la copia no tiene neurona, pregunta antes de entrenarla sobre esa copia. `--si` permite confirmarlo de forma no interactiva. No entrena en la base original. |
| **Compatibilidad Python** | El paquete requiere Python `>=3.11`; CI contempla Python 3.11 y 3.12. |
| **Transporte Antigravity** | La configuración MCP generada usa `stdio`; esta versión no instala un servicio SSE de systemd. |
| **Control del daemon (`La Hormiguita`)** | `BIORAG_DAEMON_ENABLED=0` por defecto; el servidor MCP solo intenta iniciarlo si se habilita explícitamente. Esto controla el proceso de mantenimiento; no implica borrar asociaciones, apagar SDM ni cambiar su fallback predeterminado. |
| **Comando de parada (`--stop`)** | Solicita `SIGTERM`, espera hasta 30 s y puede recurrir a `SIGKILL` si el proceso no termina. No es una garantía de cierre limpio en todos los casos. |
| **Pruebas unitarias y QA** | Pytest registrado en copia aislada: 852 passed/18 skipped. QA oficial re-ejecutada en copia fresca del snapshot: 921 casos, `[GATE] OK` (R@5 100.00%, R@1 93.03%, MRR 0.9566, FP 0/40); resultados en `scripts/qa_metrics.json`. Ninguna corrida usó la DB viva; el match/tag final queda a cargo del usuario. |

### Evidencia de escala en copias controladas

**Buscador (`BIORAG_NEURONA=0`, `PYTHONHASHSEED=1`, QA de 921 casos).** La comparación emparejada de cada copia, antes y después de las cuatro correcciones, no encontró categorías que bajaran frente a su propio control sin arreglos. Estos son los resultados posteriores a las correcciones:

| Copia | Recuerdos | R@1 | R@5 | MRR | FP |
|---|---:|---:|---:|---:|---:|
| S0 | 866 | 92.57% | 100.00% | 0.954 | 0/40 |
| A640 | 1506 | 93.03% | 99.77% | 0.956 | 0/40 |
| T1000r | 1866 | 92.80% | 99.89% | 0.955 | 0/40 |
| T3000r | ~3866 | 92.57% | 99.54% | 0.953 | 0/40 |

El relleno temático no copiaba las preguntas de la QA. El resultado no garantiza invariancia para toda memoria: siguen documentados empates en consultas de una palabra y dos fallos de ranking en T3000r donde un recuerdo que repite una palabra vence al que cubre todas las palabras de la pregunta. Ver [informe](scripts/experimentos/escala_recall_20261025/README.md), [tabla completa](scripts/experimentos/escala_recall_20261025/tabla_final.txt) y pruebas [`test_escala.py`](tests/test_escala.py) / [`test_escala_motor.py`](tests/test_escala_motor.py).

**Concept Hubs (`BIORAG_NEURONA=0`, `PYTHONHASHSEED=1`, misma QA).** H-mitad y H-todos se construyeron en copias con puentes derivados heurísticamente del contenido, no de paráfrasis redactadas por un agente. La tabla recoge la configuración final, después de neutralizar el multiplicador del ángulo `ingenuo` en 1.0:

| Copia | Hubs | R@1 | R@5 | MRR | Fallos | FP |
|---|---:|---:|---:|---:|---:|---:|
| S0 | 6 | 93.14% | 100.00% | 0.9573 | 0 | 0/40 |
| H-mitad | 436 | 93.03% | 100.00% | 0.9569 | 0 | 0/40 |
| H-todos | 866 | 93.83% | 100.00% | 0.9619 | 0 | 0/40 |

En el diagnóstico de **hub solo** sobre 921 consultas, los errores con confianza ≥0.8 bajaron de 255 a 3 en H-todos y de 216 a 11 en H-mitad; el tiempo medido por consulta pasó de ~593 a ~8 ms y de ~284 a ~4 ms, respectivamente. Es una prueba acotada a esas copias, no una latencia de producción. Límite importante: en H-todos la categoría `sinonimo` bajó en R@1 de 65.45% a 58.18% aunque R@5 subió de 98.18% a 100%; el informe atribuye los casos perdidos a empates que antes se resolvían por orden alfabético. No se oculta esa diferencia. Ver [informe](scripts/experimentos/hub_escala_20261025/README.md) y [resultado final](scripts/experimentos/hub_escala_20261025/tabla_final.txt); las pruebas [`test_hub_escala.py`](tests/test_hub_escala.py) ejercitan competencia sintética de hasta 3.000 hubs.

---

### 1. Aislamiento Físico del Cortex (`~/.biorag/memory_biorag.db`)

Las versiones anteriores podían resolver la base dentro del árbol del proyecto. En esta versión, el destino canónico de una instalación nueva está en `~/.biorag/memory_biorag.db`, lo que reduce la exposición accidental a operaciones sobre el repositorio; no impide que un argumento explícito o `BIORAG_PATH` seleccione otra ubicación.

La implementación actual:
* **Migración legacy:** `install.py` busca `MemoryBioRAG_Data/memory_biorag.db` e intenta `PRAGMA wal_checkpoint(TRUNCATE)`; si el checkpoint falla, emite una advertencia y continúa. Si el destino no existe, mueve la base sin crear primero una copia de respaldo. Si el destino ya existe, copia ambas bases a `~/.biorag/backups/`; luego conserva el destino cuando su tamaño no es menor, o lo reemplaza por la base legacy si esta es mayor. No combina las dos bases ni compara su contenido.
* **Límite de la migración:** el movimiento de `.db`, `-wal` y `-shm` no constituye una transacción atómica de conjunto. No debe describirse como migración atómica ni como garantía absoluta contra pérdida de datos.
* **Resolución de rutas (`core/paths.py`):** argumento explícito → `BIORAG_PATH` → base de usuario existente → base legacy existente → destino predeterminado de usuario.
* **QA:** la QA oficial usa su snapshot de referencia; esta descripción no implica que se haya ejecutado el gate completo para cada árbol de trabajo.

---

### 2. Instalador de configuraciones MCP para clientes compatibles

El instalador `python3 install.py` automatiza la detección y escritura de configuración para las plataformas que reconoce. La instalación y el handshake deben verificarse en cada entorno compatible; el código no garantiza que cualquier cliente o configuración local quede operativo sin intervención.
* **Transporte MCP:** las entradas generadas usan `stdio` (OpenCode tiene un formato de configuración propio).
* **OpenCode:** detecta la API de plugin a partir de paquetes locales y del schema disponible, con un fallback definido en código.
* **Antigravity:** genera una entrada MCP `stdio`; esta versión no instala un servicio SSE ni una unidad de `systemd --user`.
* **Hermes:** incluye un parcheador para la sección `mcp_servers.biorag` en YAML.
* **Otros clientes:** las rutas y claves configuradas están definidas en `install.py`; la existencia de una entrada escrita no sustituye una prueba real de conexión.

---

### 3. Detección de API de OpenCode: Los Tres Guardias en Cascada

En lugar de parsear la salida de texto de `opencode --version` (que puede cambiar de formato entre releases), el instalador inspecciona el contrato real:
1. **Guardia 1 (Módulos instalados en disco):** Comprueba si existe `~/.config/opencode/node_modules/@opencode/plugin` (API v2) o `@opencode-ai/plugin` (API v1 legacy).
2. **Guardia 2 (Schema formal):** Lee el atributo `$schema` de `cli.json` (ej: `https://opencode.ai/v2/cli.json` → API v2).
3. **Guardia 3 (Fallback seguro):** Asume por defecto la versión moderna (v2) para garantizar compatibilidad hacia adelante.

---

### 4. Protocolo de Parada Prudente y Control de La Hormiguita

* **Desactivada por defecto:** `BIORAG_DAEMON_ENABLED=0`. El servidor MCP ya no spawnea procesos de fondo a espaldas del usuario a menos que se configure explícitamente en el entorno (`BIORAG_DAEMON_ENABLED=1`).
* **Nuevo comando CLI `--stop`:**
  ```bash
  python3 graph_maintenance_daemon.py --stop
  ```
* **Parada solicitada con límite:**
  Si el demonio se encuentra a mitad de una transacción reflexiva o podado de sinapsis en SQLite (`self.en_ciclo = True`), la señal `SIGTERM` solicita el cierre ordenado, pero no garantiza que el ciclo termine dentro del timeout. El ciclo en curso puede concluir antes de que venza la espera; si el proceso sigue vivo a los 30 segundos, el código intenta `SIGKILL`, por lo que no se garantiza un cierre limpio en todos los casos. Durante la espera, el comando imprime avisos periódicos.

---

## Correcciones contextuales — v36.2

También desde terminal: `biorag correcciones registrar`, `revisar` y `confirmar`,
con el mismo servicio del MCP. Empieza con `biorag correcciones --help` y la
[guía CLI paso a paso](docs/CORRECCIONES_CLI.md). Registrar no aprueba: revisa evidencia
y confirma explícitamente con digest y request-id.

El MCP real incorpora `registrar_correccion`, `revisar_correccion` y `confirmar_correccion`. `recordar` y `buscar` aceptan `contexto_vigencia` explícito: priorizan evidencia aprobada sin quitar históricos ni alterar scores. Las correcciones están habilitadas por defecto únicamente en stdio local confiable (`BIORAG_CORRECTIONS=0` las desactiva); no se habilitan sobre SSE. El agente suministra contexto, valores y fechas explícitos; el motor no interpreta el idioma del mensaje. Ledger y aristas `ctx_*` se confirman en una transacción de la misma DB (compatible con WAL), sin sobrescribir `largo_plazo` ni `sinapsis`.

Configuración, seguridad, bootstrap sin fixtures y límites: [Guía v36.2](docs/CORE_V36_2.md). No se infiere intención libre ni se aprueba por mera lectura. La QA del laboratorio es antecedente, no una certificación automática de esta integración.

## 🧭 Recorrido de versiones: qué está integrado y qué queda abierto

Este README es también una bitácora. Las cifras, diagramas y fragmentos de código de versiones anteriores describen su corte original; no son instrucciones de instalación ni prueba del estado actual.

| Versión | Qué incorporó | Cómo leerla hoy |
|---|---|---|
| **v34.0–v34.1** | Neurona de ranking final con la fórmula manual como referencia; mejoras en su aprendizaje local. | No es Estrella C3: reordena resultados de búsqueda cuando hay un modelo compatible entrenado. |
| **v35.0** | Evaluación de la neurona asociativa y protección de enlaces manuales. | Antecedente experimental de Fuerza de vínculo. No describe el cableado actual del Canal 2. |
| **v36.0** | Robustez de búsqueda y Concept Hubs, diagnósticos, aislamiento de datos y operación del MCP. | Cierre histórico; sus benchmarks no equivalen al gate de v36.3. |
| **v36.1** | Infraestructura del canal Stable: staging, empaquetado, instalación y comprobación de actualizaciones. | Hito de infraestructura, no número de release del canal Stable. |
| **v36.2** | Propuesta, revisión y aprobación de contexto explícito en core y MCP. | Base del corte operativo documentado en [Producción v1](docs/releases/PRODUCCION-v1.md). |
| **v36.3** | C3 congelada, Fuerza de vínculo, evidencia de QA y preparación trazable de cortes Stable. | Integrada en `master` mediante el [PR #32](https://github.com/dennysjmarquez/MemoryBioRAG/pull/32), con suites Python 3.11/3.12 y smokes de instalación/MCP en Linux, macOS y Windows aprobados. No fue una publicación Stable. |

**Planes, no versiones publicadas.** Memoria episódica persistente y recuperación por intención se documentaron como propuesta bajo v37; no deben confundirse con las señales temporales que ya existen. v38 fue una etiqueta tentativa para trabajo neuronal posterior, no un compromiso de entrega. En el Canal 2 se mantiene C3 congelada; 4A.4 sigue sellada y la rareza local no se activó. La revisión de enlaces después de nacer no forma parte del corte operativo.

---

### Comandos de QA: suite, gate y sondas

| Comando | Qué ejecuta |
|---|---|
| `./scripts/run_qa_suite.sh` | Suite normal: incluye el resumen del piloto C3 y la sonda de Fuerza antes del gate canónico. |
| `./scripts/run_qa_suite.sh --qa-only` | Solo el evaluador canónico de 921 casos; omite ambos bloques exploratorios. |
| `./scripts/run_qa_suite.sh --canal2` | Solo el piloto sintético de Estrella C3 por MCP; emite trazas JSON y no ejecuta el gate. |
| `./scripts/run_qa_suite.sh --fuerza-vinculo` | Solo la sonda sintética de peso inicial y visibilidad en C3; no evalúa recuperación de fuentes ni ejecuta el gate. |

`--canal2` y `--fuerza-vinculo` se usan solos. Las sondas no cambian el veredicto del gate ni prueban protección en producción.

Para retomar decisiones, resultados y límites de las piezas de memoria, ver la [bitácora de decisiones](docs/BITACORA_DECISIONES_MEMORIA.md).

## Fuerza de vínculo — estado actual

**Activa por defecto. Su única función es poner el peso de nacimiento de nuevas sinapsis `co_ocurrencia`**, tanto de sesión como de comunicaciones. El motor decide primero si el enlace nace, sus extremos y su tipo; solo entonces le pide a Fuerza un peso. Esto no se aplica a los enlaces existentes, los manuales ni los demás tipos de enlace.

- **Peso inicial:** cinco señales producen una fuerza `f`; el peso neuronal es `0,50 + 0,50 × f`, redondeado y limitado a `0,90`. Si el cálculo no está disponible o falla, se usa el peso histórico de esa ruta.
- **Fuera de su función:** no decide qué enlazar, no poda, no reescribe pesos antiguos, no modifica el refuerzo posterior y no reordena resultados ni vecinos directamente. Un peso de nacimiento sí puede cambiar qué vecinos alcanzan el umbral de visibilidad de Estrella C3. C3 es una pieza distinta.
- **Configuración:** `BIORAG_NEURONA_ASOCIATIVA=0` y reinicio recuperan el cálculo histórico para nacimientos futuros, sin cambiar pesos ya guardados.
- **Evidencia:** el [piloto pareado por MCP](docs/PILOTO_FUERZA_VINCULO_MCP.md) observó rescates y una pérdida protegida. La protección enlace por enlace se probó en sombra y **no está integrada**. La sonda rápida aparece en `./scripts/run_qa_suite.sh`; aislarla con `./scripts/run_qa_suite.sh --fuerza-vinculo`. No sustituye el gate de 921 casos.

## 🧬 Novedades de la Versión v35.0 — La Neurona Asociativa (sináptica)

> **Archivo histórico.** La ilustración, el estado y las propuestas de esta sección corresponden al cierre de v35.0. Para el comportamiento vigente, ver [Fuerza de vínculo — estado actual](#fuerza-de-vínculo--estado-actual).

<p align="center">
  <img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/neurona_asociativa_biorag.jpg" alt="La neurona asociativa de BioRAG: un cuerpo dentro de la silueta de un hipocampo, cinco dendritas que tocan dos recuerdos y un puente de luz que nace entre ellos" width="100%">
</p>
<p align="center"><em>La neurona asociativa de BioRAG (ilustración). El cuerpo vive dentro de la silueta de un hipocampo, la parte del cerebro que decide qué se une con qué. Sus cinco dendritas representan señales de texto, tiempo y etiquetas. El puente de luz simboliza el enlace: la imagen no describe quién decide el nacimiento ni garantiza distinguir el ruido.</em></p>

> **Contexto histórico (v35):** este bloque documenta el prototipo de la **neurona asociativa**, antes de su integración como Fuerza de vínculo. Mira dos recuerdos y responde una sola pregunta: **¿de verdad tienen que ver?** Nace calibrada de fábrica, no aprende de tu memoria, puntúa pares con señales acotadas y se examinó también mediante revisión humana.

**Estado honesto al cerrar la v35.** La neurona está **construida, calibrada, examinada y cerrada**, pero **todavía no decide nada dentro del motor**:
- Se probó que pusiera el peso de nacimiento de cada sinapsis (`dd85fcf`). La búsqueda dio exactamente igual, así que **se revirtió** (`76fe11c`).
- Se probó en una simulación que cortara sinapsis al nacer. **Baja el recall con cualquier umbral**, así que se descartó.
- Su lugar natural, ya medido en una copia, es **elegir qué asociaciones ve el agente**. Queda para la próxima versión, medido antes y después.

La v35 sí cambia dos cosas en el motor (ver [Otros cambios de la v35.0](#otros-cambios-de-la-v350)):
- los **enlaces que hace el agente** ya **no los borra nunca** el sistema;
- el servidor MCP **ya no le sugiere** al agente qué vincular ni qué desvincular.

| Pieza | Estado en v35.0 |
|---|---|
| Neurona asociativa (`core/neurona_asociativa.py`) | ✅ Construida, cerrada (no aprende), con pruebas propias |
| ¿Decide dentro del motor? | ⏸️ Todavía no. Probado y revertido (peso); probado y descartado (cortar) |
| Enlaces del agente (`manual`, `manual_v7`) | ✅ **Intocables** para el sistema; solo `desvincular` los borra |
| Sugerencias MCP de vincular / desvincular | ✅ **Quitadas** (las herramientas `vincular` y `desvincular` siguen) |
| QA oficial antes y después de todos los cambios | ✅ **Idéntica**: Recall@5 100.00 % · Recall@1 91.89 % · MRR 0.950 · FP 0/40 · `[GATE] OK` |
| Pruebas | ✅ **430/430** |

![El viaje de la neurona asociativa](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/figuras/02_el_viaje.png)

### 1. Por qué existe

BioRAG guarda recuerdos y los **une** con sinapsis (el grafo). En la memoria de Dennys hay **851 recuerdos activos y 13,342 conexiones**. Casi todas las crean **cinco reglas automáticas**:

| Regla automática | Sinapsis que creó |
|---|---:|
| `sinonimo_explicito` (comparten un sinónimo) | 5,863 (42 %) |
| `pmi_hebbiano` (aparecen juntas) | 2,359 |
| `co_ocurrencia` | 2,108 |
| `co_nombre` (se parecen en el nombre) | 1,558 |
| `co_semantica` | 1,226 |

Esas reglas unen por coincidencias. Ninguna se pregunta **si los dos recuerdos de verdad tienen que ver**. Lo medimos de tres formas:

1. **Examen a mano.** Dennys juzgó 99 pares de su memoria. Entre las sinapsis automáticas, cerca del **45 % son buenas** (margen 32–59 %). Más o menos la mitad es ruido.
2. **El peso de hoy no separa nada.** Con el peso que reciben hoy, los 381 enlaces hechos por personas quedan **por debajo** del resto (AUC **0.271**, peor que tirar una moneda).
3. **En el experimento de v35**, la Hormiguita usaba Gemini como juez de poda. Es una API externa: cuesta dinero, necesita internet, puede responder distinto ante el mismo par y además se equivoca. De 15 pares que Gemini sacó, Dennys dijo que **6 sí tenían que ver**.

**En el cerebro**, quien decide qué se une con qué es el **hipocampo**. Funciona por partes:
- la **corteza entorrinal** le trae las señales;
- el **giro dentado** separa lo que se parece pero no es lo mismo;
- **CA3** guarda la red de asociaciones;
- **CA1** compara y decide.

BioRAG ya tenía la entrada (las señales) y la red (el grafo y la SDM). **Le faltaba el juez.** Esta neurona es ese juez.

![De tu hipocampo a la neurona](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/02_hipocampo.png)

### 2. Qué tipo de neurona es

| Pregunta | Respuesta |
|---|---|
| **Arquitectura** | **Una neurona logística**: 5 entradas ("agujas") → Σ → curva sigmoide → **fuerza** de 0 a 1. Son **6 números** en total (un sesgo y 5 pesos). |
| **Qué responde** | ¿Los recuerdos A y B tienen que ver? `fuerza ≥ 0.6` = sí con confianza; `< 0.6` = dudoso. |
| **De dónde salen sus pesos** | **De fábrica**. Se calibraron a mano sobre **7 memorias públicas** muy distintas (noticias en inglés y en español, un diccionario, relatos, código Python, un chat real y la obra de Machado de Assis en portugués). Cada una trae su propia verdad, por ejemplo "mismo tema" o "misma clase". |
| **Qué aprende de tu memoria** | **Nada.** Es **cerrada**: nace calibrada, como las neuronas con las que nacemos. No memoriza tu memoria ni la de nadie. |
| **Qué sí mide de cada memoria** | Solo lo necesario para leerla: la rareza de cada raíz, un espacio semántico de 100 dimensiones y **dos llaves**. Las llaves dicen si en *esa* memoria el tiempo y las etiquetas coinciden con el texto. Todo se mide solo, sin respuestas correctas. |
| **Idiomas** | El prototipo no usa listas por idioma. La evidencia se limita a las memorias del experimento; no garantiza igual calidad en cualquier idioma. |
| **Cuánto cuesta** | La fórmula puntúa un par con un número fijo de señales; preparar el estado o recorrer candidatos no tiene costo constante. El estado se arma una vez sobre un máximo de **2,000 recuerdos** y se rehace cuando la memoria crece un 10 %. Solo usa numpy, sin GPU ni APIs. |
| **Dónde vive** | `core/neurona_asociativa.py` (versión `asoc-1`). El artefacto se guarda en dos tablas propias: `neurona_asociativa_estado` y `neurona_asociativa_raices`. |
| **Interruptor** | `BIORAG_NEURONA_ASOCIATIVA=0` la apaga. Al cierre de v35 el motor no la llamaba. Para el efecto vigente, ver el estado actual arriba. |

![Modelo asociativo de v35: cinco señales para puntuar un par](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/figuras/01_neurona_del_motor.png)

La figura presenta la puntuación del par en v35. Su marca `0,60` corresponde al examen de esa etapa: **no es un filtro de nacimiento en v36.3**. El peso inicial en el motor actual sigue la regla descrita en [Fuerza de vínculo](#fuerza-de-vínculo--estado-actual).

**La inspiración biológica (es inspiración, no simulación):**

| En el cerebro | En la neurona asociativa |
|---|---|
| Corteza entorrinal (trae la información) | Las **agujas**: lo que se mide del par |
| Giro dentado (separa lo parecido de lo igual) | `rareza_max`: compartir una pista **rara** vale más que compartir una palabra común |
| Corteza (significado) | `parecido` y `semantica` |
| **Células de tiempo** (lo que se vive junto se une) | `episodio`: guardados cerca en el tiempo. Es la aguja que más pesa (×4) |
| Esquemas de la corteza prefrontal | `etiquetas`: dims compartidas |
| CA1 (compara y decide) | El Σ y la curva: la **fuerza** |
| CA3 (la red de asociaciones) | El grafo y la SDM que **ya existían** en BioRAG |
| Homeostasis (no dejar que algo domine todo) | Las **llaves**: el tiempo y las etiquetas valen solo si en esa memoria coinciden con el texto |

### 3. La fórmula: un piso a mano, calibrado y cerrado

```
z      = −1 + 2·parecido + 1·semantica + 1·rareza_max + 4·episodio·llave_tiempo + 1·etiquetas·llave_dims
fuerza = 1 / (1 + e^−z)
```

| Aguja | Pregunta que hace | Peso | Por qué ese peso |
|---|---|---:|---|
| `parecido` | ¿Usan las mismas palabras? (coseno tf-idf de raíces) | 2 | La señal más estable en las 7 memorias |
| `semantica` | ¿Significan lo mismo? (LSA, 100 dimensiones) | 1 | Rescata pares que dicen lo mismo con otras palabras |
| `rareza_max` | ¿Comparten una pista muy rara? | 1 | Compartir "nefrona" dice más que compartir "sistema" |
| `episodio` | ¿Se guardaron cerca en el tiempo? | 4 | Es lo que más pesa en el cerebro. Solo vale si la llave dice que en *esa* memoria el tiempo coincide con el texto (en la de Dennys, la llave vale 0.48). Si pasaron más de 7 días reales, no cuenta. |
| `etiquetas` | ¿Comparten dims? | 1 | Igual, con su propia llave (0.36 en la de Dennys) |

**Un par real, paso a paso.** Es uno de los enlaces que Dennys puso a mano. Casi no comparten palabras (`parecido` 0.04), pero comparten una pista rara (0.50) y se guardaron cerca en el tiempo (0.44, ya pasado por la llave). La suma da z = 1.65, y eso da una **fuerza de 0.84**. A la izquierda se ven las 12 agujas medidas; en la suma entran solo las 5 de la fórmula. La nota de abajo ("top 10") viene de la competencia del experimento, que el motor no usa.

![Un par real, paso a paso](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/03_un_par_paso_a_paso.png)

**Las llaves: cada memoria decide sola si confía en el reloj y en las etiquetas.** La llave compara qué tan parecidos son, por texto, los recuerdos que el reloj (o las etiquetas) junta, contra pares al azar. No usa ninguna respuesta correcta. Si no hay relación, la llave se cierra: con un reloj al azar da casi 0, y una prueba automática lo verifica. Por eso el tiempo cuenta casi entero en un chat (llave 0.74), casi nada en noticias (0.10) y a la mitad en la memoria de Dennys (0.48).

![Las llaves de auto-regulación](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/06_auto_regulacion.png)

Se midieron **12 agujas**. Solo 5 entran en la fórmula, porque las otras 7 no ayudaban en las 7 memorias a la vez. También se descartaron, con pruebas:
- **Competencia** (cada recuerdo se queda con sus K socios más fuertes): conserva pares débiles y suelta buenos.
- **Coacceso** (recuerdos que se piden juntos): AUC 0.459, no separa.

La neurona **tiene una parte que puede aprender, pero queda apagada.** Probamos una corrección aprendida sobre la fórmula:
- con cada memoria por separado ganaba hasta +4.55 puntos;
- con todas juntas, lo que una ganaba otra lo perdía (la "balanza").

Para servir en cualquier memoria, **la fórmula a mano es mejor**. La corrección queda en escala 0, por decisión de Dennys: la neurona asociativa **no aprende**.

![El banco de agujas](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/04_banco_agujas.png)

![La balanza: por qué la parte que aprende queda apagada](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/11_balanza_aprender.png)

### 4. Cómo se examinó

**4.1. En memorias que nunca vio.** Para cada memoria se volvió a calibrar la fórmula **sin mirarla** (con las otras 6) y después se le tomó examen. La AUC es la probabilidad de que un par que sí tiene que ver saque más fuerza que uno que no: 0.5 es azar y 1.0 es perfecto.

| Memoria | Idioma | Pares | Sí tienen que ver | Regla simple (Jaccard) | **Neurona** |
|---|---|---:|---:|---:|---:|
| noticias (Reuters) | en | 47,175 | 26.5 % | 0.834 | **0.882** |
| diccionario (WordNet) | en | 40,225 | 2.9 % | 0.843 | **0.902** |
| relatos (Brown) | en | 27,195 | 5.8 % | 0.915 | **0.994** |
| código (librería de Python) | Python | 31,223 | 6.9 % | 0.900 | **0.927** |
| chat real (NPS) | en | 24,746 | 23.2 % | 0.627 | **0.911** |
| noticias (EFE) | es | 16,359 | 6.4 % | 0.915 | **0.997** |
| Machado de Assis | pt | 25,782 | 8.9 % | 0.758 | **0.962** |

Promedio **0.939**; el peor caso es **0.882**. En las 7 memorias, la neurona supera a la regla simple.

![Examen en memorias nunca vistas](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/07_examen_nunca_vista.png)

**4.2. En la memoria real de Dennys, que tampoco vio.** En la DB hay dos jueces: lo que unió una persona o el agente (381 enlaces) y lo que juzgó Gemini.

| Prueba | Peso de hoy | **Neurona** |
|---|---:|---:|
| Enlaces humanos vs el resto (AUC) | 0.271 | **0.868** |
| Enlaces humanos vs lo que Gemini sacó (AUC) | — | **0.930** |
| Fuerza típica (mediana): humanos / Gemini confirmó / Gemini sacó | — | **0.75** / 0.45 / 0.40 |

![Tu memoria: tres jueces](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/08_tu_memoria_tres_jueces.png)

**La huella:** para cada aguja, el valor típico de los enlaces humanos (verde) y el de lo que Gemini sacó (rojo). Cuanto más larga la barra, más ayuda esa aguja a distinguirlos. Las que más separan son `pistas_raras`, `mutuo` y `semantica`.

![La huella en tu memoria](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/05_huella_en_tu_memoria.png)

**4.3. Examen a mano.** Dennys leyó los 100 pares con el texto completo de cada recuerdo y contestó 99.

| Resultado | Valor |
|---|---|
| AUC de la fuerza en los 99 pares | **0.73** (margen 0.62–0.83) |
| Pares con fuerza **≥ 0.6** | 31 «sí» de 42 (74 %) |
| Pares con fuerza **< 0.6** | 16 «sí» de 44 (36 %) |
| Sinapsis que **ya existen** con fuerza ≥ 0.6 | **13 buenas, 1 mala** |
| Sinapsis existentes: neurona vs peso de hoy (AUC) | **0.77** vs 0.63 |
| Pares que **no existen** y la neurona propone | **12 «sí» de 15** (80 %) |
| Sinapsis automáticas buenas (estimado) | ~45 % (32–59 %) |

La neurona no es perfecta, pero **juzga como una persona mucho mejor que el peso de hoy**, y encuentra enlaces buenos que hoy no existen.

### 5. Qué se probó en el motor de v35 — evidencia histórica

Todo se midió con la QA oficial (875 búsquedas), en **copias** del snapshot. Nunca se tocó la DB real.

**5.1. Poner el peso de nacimiento (experimento 12) → revertido.** Con la neurona fijando el peso de cada sinapsis nueva, la QA salió **idéntica**, incluso repesando todas las sinapsis automáticas de una copia. La búsqueda casi no mira ese peso. Ordenar mejor los enlaces no es buscar mejor. Como no se podía demostrar una mejora, Dennys pidió revertirlo (`76fe11c`).

**5.2. Cortar sinapsis al nacer (experimento 13) → descartado.** Se simuló la neurona dejando nacer solo las sinapsis con fuerza suficiente, con la hormiguita apagada:

| Escenario | Sinapsis automáticas | Recall@5 | Recall@1 | MRR | Fallos | Pares del examen que quedan (buenos / malos) |
|---|---:|---:|---:|---:|---:|---|
| Hoy (con hormiguita) | 13,114 | **100.00 %** | 91.89 % | 0.950 | 0 | 26 / 29 |
| Hormiguita apagada | 15,864 | **100.00 %** | **92.00 %** | **0.951** | 0 | 30 / 36 |
| La neurona corta < 0.40 | 10,261 | 99.89 % | 91.77 % | 0.949 | 1 | 27 / 28 |
| La neurona corta < 0.50 | 3,847 | 99.66 % | 91.77 % | 0.948 | 3 | 18 / 11 |
| La neurona corta < 0.60 | 1,684 | 99.43 % | 91.66 % | 0.947 | 5 | 15 / 8 |
| Sin sinapsis automáticas | 0 | 99.43 % | 91.77 % | 0.948 | 5 | — |

![¿El ruido ayuda a buscar?](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/figuras/03_el_ruido_y_la_busqueda.png)

Lo que enseñó:
- **El "ruido" ayuda a buscar.** Sin las sinapsis automáticas se pierden 5 búsquedas.
- **Cortar baja el recall con cualquier umbral.** La regla de BioRAG es que el recall nunca baja, así que la neurona **no debe borrar**.
- **Apagar la hormiguita no bajó nada** (incluso sube un poco el primer puesto: por tema pasa de 63.08 % a 64.62 %). Es una simulación; la hormiguita **sigue igual en v35**.

**5.3. Su lugar: lo que ve el agente (medido, todavía no aplicado).** Junto a cada resultado, BioRAG le muestra al agente las **asociaciones** del recuerdo (el "canal 2"). Eso **no toca el ranking**. Si la neurona eligiera cuáles mostrar:

| Asociaciones mostradas | Total | Automáticas | Del agente | Recuerdos sin vecinos | Pares del examen visibles (buenos / malos) |
|---|---:|---:|---:|---:|---|
| Hoy | 3,173 | 2,466 | 691 | 22 | 5 / 8 |
| La neurona filtra ≥ 0.50 | 2,588 | 1,876 | 694 | 103 | **9 / 1** |
| La neurona filtra ≥ 0.60 | 2,024 | 1,303 | 698 | 225 | 10 / 1 |

![Lo que ve el agente](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/figuras/04_lo_que_ve_el_agente.png)

La muestra es chica (10 a 13 pares) y parte del examen se eligió con la fuerza de la neurona. Fue una **señal** del experimento v35, no una prueba firme ni una evaluación de Estrella C3.

### 6. Mapa histórico de v35 y contraste con v36.3

El mapa histórico muestra lo que funcionaba en v35 (línea llena) y los tres lugares donde la neurona puede entrar (línea punteada violeta). Eran propuestas de esa etapa, no funciones de la implementación actual.

![Diagrama histórico de v35: propuestas de integración, no estado actual](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/figuras/05_donde_va_en_el_motor.png)

1. **Propuesta histórica: reducir la dependencia de Gemini.** En ese diseño, la limpieza dependía de una API externa que cuesta, necesita internet y no siempre responde lo mismo. El cálculo del modelo era local y determinista; eso no establece un costo constante para recorrer un grafo. Además separa los enlaces humanos de lo que Gemini sacó con AUC **0.930**.
2. **Para que el agente vea asociaciones buenas.** Hoy, de los pares del examen que el agente llega a ver, hay más malos que buenos (5 / 8). Con la neurona filtrando, 9 / 1.
3. **Para proponer lo que falta.** El 31 % de los enlaces humanos nunca llega a ser candidato de ninguna regla automática. De los pares que la neurona propuso y no existían, Dennys aprobó el **80 %**.
4. **Para arreglar `vincular_por_sinonimos`**, la regla que más sinapsis crea (42 %). Con sus 5 mejores por recuerdo, la neurona encuentra **148** de los 381 enlaces humanos (fuerza media 0.711). Un arreglo a mano encontraba 122 (0.536).
5. **Porque cualquier memoria la puede usar desde el día uno.** Viene calibrada de fábrica y no necesita QA, ni respuestas correctas, ni entrenamiento. Sirve para una DB vacía de un tercero.

Estas eran motivaciones del laboratorio de v35, no un plan de ejecución vigente. En v36.3, **Fuerza de vínculo** asigna el peso inicial de coocurrencias nuevas y **Estrella C3** ordena los vecinos del Canal 2. Ninguna de las dos reemplaza a la Hormiguita.

### Otros cambios de la v35.0

**Los enlaces del agente son intocables (`8c7d476`).** Lo que une el agente (`vincular`, o `vincular_con` en `aprender`/`guardar`; tipos `manual` y `manual_v7`) es una decisión informada: el agente buscó antes de guardar (`busqueda_previa`). Antes, 9 de esos enlaces habían bajado de 0.5 por el decaimiento. Ahora el sistema los salta en todos los procesos que pueden debilitar o borrar:

| Proceso | Antes | v35 |
|---|---|---|
| Decaimiento del peso | Bajaba | No los toca |
| Borrado por peso < 0.05 | Podía borrarlos | No los toca |
| Poda LTD guiada | Podía podarlos | No los toca |
| Hormiguita: prefiltro, cuarentena, borrar o repesar | Podía sacarlos | No los toca |
| `desvincular` (el agente lo pide) | Borra | **Borra** (la decisión sigue siendo del agente) |

**El MCP ya no sugiere qué vincular ni qué desvincular (`0182ad4`).** Se quitaron los mensajes que empujaban al agente a crear o borrar enlaces. Las herramientas `vincular` y `desvincular` siguen en el MCP, y `vincular_con` en `aprender` no cambió. El agente decide solo, con lo que encontró en su búsqueda previa.

**Pruebas nuevas:**
- `tests/test_neurona_asociativa_motor.py` (fiel al experimento 11, costo constante, techo de la muestra y que guardar sigue usando los pesos a mano);
- `tests/test_enlaces_del_agente_intocables.py` (9 pruebas);
- `tests/test_sin_sugerencias_de_enlace.py` (4 pruebas).

Total: **430/430**. La QA oficial quedó **idéntica** antes y después de todos los cambios v35, con el mismo snapshot y la misma semilla (`PYTHONHASHSEED=1`).

### Límites (lo que no está probado)

- Se calibró con 7 memorias públicas y se examinó con **una** memoria personal. Faltan más memorias reales.
- El examen a mano lo hizo **una persona** con 99 pares. Parte de los pares se eligió con la propia fuerza de la neurona, lo que puede favorecerla.
- La QA oficial mide si el recuerdo correcto sale en la búsqueda, **no** la calidad de las asociaciones ni el peso. Por eso el experimento 12 salió "igual".
- Lo de la hormiguita apagada y el filtro del canal 2 se midió **en copias**. Ninguno está en el motor.
- No se comparó todavía *agente + BioRAG* contra *agente + base de datos vectorial*.
- El hipocampo es **inspiración**, no simulación.

En el corpus de ese experimento, el 69 % de los enlaces manuales tenía un par candidato automático. El 31 % restante no entraba al conjunto de candidatos. **Ser candidato no significa que el motor lo enlace ni que C3 lo muestre**:

![Cobertura de candidatos y límites del prototipo de v35](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/figuras/12_lo_que_falta.png)

### Dónde está todo

| Qué | Dónde |
|---|---|
| Diseño: el molde y dónde nacen las sinapsis | [Experimento 10 — Neuronas del motor](docs/Mi%20neurona%20en%20el%20sistema/experimento_10_neuronas_del_motor/) |
| Construcción, calibración, exámenes y las 12 figuras | [Experimento 11 — La neurona asociativa](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/) |
| Peso de nacimiento (revertido) | [Experimento 12 — La neurona en el motor](docs/Mi%20neurona%20en%20el%20sistema/experimento_12_neurona_en_el_motor/) |
| Enlaces del agente, ruido, cortar al nacer, canal 2 y cierre | [Experimento 13 — Enlaces del agente y ruido](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/) |
| La neurona | `core/neurona_asociativa.py` |

Las figuras se redibujan sin ninguna DB:
- `python dibujar.py` en la carpeta del experimento 11;
- `python dibujar.py` en la carpeta del experimento 13.

**Con esto, el tema de la neurona asociativa queda cerrado en la v35.**

---

## 🌱 Novedades de la Versión v34.1 — La neurona aprende sola de verdad

> **En una frase:** con v34.0, una memoria **nueva** casi nunca llegaba a encender la neurona. Con v34.1 lo logra en unas **20 consolidaciones**, sin perder nada en la QA oficial.

### Cuánto tarda en aprender sola (v34.1)

La neurona practica **1 vez por cada consolidación** de la memoria (`consolidar`, `sueno` o cerrar sesión con `contexto_fin`). `aprender` deja el recuerdo en corto plazo y todavía no cuenta: 10 `aprender` + 1 `consolidar` = 1 práctica.

En v34.0 cada práctica hacía **2 preguntas a 2 recuerdos**: usaba 0.4 s de los 3 s que tiene permitidos. Medido con una memoria nueva que crece (5 recuerdos y 1 consolidación por sesión), en 80 sesiones juntó 20 preguntas de estudio y 7 de control. Necesita 150 y 40, así que **nunca** se encendía.

v34.1 cambia solo **qué practica en cada consolidación**:

1. **Usa el tiempo que ya tenía:** hasta **8 recuerdos × 7 preguntas**, siempre dentro de los mismos **3 s**. El costo sigue fijo: no crece con el tamaño de la memoria.
2. **Pregunta a lo ancho:** primero la 1.ª pregunta de los 8 recuerdos, luego la 2.ª de los 8... Si los 3 s se acaban (memoria grande, búsquedas más lentas), las preguntas quedan repartidas entre muchos recuerdos distintos y no amontonadas en dos. Así conoce más recuerdos y no se acostumbra a pocos.
3. **Repasa primero lo que le falta:** al elegir recuerdos al azar, empieza por el grupo del examen (estudio o control) al que más le faltan preguntas.

| Memoria nueva, 5 recuerdos por sesión | v34.0 | **v34.1** |
|---|---|---|
| Examen listo (150 estudio + 40 control) | nunca | **sesión 16** |
| La neurona empieza a trabajar | nunca | **sesión 21** |
| Sesiones trabajando (de 80) | 0 | **60** (0 retiros) |
| Tiempo por consolidación | 0.65 s | 2.15 s (tope 3 s) |

**¿Se pierde algo? No.** QA oficial sobre una copia del snapshot, con el mismo número de prácticas (561):

| | R@5 | R@1 | MRR | FP | Agente (MCP) R@1 / R@5 |
|---|---|---|---|---|---|
| Fórmula a mano (piso) | 99.89 | 91.66 | .949 | 0/40 | 92.34 / 99.09 |
| v34.0 | 100 | 94.86 | .969 | 0/40 | 94.97 / 99.54 |
| **v34.1** | **100** | **94.74** | **.968** | **0/40** | **94.74 / 99.54** |

La diferencia es 1 caso de 875, el ruido normal entre dos entrenamientos. Ninguna categoría queda por debajo de la fórmula y el GATE da OK.

**Lo honesto:**
- **Primer intento descartado:** el primer diseño (8 × 7 preguntando recuerdo por recuerdo) bajó la QA a R@1 93.26: conocía un tercio menos de recuerdos. De ahí sale "a lo ancho".
- **Memoria muy chica:** con solo 2 recuerdos por sesión, el motor duerme los que no se usan y quedan ~25 despiertos. Con tan pocos la fórmula alcanza y la neurona no se enciende, que es lo correcto.
- **Despertar:** a igual tiempo hace menos prácticas (cada una usa sus 3 s). `despertar_neurona.sh` mantiene su default de 500 prácticas (ahora ~22 min con ~900 recuerdos).

Todo el detalle, con las salidas textuales: [Experimento 09 — Que aprenda sola de verdad](docs/Mi%20neurona%20en%20el%20sistema/experimento_09_aprende_sola_de_verdad/). Pruebas nuevas en `tests/test_neurona.py`: preferencia por el grupo que falta, recién consolidados primero y nunca dormidos, costo fijo al elegir (DB de 50 o 50 000 recuerdos) y preguntas a lo ancho.

---

## Neurona cortical-hipocampal — recuperación por corrección

**Candidato local, encendido por defecto; no publicado.** La CLI y el MCP local por stdio pueden añadir sugerencias separadas a partir de correcciones que hayas confirmado. No se habilita por HTTP/SSE. `evidencia-sombra` sigue siendo el comando de auditoría de pasajes sobre respaldos aislados.

```sh
python -m core.lifecycle
biorag rutas confirmar ID_DEL_RECUERDO --fallo 'alerta de espacio' --exito 'volumen agotado' --contexto 'servidor'
biorag rutas listar
biorag buscar 'volumen nuevo' --contexto-ruta 'servidor'
biorag buscar 'volumen nuevo' --sin-rutas
biorag rutas revocar ID_DE_CONFIRMACION
```

Los comandos usan `BIORAG_PATH` o la memoria configurada. Para operar sobre una copia ya preparada, añade `--db /ruta/copia.db` a `rutas confirmar`, `rutas listar` o `rutas revocar`; `confirmar` imprime el ID que luego recibe `revocar`. Las sugerencias aparecen solo en la primera página de la búsqueda por frase normal, incluso si la página ya está llena, sin reemplazar ni reordenar resultados. La ruta no despierta un recuerdo: si está dormido lo omite; si vuelve a activo, solo será elegible si conserva el sello original. Si una lista de pistas supera el límite o no se pueden examinar todas las rutas dentro del techo operativo, la CLI se abstiene en lugar de elegir por el orden de los IDs. El interruptor solo controla las lecturas, no el registro ni la revocación.

**Para agentes MCP:** `recordar` (y su alias `buscar`) activa `usar_correcciones: true` por defecto en stdio. Pasa `contexto_ruta: "servidor"` si esa pista ya se conoce; si lo omites, se consideran los `sustantivos_clave` y las `parafrasis` explícitas de esa llamada, sin usar `cat` como pista ni inventar contexto. Apaga una llamada con `usar_correcciones: false` o todas con `BIORAG_RUTAS_CORRECCION=0`. Ninguno borra confirmaciones.

Si hay coincidencia, aparece una clave hermana de `resultados` en el JSON:

```json
{
  "sugerencias_confirmadas": [
    {"concepto": "id_original", "contenido": "Vista previa…", "evidencia": [
      {"confirmacion": "id_confirmacion", "palabras_consulta": ["volumen"], "palabras_contexto": ["servidor"]}
    ]}
  ]
}
```

En la primera página con el canal activo, si no aplica la clave vale `[]`. `trazabilidad.rutas_correccion.estado` distingue `consulta_no_elegible`, `sin_coincidencia`, `con_sugerencias` y `error_lectura`. Este último indica un fallo interno al leer las rutas: `aportadas: 0`, sin detalles de la excepción. No equivale a una búsqueda sin coincidencias. Con el canal apagado, no se añaden estos campos. No cambia `resultados`, `total` ni la paginación. Solo propone recuerdos activos que superan el filtro de categoría; respeta la vista previa o `completo`. Para filtros de fecha, autor, dimensiones, rol o vigencia, búsqueda profunda, modo estricto u orden cronológico, omite sugerencias en lugar de saltarse el filtro. Un respaldo sin esquema sigue devolviendo la búsqueda normal.

**¿Para qué existe?** Si la consulta A no muestra el recuerdo buscado y una reformulación B permite identificarlo, la búsqueda normal no aprende por sí sola de esa corrección. La ruta guarda el episodio **confirmado** para que una tercera consulta, C, pueda recibir una propuesta independiente con su evidencia. No inventa recuerdos ni deduce que dos frases son equivalentes solo porque una precedió a la otra.

![Anatomía: agujas de consulta, contexto e identidad, con salida suplementaria](docs/Mi%20neurona%20en%20el%20sistema/imagenes/anatomia_cortical_hipocampal.svg)

### Agujas y algoritmo

| Aguja | Señal | Función |
|---|---|---|
| Consulta | Palabras compartidas con la formulación fallida o con la reformulación confirmada. | Abre sondas del índice invertido. Se excluyen palabras vacías y tokens de menos de tres caracteres de estas señales. |
| Contexto | Una coincidencia de contexto independiente: no vale repetir la misma pista de la consulta o de la formulación guardada. | Ayuda a distinguir el mismo texto en episodios distintos. Sin apoyo suficiente, la ruta se abstiene. |
| Identidad y procedencia | Confirmación explícita, ámbito y sello del nodo SQLite original. | Controla que la ruta siga vinculada al mismo recuerdo; un candidato no confirmado, revocado o incompatible no se convierte en evidencia. |

La vía de rutas guarda correcciones revocables en SQLite. Normaliza consulta y contexto, consulta hasta **8 listas de 8 entradas** (64 lecturas de entradas como máximo) y examina hasta **16 rutas distintas** en ese tramo. Vota por coincidencias léxicas respaldadas por contexto y aparta rutas rivales cuya evidencia observada no las distingue. Ordena por votos y devuelve hasta cinco IDs suplementarios, con las pistas y la confirmación que los respaldan. Estos límites no cubren el SQL del motor base ni garantizan que toda colisión sea visible. No requiere LLM ni GPU.

El **scorer cortical experimental** es otro brazo, no el algoritmo de esta ruta: compara consulta y contexto, por separado, con firma del recuerdo y contenido mediante cuatro señales de trigramas. Se ensayó preselección híbrida de palabras de firma y trigramas ponderados, hasta **32 sondas / 256 entradas / 64 evaluaciones** y umbral de ensayo **0,30**. No confundir esos controles con el camino que abre el pasaje en la CLI.

![Arquitectura en sombra: búsqueda base separada de la propuesta y acceso al original bajo autorización](docs/Mi%20neurona%20en%20el%20sistema/imagenes/flujo_cortical_hipocampal.svg)

### Salida y alcance de la evidencia

La página base se devuelve intacta: la salida suplementaria no rellena huecos ni desplaza resultados. En la auditoría `evidencia-sombra`, con una política local y referencias explícitas se puede abrir el fragmento original verificando su identidad y hash, comprobar vigencia declarada cuando la política lo exige y reportar qué requisitos están respaldados y cuáles faltan. Una propuesta no equivale a una respuesta confirmada ni a una declaración de autoridad o cobertura general.

En un episodio del respaldo real previo al último endurecimiento de pistas se verificaron **0 → 1 → 0 pasajes** (sin ruta, activa, revocada) sin cambios de página base. Se usó una política estática. No demuestra vigencia dinámica real, rescate fuera del pool bruto, transferencia a episodios inéditos ni invariancia ante todas las colisiones. Tampoco sustituye una QA del candidato exacto.

[Uso y ciclo de vida](docs/RUTAS_CORRECCION.md) · [Scorer y experimentos](docs/NEURONA_CORTICAL_SOMBRA.md) · [QA y límites de prepublicación](docs/QA_CORTICAL_PREPUBLICACION.md)

## 🧠 Estrella C3 — neurona de ordenamiento de asociaciones

**Qué hace.** En cada respuesta de `recordar`, el campo `asociaciones_enriquecidas` (Canal 2) muestra, para cada
recuerdo del top, algunos vecinos ya enlazados en el grafo. C3 decide **en qué orden** aparecen esos vecinos antes
del corte. No crea ni borra enlaces, no cambia los resultados principales (Canal 1), no recibe la pregunta y no
decide qué respuesta es verdadera: solo intenta que una pista útil no quede fuera de la lista por culpa de un
enlace fuerte pero poco informativo. El agente toma la pista, reformula y verifica contra la fuente.

**Cómo puntúa.** Es un **modelo lineal congelado de 17 entradas**: los coeficientes están fijos; las entradas se
calculan para cada candidato.
- 9 entradas *one-hot* del tipo de enlace y 1 con el peso crudo de la arista;
- 7 «agujas» de texto entre la raíz y el vecino: `C_tfidf`, `R_max`, `R_pistas`, `X_r0_max`, `X_r0_min`,
  `S_tem_idf` y `B_r0`. Usan una tabla de rareza congelada (`rareza_EV.json`), no las frecuencias de tu base;
- puntaje = `w · ((x − μ) / σ)`, sin capa oculta, sin bono posicional (ε = 0) y sin reentrenamiento en servicio.

Los pesos (`pesos_congelados_ciclo3.json`) se entrenaron en el laboratorio con bases de control públicas en
es/en/zh/ja, sin usar la base privada. Su huella SHA-256 se comprueba al cargarlos.

**Topes que conserva.**
- Los enlaces `manual` y `manual_v7` quedan arriba de todo y fuera del modelo.
- Se muestran hasta 5 vecinos por raíz, con un máximo de 2 `sinonimo_explicito`.
- Solo entran vecinos activos con peso de arista ≥ 0,50.

**Si algo falla.** Si C3 no puede hidratar o puntuar cualquiera de las raíces, **toda** la respuesta de Canal 2
vuelve al orden histórico; nunca se mezclan órdenes. C3 solo lee la base (consultas `SELECT` en lotes de 400).

**Configuración.** `BIORAG_CANAL2_MODO=ancla_c3` (por defecto en el MCP), `historico` (sin C3) o
`manual_estable` (control sin inferencia). Reiniciar el servidor MCP tras cambiarlo. La llamada Python
`obtener_asociaciones_enriquecidas(...)` conserva `ancla_c3=False` por defecto: el modo de entorno lo aplica el
servidor MCP.

**Lo demostrado y sus límites.**
- En la prueba sellada del laboratorio, el modelo mejoró el MRR@5 sobre el orden histórico en los 4 idiomas
  (Ciclo 3). Es evidencia de laboratorio en bases de control, no una certificación sobre tu memoria.
- En el Paso 4 ningún retador con capa oculta superó a este modelo en Validación (4A.3); por eso se sirve el
  lineal congelado. La prueba final 4A.4 queda sellada y sin ejecutar.
- La rareza es la del corpus de laboratorio: un término muy frecuente en tu base pero ausente de esa tabla
  cuenta como raro. El [experimento de rareza local](docs/Mi%20neurona%20en%20el%20sistema/neurona_sinaptica_estrella/rareza_local/RESULTADOS_RAREZA_LOCAL.md) terminó sin activación: hubo mejoras en el arnés, pero el costo superó el límite acordado y aparecieron pérdidas de posición en la base evaluada.
- El gate canónico de 921 casos mide Canal 1; no valida por sí solo el orden de Canal 2.

Detalle técnico, anatomía y evidencia: [Neurona Sináptica Estrella](docs/Mi%20neurona%20en%20el%20sistema/neurona_sinaptica_estrella/README.md).

### Canal 2: ordenar pistas, no resultados principales

La [neurona C3](docs/Mi%20neurona%20en%20el%20sistema/neurona_sinaptica_estrella/README.md) ordena los vecinos de cada recuerdo en `asociaciones_enriquecidas`. BioRAG ya recorría su grafo sin ella; C3 existe para evitar que un vínculo fuerte pero poco útil desplace la pista con la que el agente podría reformular y verificar su respuesta. Sus **17 entradas y pesos congelados** son distintos de la neurona de 29 entradas y seis unidades ocultas del canal 1, descrita abajo.

![Estrella C3: modelo lineal de 17 entradas y límites del Canal 2](docs/Mi%20neurona%20en%20el%20sistema/imagenes/anatomia_c3_canal2.svg)

**Comparación por MCP, con y sin C3:** `./scripts/run_qa_suite.sh --canal2` usa copias equivalentes de un episodio sintético. Emite JSON con las pistas que vio cada brazo, las consultas adicionales y si verificó la respuesta. En el episodio del telescopio, el histórico verificó **1/2 con 6 llamadas** y C3 **2/2 con 5**; la variante con selector no mejoró ese resultado. El comando no sustituye el gate canónico de 921 casos ni prueba superioridad general. El histórico sigue disponible con `BIORAG_CANAL2_MODO=historico`; C3 está activa por defecto en esta rama.

## 🧠 Novedades de la Versión v34.0 — La Neurona de BioRAG

<p align="center">
  <img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/neurona_biorag.jpg" alt="La neurona de BioRAG: 29 agujas que convergen en un cuerpo con 6 neuronas ocultas, protegido por un escudo, cuyo axón ordena los resultados" width="100%">
</p>
<p align="center"><em>La neurona de BioRAG (ilustración). Agujas doradas: las señales de la fórmula. Agujas celestes: lo que aporta el agente. Los seis orbes: las neuronas ocultas. El escudo: las capas de protección. Las tarjetas: los resultados que ordena.</em></p>

> **En una frase:** BioRAG ahora tiene una pequeña neurona que **aprende sola, mientras se usa, a ordenar mejor los primeros resultados**. Empieza siendo exactamente la fórmula a mano y **nunca puede quedar por debajo de ella**.

La versión **v34.0** es mayor porque cambia el **comportamiento del ranking**: por primera vez una pieza aprendida puede mover el orden de lo que recibe el agente. También cambian tres valores por defecto del servidor MCP (ver [Otros cambios de la v34.0](#otros-cambios-de-la-v340)). La API no se rompe: las llamadas MCP son las mismas.

### 1. Por qué existe

La fórmula de BioRAG suma 17 señales ("agujas") con **pesos fijos puestos a mano**: BM25 vale 0.25, el Concept Hub 0.20, PPMI 0.15… Esos pesos son buenos en promedio, pero **la importancia de cada aguja depende del contexto**:
- En una búsqueda literal manda BM25.
- En una búsqueda por sinónimo, BM25 casi no aporta y pesan más los sinónimos, el PPMI y el grafo.
- Cuando el agente manda `sustantivos_clave`, la evidencia en ese campo vale más que una coincidencia suelta en el contenido.

Un peso fijo no puede capturar eso. Por eso la fórmula llegaba al Top-5 en el 100 % de los casos, pero el **primer lugar** fallaba en las categorías difíciles: sinónimo 56 %, por tema 63 %.

La neurona aprende **cuánto vale cada aguja según el contexto** y corrige el orden **solo cuando está segura**.

### 2. Qué tipo de neurona es

| Pregunta | Respuesta |
|---|---|
| **Arquitectura** | Perceptrón multicapa chico: **29 entradas → 6 neuronas ocultas (tanh) → 1 salida**. **186 pesos** en total (W 6×29, b 6, v 6). |
| **Qué produce** | Una **corrección residual** c(x) que se **suma** al score de la fórmula. Con c(x) = 0 el motor es idéntico al de siempre: los pesos a mano son el **ancla** y el **piso**. |
| **Qué aprende** | *Learning to rank* por lista: entropía cruzada sobre el softmax del top-k, es decir, "que la respuesta correcta quede primera". |
| **De dónde saca las respuestas correctas** | **Autosupervisión**. Cuando un recuerdo se consolida, la respuesta correcta se conoce: es ese recuerdo. El recuerdo se hace sus propias preguntas y el motor las responde en silencio. |
| **Cuándo aprende** | **Al consolidar** (cuando un recuerdo pasa de corto a largo plazo: `consolidar`, `sueno` o `contexto_fin`), nunca al buscar. Así la búsqueda no paga el entrenamiento. Una práctica por consolidación, sin importar cuántos `aprender` hubo antes. |
| **Cómo decide si lo aprendido sirve** | **Campeón y retador**: el retador estudia; solo reemplaza al campeón si gana en un examen que **nunca estudió** (la guardia) y no daña ninguna categoría. |
| **Cuánto cuesta** | **Fijo por operación**: hasta 8 recuerdos × 7 preguntas por ciclo, siempre dentro de un tope de 3 s, y memoria de examen de tamaño fijo. El costo no crece con el tamaño de la memoria. |
| **Dónde vive** | `core/memory/neurona.py` (la neurona) y `core/memory/neurona_examen.py` (el autoexamen). Su estado se guarda en la tabla `neurona_estado` de la misma DB. |

**La inspiración biológica (es inspiración, no simulación):**

| En el cerebro | En BioRAG |
|---|---|
| Dendritas que reciben señales | Las **29 agujas**: 17 de la fórmula y 12 de lo que pasó después y de lo que aporta el agente |
| Interneuronas | Las **6 neuronas ocultas**, que combinan agujas (por ejemplo: "sinónimo alto + BM25 bajo + vino del agente") |
| Axón que modula | La **corrección** que reordena el top-k |
| Consolidación durante el sueño (*replay* del hipocampo) | Aprende **al consolidar**, repasando recuerdos |
| *Primum non nocere* | El **margen "primero no dañar"** |
| Homeostasis | **Piso** (no bajar de la fórmula) y **techo** (dejar de entrenar cuando ya no mejora y despertar si algo cambia) |

### 3. Anatomía exacta

<p align="center"><img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/anatomia_neurona.png" alt="Anatomía de la neurona: 29 señales con sus nombres, 6 neuronas ocultas tanh, suma de corrección y regla de orden" width="100%"></p>

**Las 17 agujas de la fórmula a mano** (las mismas que suma `_calcular_score_hibrido`):

| Aguja (`código`) | Qué mide |
|---|---|
| BM25 léxico (`bm25_norm`) | Coincidencia de palabras (FTS5), normalizada |
| dimensiones (`dim_score`) | Coincidencia en los 13 ejes semánticos |
| palabras en el nombre (`concepto_ratio`) | Cuánto de la consulta está en el nombre del recuerdo |
| sinónimos (`sinonimos_ratio`) | Cuánto de la consulta está en sus sinónimos |
| latente / cadena (`latcad`) | Conexiones latentes o en cadena del grafo (la mayor de las dos) |
| grupo (`grupo_score`) | Pertenencia a un grupo temático |
| temático (`tematico_g`) | Afinidad temática (solo cuenta si hay evidencia léxica) |
| asociaciones (`asoc`) | Grado en el grafo sináptico (asociaciones / 20, tope 1) |
| predicados (`pred_score`) | Roles semánticos (SRL) |
| PPMI-SVD (`ppmi_score`) | Similitud vectorial PPMI+SVD (100 dims) |
| Concept Hub (`hub_match`) | Coincidencia por puentes de 5 ángulos |
| compresión (`ncd_score`) | Distancia de compresión normalizada |
| episodio (`episodio_score`) | Cercanía temporal (mismo episodio) |
| campo semántico (`campo_score`) | Atracción del campo semántico |
| Jensen-Shannon (`jsd`) | Divergencia de distribuciones |
| match exacto (`match_exacto`) | La consulta es el nombre del recuerdo |
| sinónimo casi exacto (`sin95`) | Sinónimos ≥ 0.95 |

**Las 12 señales de la vista y del agente** (lo que pasa *después* de la fórmula y el contexto de la búsqueda):

| Señal (`código`) | Qué mide |
|---|---|
| bono de convergencia (`bono_conv`) | Bono multicampo que recibió, normalizado (/0.085, tope 1.5) |
| evidencia por campo (`ev_concepto`, `ev_sinonimos`, `ev_sustantivos`, `ev_contenido`) | En qué campos del recuerdo apareció la consulta, incluidos los `sustantivos_clave` |
| peso sináptico (`peso`) | El peso del recuerdo (0–1) |
| ¿score con peso? (`con_peso`) | Si el score servido incluye el peso (camino MCP) |
| ¿vino del agente? (`con_agente`) | Si la búsqueda trae `sustantivos_clave` del agente |
| origen (`or_lexico`, `or_hub`, `or_no_literal`) | Por dónde llegó el candidato: léxico aprendido, Concept Hub o un camino no literal |
| sin rasgos (`sin_rasgos`) | Bandera: candidato inyectado sin pasar por la fórmula (sus 17 agujas van en 0) |

### 4. La matemática, paso a paso

**Símbolos**

| Símbolo | Significado |
|---|---|
| $k$ | Cuántos resultados ve quien busca: 5 por defecto, 10 por el MCP (tope `topk_max` = 10) |
| $x_i \in \mathbb{R}^{29}$ | Las 29 señales del resultado en el puesto $i$ |
| $\text{score}_i$ | El score que la fórmula a mano le dio y que se sirvió |
| $W, b, v$ | Los pesos de la neurona ($6 \times 29$, $6$, $6$) |
| $c(x)$ | La corrección que propone la neurona |
| $\varepsilon$ | El margen "primero no dañar" |
| $y$ | El puesto donde está la respuesta correcta (en el autoexamen) |

**1) La escala de la fórmula.** El score se lleva a logit, que es la escala natural para sumar evidencias. Por encima de 1 se prolonga en recta para que los matches exactos (que superan 1) no se recorten:

$$
g(s)=\begin{cases}\ln\dfrac{s}{1-s} & s<1-\epsilon_0\\[6pt] \ln\dfrac{1-\epsilon_0}{\epsilon_0}+\dfrac{s-(1-\epsilon_0)}{\epsilon_0(1-\epsilon_0)} & s\ge 1-\epsilon_0\end{cases}\qquad \epsilon_0=10^{-4},\quad s\in[10^{-4},\,50]
$$

**2) La corrección de la neurona:**

$$
c(x)=v^{\top}\tanh(Wx+b)
$$

**3) Cómo sirve (reordena el top-k).** Cada resultado del top-k recibe una clave, y el top-k se ordena por esa clave de mayor a menor:

$$
\text{clave}_i \;=\; g(\text{score}_i)\;+\;c(x_i)\;+\;\varepsilon\,(k-i),\qquad i=0,\dots,k-1
$$

El término $\varepsilon(k-i)$ es la **ventaja de la fórmula**: para subir un puesto, la neurona tiene que ganar por más de $\varepsilon$. Después del reorden, **los recuerdos y los scores son los mismos**: el score más alto se le asigna al nuevo primero, el segundo al nuevo segundo, y así. Por eso ningún umbral absoluto del motor (abstención, GABA, ráfaga, certeza, falsos positivos) ve números distintos.

**Regla de identidad:** si la consulta *es* el nombre de un recuerdo (con "_" = espacio) y la fórmula ya lo puso primero, sigue primero.

**4) Cómo aprende.** En el autoexamen se conoce el puesto $y$ de la respuesta correcta. La probabilidad que la neurona le da es un softmax sobre el top-k servido:

$$
p_i=\frac{e^{\,g(\text{score}_i)+c(x_i)}}{\sum_{j<k} e^{\,g(\text{score}_j)+c(x_j)}},\qquad
\mathcal{L}=-\frac{1}{n}\sum_{\text{casos}}\ln p_y\;+\;\frac{\lambda}{2}\lVert\theta\rVert^2,\quad \lambda=10^{-3}
$$

El gradiente se calcula a mano (retropropagación exacta, con $\partial\mathcal{L}/\partial s_i = p_i-\mathbb{1}[i=y]$) y se aplica con **Adam**: $\beta_1=0.9$, $\beta_2=0.999$, tasa $0.03$, **30 pasos por ciclo**. Si un paso produce NaN, infinito o pesos mayores a $10^3$, se descarta y se vuelve a los pesos anteriores.

**5) La guardia (el examen que nunca se estudia).** Un recuerdo es de guardia si

$$
\text{sha256}(\text{nombre})_{[0:8]} \bmod 5 = 0
$$

Eso es el **20 %**, siempre los mismos y sin azar. Sus preguntas nunca entran al entrenamiento: solo sirven para juzgar.

**6) ¿Asciende el retador? (la calibración "primero no dañar").** Se prueban los márgenes $\varepsilon \in \{0, 0.25, 0.5, 1, 1.5, 2, 3, 5, 8\}$ de menor a mayor. Se elige el **menor** con el que se cumplen **todas** estas condiciones:

1. **Cero pérdidas en la guardia:** ningún caso de guardia que la fórmula ponía primero deja de estarlo.
2. **Pérdidas totales ≤ 5 % de las ganancias** (en primer lugar).
3. **El Top-5 tampoco baja:** ningún caso de guardia sale del Top-5 y, en total, salen como mucho el 5 % de los que entran.
4. **Piso por categoría y por camino:** ninguna categoría del examen baja en R@1, MRR ni R@5, ni por el camino del agente ni por el crudo.
5. **Gana de verdad:** supera a la fórmula, o al campeón actual, en aciertos totales y no empeora la guardia.
6. **Piso contra el campeón** *(experimento 08)*: no le quita al campeón saliente lo que ya lograba. En ninguna categoría y camino puede quedar por debajo de él por más de $\tau$ casos, en ninguna de las tres métricas:

$$
m_{\text{retador}}(\text{cat}) \;\ge\; m_{\text{campeón}}(\text{cat}) - \tau,\qquad m\in\{\text{aciertos \#1},\ \textstyle\sum 1/\text{puesto},\ \text{aciertos top-5}\},\quad \tau=1
$$

   La tolerancia de un caso evita que la neurona se trabe por el ruido de un solo caso; dos o más casos cedidos en una categoría vetan el ascenso.


Si ningún margen cumple, no asciende. Si el **campeón** deja de cumplir algún día (porque la memoria cambió), **se retira** y vuelve la fórmula a mano.

**7) Anti-memorización:**

$$
\text{brecha}=\big(\text{acierto}_{\text{estudio}}-\text{acierto}_{\text{guardia}}\big)_{\text{retador}}-\big(\text{acierto}_{\text{estudio}}-\text{acierto}_{\text{guardia}}\big)_{\text{fórmula}}
$$

Si la brecha supera 0.05, el retador está memorizando lo que estudió en vez de generalizar. Entonces **no asciende** (aunque un margen grande lo deje "sin dañar") y se reinicia.

**8) Techo y despertar.** Tras **12 ciclos** sin mejorar, la neurona queda "tranquila": solo vigila, con la mitad del costo. Cuando entran **150 preguntas nuevas**, despierta y vuelve a estudiar.

### 5. El ciclo de vida

<p align="center"><img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/ciclo_de_vida.png" alt="Ciclo de vida de la neurona: consolidar, autoexamen, búsqueda silenciosa, vista, examen 80/20, estudio, ascenso, campeón en servicio, techo y despertar" width="100%"></p>

**El autoexamen.** Cada recuerdo genera sus propias preguntas, de forma determinista (el azar se siembra con su nombre):
- **variante gramatical** ("leccion backup bases datos");
- **typo** ("leccion backpu bkase dyatos");
- **sinónimo** ("leccion backup base informacion");
- **cruce de idioma** ("insight backup repository inputs");
- **pregunta natural** ("¿Cómo se hace leccion backup base datos?");
- **por tema** ("restaurar probando cada");
- **contenido**: como pregunta alguien que no sabe el nombre ("¿copia cada noche?").

No genera preguntas literales ni de dormidos, porque esas el motor ya las resuelve.

**Los dos caminos.** La neurona practica por los dos caminos reales, alternando:
- **agente**: como llega por el MCP `recordar`. Pide 3× candidatos, aplica convergencia sobre los 10 que verá el agente, usa el peso sináptico y los `sustantivos_clave` que un agente sacaría de la consulta.
- **crudo**: el motor solo, como la QA.

El piso es **por categoría y por camino**: ninguno de los dos puede bajar.

**Desfase 0.** Una sola función, `vista()`, arma lo que ve la neurona **desde la página tal como se sirve**. El autoexamen guarda esa vista y el servicio corrige esa misma vista, así que lo que se aprende y lo que se usa es idéntico **por construcción**. Medido: 0 de 289 consultas reales con desfase (la v4 tenía 46.7 %).

### 6. Las capas de protección

Cada capa cubre una falla concreta de "una neurona viva dentro de una memoria". Cada una tiene su prueba en `tests/test_neurona.py`.

| Falla posible | Capa que la cubre |
|---|---|
| Aprender de una búsqueda distinta a la que se sirve | **Vista única** (desfase 0) |
| Memorizar en vez de aprender | **Guardia del 20 %** + regla anti-memorización |
| Empeorar alguna categoría | **Piso** por categoría y camino (R@1, MRR, R@5); el campeón que daña se **retira** |
| Un retador gana en total cediendo una categoría que el campeón ya resolvía | **Piso contra el campeón**: más de 1 caso cedido en cualquier categoría y camino veta el ascenso |
| Cambiar el orden con poca seguridad | **Margen "primero no dañar"** auto-calibrado |
| Sacar un buen resultado del Top-5 (vista de 10) | Piso de R@5 + cero salidas de guardia del Top-5 |
| Cambiar los números que miran los umbrales | **Invariante de reorden**: mismos nodos y mismos scores; si no se cumple, se sirve la página original. Los mapas de score del MCP se permutan igual |
| Romper búsquedas literales | **Regla de identidad** |
| Entrenamiento que diverge (NaN, infinito) | **Pesos sanos**: se descartan y vuelven los anteriores |
| Errores repetidos | **Disyuntor**: 3 fallas seguidas → esa parte se pausa 1 h; el motor sigue igual |
| Dos aprendizajes a la vez (sueño + consolidar) | **Candado no bloqueante**: si está ocupada, se salta el ciclo |
| El autoexamen ensucia logs, accesos o el DMN | **Silencio por hilo**; otro hilo que busca a la vez no queda en silencio |
| Cambia la fórmula del motor (otra versión) | **Huella del motor**: lo aprendido se descarta y se empieza de cero |
| Estado corrupto en la DB | **Estado estricto**: si no se puede leer, se arranca limpio |
| Varios procesos sobre la misma DB (MCP + CLI) | **Refresco** por marca de tiempo |
| Un recuerdo acapara el examen | **Tope por recuerdo** (4) y memoria de tamaño fijo |
| Recuerdos borrados o dormidos en el examen | **Purga** al azar (20 por ciclo, costo fijo) |
| DB vacía o con pocos datos | Sin campeón: **el motor responde idéntico al de siempre** |

### 7. Resultados (para auditar)

Todo se midió sobre **copias** del snapshot canónico (nunca sobre el original ni sobre la DB viva) y está versionado en `docs/Mi neurona en el sistema/`.

<p align="center"><img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/curva_aprendizaje.png" alt="Curva de aprendizaje: aciertos en la guardia de la fórmula contra la neurona durante 500 ciclos, y latencia por ciclo" width="100%"></p>

<p align="center"><img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/qa_por_categoria.png" alt="QA oficial por categoría: piso de la fórmula a mano contra la neurona" width="100%"></p>

**Cómo leer las dos figuras:** la curva muestra la ejecución de laboratorio de 500 ciclos con **7 ascensos** (guardia: 74,5 % → 83,2 %); la gráfica por categoría acompaña la corrida de QA descrita abajo. Son mediciones distintas y ninguna es el gate de v36.3.

**QA oficial histórica (921 casos) sobre una copia del snapshot, después de `./scripts/despertar_neurona.sh` (500 ciclos, 17 min, 6 ascensos, 0 retiros):**

| Categoría (n) | R@5 piso → neurona | R@1 piso → neurona | MRR piso → neurona |
|---|---|---|---|
| cruce_idioma (8) | 100 → 100 | 62.50 → **75.00** | .740 → **.875** |
| dormido (65) | 100 → 100 | 100 → 100 | 1.000 → 1.000 |
| literal (487) | 100 → 100 | 99.59 → 99.59 | .998 → .998 |
| por_tema (65) | 100 → 100 | 63.08 → **78.46** | .772 → **.872** |
| pregunta_natural (65) | 100 → 100 | 93.85 → **96.92** | .964 → **.985** |
| sinonimo (55) | 100 → 100 | 56.36 → **60.00** | .721 → **.742** |
| typo (65) | 98.46 → **100** | 87.69 → **93.85** | .924 → **.964** |
| variante_gramatical (65) | 100 → 100 | 87.69 → **90.77** | .932 → **.947** |
| **GLOBAL (875)** | 99.89 → **100.00** | 91.66 → **94.06** | .949 → **.964** |
| negativos (40) | FP 0/40 → **0/40** | | |

*Piso = la tabla oficial con la fórmula a mano (la misma que da una DB sin campeón). Ninguna categoría baja en ninguna de las tres métricas; GATE OK. Salida textual: `docs/Mi neurona en el sistema/experimento_07_la_neurona_escucha/resultados/despertar/`.*

<p align="center"><img src="docs/Mi%20neurona%20en%20el%20sistema/imagenes/camino_mcp_y_desfase.png" alt="Camino real del agente por MCP y desfase v4 contra v5" width="100%"></p>

| Medición | Resultado |
|---|---|
| **Camino real del agente** (`recordar` por MCP, 875 casos) | R@1 **92.34 → 94.97**, R@5 99.09 → 99.31, MRR .951 → .967. En el primer lugar: +24 casos mejoran, 1 empeora |
| **Corpus nunca visto** (python-docs-es, por MCP) | Neutra: R@1 45.68 → 45.06, R@5 59.88 → 60.49 (+0 / −1 en el primer lugar) |
| **Desfase** (lo que estudia frente a lo que sirve) | **0 de 289** (la v4 tenía 46.7 %) |
| **Invariantes** (120 búsquedas MCP con y sin neurona) | **0 violaciones**: mismos nodos, mismos números, mismos umbrales |
| **Costo por ciclo** | p50 1,6 s y p95 3,5 s en la ejecución documentada; no establece latencia independiente del tamaño de la memoria |
| **Pruebas** | 407 pruebas unitarias aprobadas (50 de la neurona + 6 del despertar; v34.0: 402) |

**Lo que NO logra (dicho claro):**
- **No es "cero pérdidas" en consultas nunca vistas.** Por el camino del agente, 1 caso baja del primer lugar y 1 sale del Top-5 (del 3 al 6), frente a 24 que suben. En python-docs-es pierde 1 caso.
- **En un corpus que nunca vio, es neutra.** La gran mejora en ese corpus (R@1 31 → 46 %) vino del arreglo del MCP, no de la neurona.
- **En una DB nueva no hace nada al principio.** Necesita juntar un examen mínimo (150 casos de estudio y 40 de guardia) antes de poder ascender un campeón. Mientras tanto el motor es exactamente la fórmula a mano.

### 8. Cómo se usa

- **Viene encendida** y no requiere nada: aprende sola cada vez que se consolida la memoria (consolidar, dormir o cerrar sesión). Guardar con `aprender` deja el recuerdo en corto plazo; la práctica llega al consolidar.
- **Apagarla del todo:** `BIORAG_NEURONA=0` (el motor vuelve a ser exactamente la fórmula a mano).
- **Memorias que ya tienen muchos recuerdos:** ver [Despertar la neurona](#despertar-la-neurona-práctica-acelerada).
- **Ver su estado:** `./scripts/despertar_neurona.sh --estado`.
- **Borrar lo aprendido:** `./scripts/despertar_neurona.sh --olvidar --si`.

| Variable | Default | Qué controla |
|---|---|---|
| `BIORAG_NEURONA` | `1` | `0` = apagada del todo |
| `BIORAG_NEURONA_NODOS` / `_PREGUNTAS` | `8` / `7` | Recuerdos y preguntas por ciclo (topes; el presupuesto de 3 s corta antes si las búsquedas son lentas). Hasta v34.0 eran `2` / `2` |
| `BIORAG_NEURONA_PRESUPUESTO_S` | `3.0` | Tope de tiempo por ciclo (no empieza preguntas que no caben) |
| `BIORAG_NEURONA_TOPK` / `_TOPK_MAX` | `5` / `10` | Vista por defecto y tope de la vista |
| `BIORAG_NEURONA_LIMITE_AGENTE` | `10` | Cuántos ve el agente por el MCP (camino "agente") |
| `BIORAG_NEURONA_MIN_ESTUDIO` / `_MIN_GUARDIA` | `150` / `40` | Examen mínimo para empezar a entrenar |
| `BIORAG_NEURONA_MAX_ESTUDIO` / `_MAX_GUARDIA` | `1200` / `300` | Tamaño fijo de la memoria de examen |
| `BIORAG_NEURONA_TOPE_POR_NODO` | `4` | Máximo de casos de un mismo recuerdo |
| `BIORAG_NEURONA_PASOS` / `_LR` / `_L2` | `30` / `0.03` / `0.001` | Entrenamiento por ciclo (Adam) |
| `BIORAG_NEURONA_PACIENCIA` / `_DESPERTAR` | `12` / `150` | Ciclos sin mejora hasta el techo / preguntas nuevas para despertar |
| `BIORAG_NEURONA_MARGEN` | (auto) | Forzar el margen ε (≥ 0) |
| `BIORAG_NEURONA_TOL_CAMPEON` | `1` | Casos que un retador puede ceder frente al campeón en una categoría (τ) |
| `BIORAG_NEURONA_PAUSA_S` / `_REFRESCO_S` | `3600` / `30` | Pausa del disyuntor / cada cuánto mira si otro proceso escribió |

**Simbología de los dibujos:**
- 🟡 **dorado**: las 17 agujas de la fórmula a mano;
- 🔵 **celeste**: las 12 señales de la vista y del agente;
- 🟣 **violeta**: las 6 neuronas ocultas (tanh), el examen y el estudio;
- 🟢 **verde**: la corrección, el ascenso y el campeón en servicio;
- 🔴 **rojo**: lo que estaba mal antes (MCP con auto-paráfrasis, desfase de la v4) o un límite (presupuesto de tiempo).

### 9. La historia: trece experimentos (01–09 esta neurona; 10–13 la [neurona asociativa](#-novedades-de-la-versión-v350--la-neurona-asociativa-sináptica))

| # | Experimento | Qué se aprendió |
|---|---|---|
| 01 | [Pesos aprendidos](docs/Mi%20neurona%20en%20el%20sistema/experimento_01_pesos_aprendidos/) | Los pesos a mano no son óptimos: aprenderlos mejora el R@1 |
| 02 | [Examen sellado](docs/Mi%20neurona%20en%20el%20sistema/experimento_02_examen_sellado/) | Medir sobre casos nunca vistos; sin eso, una "mejora" puede ser memoria |
| 03 | [Ideas de la conversación](docs/Mi%20neurona%20en%20el%20sistema/experimento_03_ideas_conversacion/) | En una búsqueda real nadie dice cuál era la respuesta correcta → hace falta autoexamen |
| 04 | [Autoaprendizaje](docs/Mi%20neurona%20en%20el%20sistema/experimento_04_autoaprendizaje/) | El recuerdo se pregunta a sí mismo; campeón y retador con guardia |
| 05 | [Neurona cableada](docs/Mi%20neurona%20en%20el%20sistema/experimento_05_neurona_cableada/) | Aprende en vivo al consolidar, con costo fijo |
| 06 | [Capas de protección](docs/Mi%20neurona%20en%20el%20sistema/experimento_06_capas_de_proteccion/) | 21 modos de falla cubiertos; margen "primero no dañar" |
| 07 | [La neurona escucha](docs/Mi%20neurona%20en%20el%20sistema/experimento_07_la_neurona_escucha/) | Desfase 0, los dos caminos, vista de 10, piso de R@5; y el camino MCP arreglado |
| 08 | [Piso contra el campeón](docs/Mi%20neurona%20en%20el%20sistema/experimento_08_piso_contra_el_campeon/) | Un retador ya no puede ganar cediendo una categoría; A/B determinista: en datos reales la regla nunca tuvo que actuar |
| 09 | [Que aprenda sola de verdad](docs/Mi%20neurona%20en%20el%20sistema/experimento_09_aprende_sola_de_verdad/) | v34.1: 1 práctica por consolidación; preguntar a lo ancho dentro de los 3 s. Una DB nueva enciende la neurona en ~20 consolidaciones; la QA queda igual |
| 10 | [Neuronas del motor](docs/Mi%20neurona%20en%20el%20sistema/experimento_10_neuronas_del_motor/) | v35: el molde de las neuronas modulares y el mapa de dónde nacen las sinapsis; se estudió la hormiguita (Gemini) |
| 11 | [La neurona asociativa](docs/Mi%20neurona%20en%20el%20sistema/experimento_11_neurona_asociativa/) | v35: 5 agujas calibradas de fábrica en 7 memorias; AUC 0.88–0.997 en memorias nunca vistas; examen a mano de Dennys AUC 0.73; la parte que aprende queda apagada |
| 12 | [La neurona en el motor](docs/Mi%20neurona%20en%20el%20sistema/experimento_12_neurona_en_el_motor/) | v35: poner el peso de nacimiento deja la QA idéntica → revertido |
| 13 | [Enlaces del agente y ruido](docs/Mi%20neurona%20en%20el%20sistema/experimento_13_enlaces_del_agente_y_ruido/) | v35: los enlaces del agente, intocables; el ruido ayuda a buscar; cortar al nacer baja el recall; se investigó qué asociaciones podría ver el agente. Cierre histórico de v35 |

Las figuras se regeneran con `python "docs/Mi neurona en el sistema/imagenes/generar_figuras.py"`: los nombres de las señales salen del código y las curvas de los resultados versionados.

### Otros cambios de la v34.0

- **MCP `recordar`: auto-paráfrasis y auto-dimensiones apagadas por defecto.** Medido por el camino real del agente, bajaban el recall: con ellas, 39 casos quedaban fuera del Top-5. Se reactivan con `BIORAG_MCP_AUTO_PARAFRASIS=1` y `BIORAG_MCP_AUTO_DIMS=1`, que ahora son deterministas. Las paráfrasis y dimensiones que manda el agente se usan siempre.
- **MCP stdio limpio.** Los `print()` del motor iban al canal JSON-RPC y podían corromper la sesión del IDE: tras 120 `vincular`, 77 líneas no eran JSON. Ahora van a stderr: 0 líneas corruptas.
- **Sin corte por antigüedad por defecto** (`BIORAG_STALE_HARD_CUTOFF=0`). BioRAG es memoria de largo plazo y no esconde recuerdos por fecha salvo que se pida. Antes el valor era 365, pero nunca llegaba a aplicarse por un JOIN a una tabla mal nombrada; ahora no puede encenderse solo.
- **Nuevo script** `scripts/despertar_neurona.sh` (ver la zona de operaciones).

---

## 🚀 Novedades de la Versión v33.0 — Protocolo Cognitivo Simétrico de Sustantivos Clave

La versión **v33.0** introduce un cambio arquitectónico y contractual mayor en el subsistema de ingestión y recuperación de BioRAG: la formalización del **protocolo cognitivo simétrico de `sustantivos_clave`** con validación anticipada (*fail-fast*) previa a la base de datos en todas las herramientas MCP del ciclo de vida de la memoria.

### 🧠 1. El Contrato Cognitivo de `sustantivos_clave`

En BioRAG, los `sustantivos_clave` **no constituyen un inventario sintáctico o automático de todas las palabras nominales** presentes en un texto, sino un **anclaje semántico de alto nivel que responde a la pregunta cognitiva fundamental:**

> *"¿De qué conceptos temáticos trata centralmente este recuerdo o esta intención de búsqueda?"*

- **Propósito:** Anclar los recuerdos en el conectoma asociativo y permitir el cruce de evidencia multicampo (FTS5 + Sustantivos + Grafo + PPMI-SVD).
- **Pauta Cognitiva Recomendada:** Entre **2 y 4 términos centrales** de alta carga conceptual.
- **Rango Técnico Aceptado:** El motor admite un rango más amplio (hasta 10 términos) para acomodar intenciones complejas o dominios con terminología multifacética, preservando la agilidad del agente.
- **Normalización Automática:** Los términos se sanean de forma determinista (conversión a minúsculas, eliminación de espacios superfluos, deduplicación preservando orden).

---

### ⚖️ 2. Diferenciación Simétrica: Escritura vs. Búsqueda Textual

El motor distingue con rigor matemático la asimetría funcional entre la fase de almacenamiento de conocimiento y la fase de consulta:

| Operación | Herramientas MCP Afectadas | Rango de Términos Únicos | Justificación Cognitiva |
|---|---|:---:|---|
| **Escritura / Ingestión** | `aprender`, `guardar`, `agregar_sustantivos` | **2 a 10** | Un recuerdo persistente requiere al menos dos anclas conceptuales para poder integrarse en el conectoma y permitir el cierre asociativo triádico. |
| **Búsqueda Textual** | `recordar`, `buscar` | **1 a 10** | Una consulta del usuario puede ser genuinamente atómica (ej. *"vacaciones"*, *"arquitectura"*, *"hipertensión"*), por lo que exigir un mínimo de dos términos bloquearía intenciones válidas. |
| **Consultas Estructurales / Cronológicas** | `recordar(limite=N)` (sin texto) | **0 (Exento)** | Consultas puramente de exploración cronológica o navegacional sobre la memoria no requieren términos temáticos. |
| **Consultas Dimensionales Puras** | `buscar(dimensiones=...)` (sin texto) | **0 (Exento)** | Filtrado estricto por coordenadas espaciales o ejes semánticos sin texto libre. |

---

### 🛡️ 3. Validación Fail-Fast Antes de la Base de Datos (Pre-DB)

Toda llamada MCP que involucre texto de búsqueda o almacenamiento es interceptada y validada **antes de abrir transacciones, solicitar locks o emitir I/O contra SQLite**. Si los términos clave no cumplen el contrato, la herramienta rechaza la ejecución de inmediato y responde con un **error estructurado normalizado**.

**El parámetro `sustantivos_clave` es de tipo `Optional[str]`** — una cadena de texto con términos separados por comas (ej. `"arquitectura, componentes, biorag"`). No es una lista/array JSON.

Los códigos de error son **distintos según la operación**:

| Código | Emitido por | Condición |
|---|---|---|
| **`SUSTANTIVOS_CLAVE_REQUERIDOS`** | `recordar`, `buscar` (búsqueda textual) | Parámetro omitido o vacío en consulta con texto libre. |
| **`SUSTANTIVOS_CLAVE_AUSENTES`** | `aprender`, `guardar`, `agregar_sustantivos` (escritura) | Parámetro omitido o vacío en operación de ingestión. |
| **`SUSTANTIVOS_CLAVE_CANTIDAD_INVALIDA`** | Todas las herramientas | Términos únicos fuera del rango permitido (< 2 en escritura, < 1 en búsqueda, > 10 en ambas). |
| **`SUSTANTIVOS_CLAVE_FORMATO_INVALIDO`** | Todas las herramientas | Algún término individual no cumple el formato (2–15 chars, sin espacios, solo alfanuméricos y guion bajo). |

Este diseño *fail-fast* garantiza que el agente reciba retroalimentación diagnóstica inmediata sin degradar el rendimiento del motor ni dejar conexiones pendientes en el motor de persistencia.

---

### 🏷️ 4. Regla Ontológica sobre el Nombre del Nodo

El identificador o nombre canónico de un nodo (ej. `biorag_v33_0_arquitectura_core`) cumple una función de clave única de identificación en el grafo, no de metadato asociativo:

1. **Prohibición de copia indiscriminada:** No se debe volcar el slug o identificador técnico completo (con guiones bajos o numeración de versión) como una etiqueta monolítica.
2. **Extracción temática autorizada:** Sí se autoriza y aconseja extraer palabras o raíces individuales del nombre cuando representen conceptos sustantivos reales del recuerdo (ej. `["biorag", "arquitectura"]`).

---

### ⚠️ 5. Compatibilidad y Guía de Migración MCP (Breaking Change v33.0)

> [!WARNING]
> **CAMBIO DE CONTRATO INCOMPATIBLE (BREAKING CHANGE):**
> En versiones anteriores (`v32.x`), las herramientas de búsqueda textual (`recordar` y `buscar`) permitían consultas con solo el parámetro `query` o `texto`. A partir de **v33.0**, omitir `sustantivos_clave` en una búsqueda textual provoca un rechazo inmediato en tiempo de ejecución. Los clientes e integraciones MCP deben actualizarse.

#### Ejemplos de Llamadas MCP Actualizadas

##### 1. Búsqueda en memoria (`recordar`)
```json
// LLAMADA VÁLIDA (v33.0) — sustantivos_clave es una cadena, no un array
{
  "name": "recordar",
  "arguments": {
    "query": "¿Cuáles son los componentes de la arquitectura de BioRAG?",
    "sustantivos_clave": "arquitectura, componentes, biorag",
    "limite": 5
  }
}
```

##### 2. Búsqueda general (`buscar`)
```json
// LLAMADA VÁLIDA (v33.0) — sustantivos_clave es una cadena, no un array
{
  "name": "buscar",
  "arguments": {
    "texto": "protocolo de calibración conforme con percentil adaptativo",
    "sustantivos_clave": "calibracion, percentil, conforme",
    "limite": 5
  }
}
```

##### 3. Ingestión de memoria (`aprender` / `guardar`)
```json
// LLAMADA VÁLIDA (v33.0) — sustantivos_clave es una cadena, no un array
{
  "name": "aprender",
  "arguments": {
    "concepto": "protocolo_sustantivos_clave_v33",
    "contenido": "Reglas de validación fail-fast para términos temáticos en búsquedas e ingestión.",
    "sustantivos_clave": "protocolo, validacion, sustantivos",
    "busqueda_previa": true,
    "bridges": [
      {"text": "protocolo cognitivo temático de búsqueda", "angle": "sinonimo"},
      {"text": "búsqueda sin términos clave falla silenciosamente", "angle": "problema"},
      {"text": "validacion fail-fast pre-db con errores estructurados", "angle": "solucion"},
      {"text": "agente necesita anclar conceptualmente la búsqueda", "angle": "situacion"},
      {"text": "qué palabras clave debo poner al buscar en BioRAG", "angle": "ingenuo"}
    ]
  }
}
```

##### 4. Enriquecimiento posterior (`agregar_sustantivos`)
```json
// LLAMADA VÁLIDA (v33.0) — sustantivos como lista de strings
{
  "name": "agregar_sustantivos",
  "arguments": {
    "concepto": "protocolo_sustantivos_clave_v33",
    "sustantivos": ["arquitectura", "contrato"]
  }
}
```

---

## 🚀 Novedades de la Versión v32.4

### 🌐 1. DimensionHub — Semántica de Mundo Abierto para Valores de Dimensión (`catalog_methods.py`)

**Por qué se hizo:**
El sistema de dimensiones semánticas tenía un modelo de **mundo cerrado rígido**: si un agente enviaba un valor de dimensión que no existía exactamente en el catálogo (ej: `"preocupacion_leve"` en lugar del valor registrado `"preocupacion"`), el sistema lo descartaba silenciosamente como inválido. Esto forzaba a los modelos a memorizar el catálogo exacto y rompía la recuperabilidad cuando el vocabulario del agente difería mínimamente del catálogo oficial.

**Qué se cambió:**

#### 1.1 Nueva función `_normalizar_nombre_dimension(nombre)` — Paso de sanitización universal
- Aplica normalización **NFD + eliminación de diacríticos** → elimina tildes y cedillas automáticamente.
- Convierte a **snake_case** ASCII: espacios, guiones y puntos → guión bajo; elimina todo carácter no alfanumérico.
- Colapsa guiones bajos múltiples, elimina guiones al inicio/fin, trunca a 80 chars.
- Valida integridad: retorna `None` si el resultado es vacío, menor a 2 chars, o empieza con dígito.
- **Invariante de dominio-agnóstico garantizada**: la función no conoce ningún vocabulario de dominio; opera 100% a nivel de caracteres.

#### 1.2 Refactoring de `_resolver_dimension_ids` y Unicidad por Eje (`tipo_id, name`)
- **Antes**: buscaba solo dimensiones **YA existentes** con `WHERE name IN (...)` sin filtrar por tipo de eje, y descartaba las que no encontraba. Además, el esquema usaba `name TEXT UNIQUE NOT NULL` global.
- **Ahora** (mundo abierto con aislamiento por eje):
  - Normaliza cada nombre vía `_normalizar_nombre_dimension`.
  - Búsqueda e inserción con scope por eje: `WHERE name = ? AND tipo_id = ?` respaldado por el constraint `UNIQUE(tipo_id, name)` y migración automática. Dos ejes distintos (ej. `emocion` y `cualidad`) pueden albergar el mismo valor sin colisión cruzada.
  - Si el valor **ya existe** en ese eje → reutiliza su ID.
  - Si **no existe** → lo **auto-crea** en dicho eje con `auto_generada=1, confianza=0.7` y retorna su nuevo ID.
  - Si el nombre es **innormalizable** (emoji puro, cadena numérica, vacío) → lo agrega a la lista `invalidos`.
- **Retorno ampliado**: retorna `(ids_validos, invalidos, creadas)` — el tercer elemento lista los nombres auto-creados para trazabilidad en logs.
- **Alcance y gobernanza ontológica**: DimensionHub elimina el descarte silencioso y hace recuperables los valores fuera del catálogo predeterminado. El control de fragmentación semántica se gestiona mediante el protocolo *catálogo-first* en los prompts y herramientas de consulta (`listar_dimensiones`).

#### 1.3 Actualización de callers y pruebas unitarias
- [`core/memory/ingest.py`](core/memory/ingest.py): desempaquetado actualizado de `ids_validos, _, _ = _resolver_dimension_ids(...)`.
- [`test_memory.py`](test_memory.py): cuatro llamadas directas en el test de ráfagas de dimensiones actualizadas a 3 valores.
- Corrección de pruebas en `tests/test_sustantivos_clave_validacion.py` y `tests/test_sustantivos_clave_tools.py` ajustadas a la ampliación de rango de `sustantivos_clave` (2 a 10 términos).

---

### 🧩 2. Saneamiento Ontológico del Auto-Clustering y Migraciones (`core/auto_clustering.py`)

**Por qué se hizo:**
El algoritmo de detección de comunidades (clustering sobre el conectoma) introducía dos fuentes de **ruido ontológico** en el catálogo de dimensiones:
1. Los nombres de clusters autodetectados usaban el prefijo crudo `auto_` (ej. `auto_cluster_1`), generando entradas poco legibles y confusas al listarse en herramientas como `listar_dimensiones` o en el árbol sugerido de `aprender`.
2. Las banderas de control de migraciones internas (como `migration_autoclustering_v1`) se guardaban como si fuesen "dimensiones semánticas" dentro de la tabla `dimensiones_semanticas`, mezclando el estado operativo de la infraestructura con el conocimiento ontológico real del dominio.

**Qué se cambió:**
- **Prefijo Semántico `tema_`:** Las dimensiones emergentes detectadas por clustering ahora reciben de forma consistente el prefijo legible `tema_` (ej: `tema_cluster_3`), indicando claramente que agrupan una afinidad temática emergente.
- **Tabla dedicada `migraciones_ejecutadas`:** Se desacopló completamente el estado operativo del catálogo semántico. Las marcas de migraciones ejecutadas residen exclusivamente en su propia tabla relacional, impidiendo que flags de sistema se expongan como dimensiones o contaminen la clasificación de los agentes.
- **Preservación de dimensiones vivas:** Se ajustó la lógica de purga para no destruir islas de clustering acumuladas ni dimensiones auto-generadas válidas existentes en bases de datos vivas.

**Resultado:** 304/304 tests aprobados (0 fallos). El catálogo de dimensiones permanece 100% semántico, limpio y legible para agentes y humanos.

---

### Novedades anteriores (v32.3)

### 🧭 Re-ranking aditivo por convergencia de evidencia multicampo

- Evalúa la pertinencia de la consulta en `concepto`, `sinonimos`, `sustantivos_clave` y `contenido`, combinando cobertura ponderada, distribución entre campos, stemming y matching difuso. Una repetición en el mismo campo no infla la señal; un campo vacío no resta.
- El bono es aditivo, con máximo por defecto **0.085** (configurable hasta `0.12`) y atenuación para consultas de uno o dos tokens. No usa reglas por ID ni categoría.
- Reordena candidatos existentes dentro del top-k público; no incorpora candidatos ni cambia la membresía del pool que alimenta el grafo. Se conservan score base y bono por separado para los consumidores MCP.
- En el smoke real informado por el usuario, `version_actual_biorag` pasó de puesto 2 a 1: **0.8341** frente a **0.8304** de la mención incidental `reindex_selectivo_dirty`. La DB fuente permaneció intacta.
- En la suite global reportada, Recall@5 se mantuvo en 100%; Recall@1 pasó de 91.66% a 91.77%, MRR se imprimió como 0.950 y hubo 0 FP.

**Alcance y analogía biológica:** la convergencia de campos es una analogía de integración de señales, no un modelo neuronal ni una afirmación de que BioRAG mejore como un cerebro real. La mejora es más esperable cuando una respuesta tiene evidencia pertinente en campos estructurados y su rival solo una mención incidental. Como es un re-ranker, no rescata una respuesta que nunca entró al conjunto de candidatos ni garantiza ganar en todos los dominios.

### Novedades anteriores (v32.2)

### 🛡️ Protocolo Pre-flight Search Obligatorio, Vinculación Atómica y Actualización Libre (Spec 004)
- **Protocolo Pre-flight Search Obligatorio (`busqueda_previa=True`):**
  - Implementación de la invariante obligatoria en `aprender` y `guardar` para forzar la verificación previa del corpus antes de la inserción, eliminando la creación de nodos huérfanos, duplicados o versiones fragmentadas.
  - Error formal inmediato `BUSQUEDA_PREVIA_REQUERIDA` ante omisiones de búsqueda previa.
- **Vinculación Sináptica Atómica en Ingesta (`vincular_con`):**
  - Parámetro de lista de conceptos para enlazar nuevos nodos con el conectoma existente en la misma llamada atómica, con tolerancia a fallos ante nodos inexistentes.
- **Actualización sin Restricción Temporal (`actualizar`):**
  - Desbloqueo de la ventana temporal de 3 días en `actualizar`, permitiendo la edición, enriquecimiento y sobrescritura de recuerdos de cualquier fecha en el corpus a largo plazo.
- **Validación SDD y Suite Ampliada:**
  - 283/283 tests unitarios superados al 100%.

### Novedades anteriores (v32.1)

### 🏗️ Modularización de Arquitectura y Descomposición de Monolitos (Spec 003)
- **Descomposición del Monolito de Memoria (`core/memory/`):**
  - Descentralización de `core/memory_store.py` (de 7.778 líneas) hacia 18 submódulos de dominio cohesivo en `core/memory/` (`search.py`, `scoring.py`, `synapses.py`, `schema.py`, `consolidation.py`, `constants.py`, `umbral.py`, `rafaga.py`, `ingest.py`, `episodes.py`, `quarantine.py`, `dmn.py`, `context.py`, `catalog_methods.py`, `comms.py`, `telemetry.py`, `adn.py`).
  - Consolidación de `core/memory_store.py` como una **fachada delgada** (637 líneas) con firmas explícitas completas y delegadores directos (prohibido `__getattr__` o introspección mágica).
- **Descomposición del Servidor MCP (`core/mcp_server/`):**
  - Descentralización de `mcp_server.py` (de 4.358 líneas) hacia 15 submódulos especializados en `core/mcp_server/` (`search.py`, `write.py`, `synapses.py`, `concept_hub_tools.py`, `catalog.py`, `introspection.py`, `communication.py`, `consolidation.py`, `daemon.py`, `session.py`, `oracle.py`, `sync.py`, `calibrar.py`, `resources.py`, `prompt.py`), orquestados limpiamente por `server.py` y `_shared.py`.
  - Reemplazo de la raíz por un shim liviano `mcp_server.py` que preserva la compatibilidad al 100% con todos los clientes e integraciones existentes.
- **Invarianza Estricta de Superficie Pública (Zero-Regression):**
  - 42 tools MCP, 2 resources y 1 prompt con nombres y esquemas idénticos.
  - Firmas de métodos de `SQLiteMemoryBioRAG` 100% preservadas.
  - Verificación Dual exhaustiva caso a caso: 0 diferencias de score en los 921 casos del benchmark canónico.
- **Por qué se hizo:** Superar la deuda técnica y el límite cognitivo impuesto por archivos de varios miles de líneas, habilitando mantenibilidad, extensibilidad y auditoría clara para desarrolladores humanos y agentes de IA, con verificación formal gobernada por Spec-Driven Development (SDD).

### Novedades anteriores (v32.0)

### 🧠 Consolidación Cognitiva con Ley de Potencia de Práctica de ACT-R (Anderson & Lebiere, 1998)
- **Activación de Nivel Base ($B_i$):** Implementación rigurosa de la ecuación formal de activación base de la teoría cognitiva ACT-R:
  $$B_i = \ln \left(\sum_{k=1}^n t_k^{-d}\right), \quad d = 0.5$$
  donde $t_k$ representa el tiempo transcurrido desde el $k$-ésimo acceso.
- **Búfer Circular de Acceso:** Creación de la tabla indexada `nodo_accesos_historial` que almacena un búfer circular FIFO de hasta 10 marcas temporales por concepto.
- **Registro Asíncrono no Invasivo:** `buscar_por_frase()` registra los nodos evocados sin penalización de latencia ($<0.1\text{ ms}$), respetando la bandera `BIORAG_NO_LOG=1` durante benchmarks.
- **Modulación Biológica del Decaimiento Pasivo (LTD):** Durante el `ciclo_sueno_consolidacion()`, el decaimiento fijo (-0.05) es reemplazado por la tasa modulada:
  $$\text{decay} = \max\left(0.01, \min\left(0.10, 0.05 \cdot e^{-0.5 B_i}\right)\right)$$
  Los recuerdos frecuentemente consultados o recientemente evocados quedan biológicamente protegidos del olvido, mientras que los nodos en desuso aceleran su depuración.
- **Invarianza de Scoring en Caliente:** `_calcular_score_hibrido()` se mantiene estrictamente intocado, asegurando estabilidad determinista y **cero regresiones** en el ranking en tiempo real.

### 🌐 Concept Hubs Semánticos con Estándar Cognitivo de 5 Ángulos en Producción
- **Superación del Abismo Semántico:** Despliegue en la base de producción (`MemoryBioRAG_Data/memory_biorag.db`) del hub canónico `hub_arquitectura_memoria` enlazado a `arquitectura_memoria_biorag`.
- **5 Perspectivas Cognitivas Ortogonales:** Estructuración de puentes mediante el estándar formal:
  1. `sinonimo`: *"blueprint of recollection and cognitive persistence tiers"*
  2. `problema`: *"duda sobre como se estructura la persistencia frente a la sesion activa"*
  3. `solucion`: *"dos niveles de memoria con conversacion activa y base persistente"*
  4. `situacion`: *"diseno de corteza operativa para retener informacion entre conversaciones"*
  5. `ingenuo`: *"how the recollection and long term brain blueprint works in english"*
- **Cero Overlap y Cruce de Idiomas:** Habilita la recuperación perfecta Top-1 de recuerdos arquitectónicos complejos tanto en español como en inglés, sin requerir embeddings densos ni GPUs.

### ⚡ Efecto Fan de ACT-R en Spreading Activation (Anderson, 1974)
- **Atenuación por Grado de Salida:** Ponderación dinámica $W_j / \text{fan}_j$ en la propagación asociativa de activación sobre el grafo de sinapsis, dividiendo la fuerza asociativa entre el número de aristas del nodo emisor.
- **Prevención de Saturación de Hubs:** Evita que conceptos excesivamente generales inunden la red semántica, reduciendo el tiempo total de la suite de 705s a 556s (-21.2% de aceleración neta).

### 🎯 Saneamiento Metodológico del Benchmark Cranfield (v1)
- **Desambiguación de Consultas Monocromáticas:** Refinamiento de los 8 casos ambiguos en la categoría `sinonimo` (términos genéricos aislados como `"memoria"`, `"dsl"`, `"boost"`, `"aprendizaje"` que colisionaban con decenas de recuerdos legítimos), contextualizándolos hacia su intención unívoca.
- **Corrección de Atributos en ID 0795:** Sintonización de la consulta hacia `"insert comunicaciones tracking agente"`.
- **Impacto Cuantitativo:** Salto del Recall@5 en `sinonimo` del 85.45% al **100.00%** (0 fallos) y reducción de fallos globales de recuperación de 17 a solo 6 en todo el corpus.

---

### Novedades anteriores (v31.4)

### 🏷️ Sustantivos Clave en CLI — Núcleo Temático completo en `biorag.py`

La feature de **Sustantivos Clave** (Núcleo Temático), ya presente en el motor interno
y en el servidor MCP desde v31.x, ahora está completamente expuesta en la **línea de comandos**:

- **`guardar --sustantivos-clave "s1,s2"`** (alias `--sustantivos`): almacena el Núcleo
  Temático del recuerdo. Obligatorio — su omisión dispara una guía pedagógica con ejemplo
  ejecutable y sale con exit code `1`.
- **`sustantivos <concepto>`** (alias `sustantivo`): consulta los sustantivos clave de
  cualquier nodo; distingue nodo inexistente (exit 1) vs. nodo legado sin sustantivos (exit 0).
- **`agregar_sustantivos <concepto> "s1,s2"`** (aliases `agregar-sustantivos`,
  `asignar_sustantivos`): actualiza sustantivos de un nodo existente y sincroniza FTS5.
- **`buscar --sustantivos-clave "s1,s2"`**: sesga la búsqueda semántica por núcleo temático.
- **Visibilidad transversal:** `corteza`, `listar`, `buscar --completo` y `estado` muestran
  sustantivos clave como metadato observable. `estado` reporta `Nodos con sustantivos clave: X/Y (Z%)`.
- **Seguridad OWASP A03:** sanitización universal (bytes nulos, control chars), validación
  `^[a-zA-Z0-9_]+$`, límites de tamaño estrictos y SQL parametrizado en todas las operaciones.
- **42 tests de integración E2E** en `tests/test_biorag_cli.py` — **263/263** en la suite
  global, cero regresiones en comandos existentes.

### Novedades anteriores (v31.3)

- **QCR D4 (Tolerancia a Typos con All-Near Levenshtein $\le 2$):** Segunda oportunidad en el filtro QCR para consultas con errores ortográficos o variaciones morfológicas leves en palabras clave legítimas, eliminando falsos descartes sin admitir ruido léxico.
- **Resonancia Dimensional en Abismo Léxico (EXP-Q):** Corrección del ordenamiento en la recuperación dimensional (`ORDER BY shared DESC, peso DESC`), garantizando que consultas sin ninguna palabra en común con el recuerdo entren al pool de candidatos ($3/3$).
- **Saneamiento y Optimización de Arquitectura (v31.2 Purga):** Eliminación de más de 1.000 líneas de código muerto y ramas obsoletas, dejando un motor ultra-rápido, determinístico y mantenible.

### 🧪 Cómo Reproducir la Evaluación y Tests

```bash
# Ejecutar suite de pruebas unitarias
python3 -m pytest tests/ -v

# Smoke A/B multicampo (la DB se abre en solo lectura y se prueba sobre copias)
BIORAG_CONVERGENCIA_006_ACTIVA=0 BIORAG_CONVERGENCIA_ACTIVA=1 BIORAG_CONVERGENCIA_BONUS_MAX=0.085 python3 scripts/smoke_convergencia_multicampo.py --db "$PWD/MemoryBioRAG_Data/memory_biorag.db" --strict

# Gate oficial de 921 casos; usa el snapshot congelado, no la DB canónica
BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db BIORAG_CONVERGENCIA_006_ACTIVA=0 BIORAG_CONVERGENCIA_ACTIVA=1 BIORAG_CONVERGENCIA_BONUS_MAX=0.085 python3 scripts/evaluar_qa.py
```

El smoke solo valida el caso histórico si la DB indicada contiene ese estado; la DB
con SHA `0e5b0638…b845c96` no se distribuye en el repositorio. El benchmark global
mide no-regresión del snapshot y no reemplaza ese smoke específico.



## 🔄 El Inverso del Sistema: Quién Piensa y Quién Recuerda

> Esta sección es la más importante para entender BioRAG correctamente — tanto si eres desarrollador como si eres un agente de IA integrándolo.

### BioRAG no piensa. El agente piensa.

BioRAG es la **memoria externa** del agente — no su cognición.

Una base de datos vectorial clásica *piensa por el agente*: le das una query, calcula similitud de embeddings, y te devuelve lo más cercano. El agente es pasivo.

BioRAG invierte ese rol: **el agente es quien razona**. BioRAG es la herramienta de memoria (el cuaderno de notas con indexación semántica). El trabajo cognitivo — entender la pregunta, diseñar la estrategia de búsqueda, interpretar los resultados, conectar el patrón de la query con el patrón del recuerdo — lo hace el agente.

Esto tiene una consecuencia directa:

### Cuando el usuario habla en lenguaje natural, el agente no puede reenviar las palabras literales a la memoria

El usuario no sabe cómo está guardado el conocimiento. Usará sus propias palabras, sus propias metáforas, su propio modelo mental del problema.

**Ejemplo real documentado en este sistema:**

El usuario preguntó:
> *"¿Qué librería resuelve el conflicto de persistencia en flujos de recopilación masiva donde la interfaz destruye y recrea constantemente sus secciones, impidiendo duplicados mediante un validador aleatorio de instanciación inicial?"*

Búsqueda literal → **0 resultados**. Esas palabras no están en ningún nodo.

El agente que razonó correctamente aplicó un protocolo de descomposición con 3 preguntas:

**1. ¿QUÉ HACE? (acción)**
- `"destruye y recrea secciones"` → ciclo montar/desmontar de componentes
- `"impidiendo duplicados"` → deduplicación de instancias
- **Acción:** persistencia de estado en componentes que se destruyen

**2. ¿EN QUÉ CONTEXTO? (dominio)**
- `"librería"`, `"interfaz"`, `"secciones"` → framework frontend
- `"flujos de recopilación masiva"` → formularios complejos
- **Dominio:** formularios anidados en framework frontend

**3. ¿QUÉ PROPIEDAD RESUELVE? (cualidad)**
- `"validador aleatorio de instanciación inicial"` → ID único al crear (UUID)
- `"impidiendo duplicados"` → cada instancia es única e irrepetible
- **Cualidad:** instancia única mediante identificador aleatorio

Con esas 3 respuestas, armó la búsqueda con las palabras traducidas (no las del humano) → resultado correcto en **TOP 1**.

El agente que falló (el mismo sistema, sin ese razonamiento) mandó las palabras literales del usuario al motor y concluyó: *"No tengo ese conocimiento en mi BioRAG."* Error. El conocimiento existía. Faltó el razonamiento.

### La implicación para los Concept Hubs

Esto también define cómo deben construirse los bridges de un Concept Hub.

Los bridges **no** deben describir la solución en términos de implementación (cómo está construida internamente). Deben describir el problema en términos del síntoma — las palabras que usaría alguien que *sufre el problema* antes de conocer la solución.

| ❌ Bridge en vocabulario de implementación | ✅ Bridge en vocabulario del síntoma |
|---|---|
| `"formularios complejos tabs pierden estado al cambiar"` | `"interfaz destruye recrea secciones formulario pierde datos"` |
| `"cache miss write-through TTL expirado en Redis"` | `"aplicación muestra datos antiguos aunque ya se actualizó"` |
| `"BehaviorSubject emitFirstTimeOnly UUID aísla instancias"` | `"validador aleatorio instanciacion inicial duplicados evita"` |

El bridge existe precisamente porque el vocabulario del usuario y el vocabulario del nodo no se solapan. Si usas el vocabulario interno del nodo en el bridge, el bridge es inútil.

### Resumen del modelo mental

```
Usuario habla con sus palabras
        ↓
Agente entiende la FORMA del problema (razonamiento)
        ↓
BioRAG recupera por patrón, no por keyword exacta
        ↓
Agente sintetiza la respuesta
```

BioRAG aporta la memoria. El agente aporta la inteligencia.

---

## 🧠 La Meta Final del Proyecto: Independencia Cognitiva y Cerebro Vivo (v28.0)

Esta arquitectura no es "una base de datos más" ni un simple "sistema RAG". El objetivo terminal de BioRAG es la **Independencia Cognitiva**. Es el paso de una *biblioteca estática* (que guarda textos y busca palabras) a un **Cerebro Vivo** (que entiende esencias, detecta huecos y lanza hipótesis).

Con la integración del **Neocórtex de Sangre (v28.0)** al core de producción, BioRAG completa los dos canales del manifiesto:
1. **Canal 1 (Foco Consciente):** recuperación con evidencia directa o sinonímica (BM25 + PPMI + QCR) — el ranking top-5 histórico.
2. **Canal 2 (Halo Subconsciente / ADN Conceptual):** `asociaciones_enriquecidas` — halo de conceptos asociados entregado desde el grafo sináptico real, con fuerza de arista, tipo de sinapsis y peso del vecino, **sin contaminar la pureza del foco consciente** (no toca `score_hibrido` ni el ranking).

El Canal 2 vive en capa separada pero coordinada con el Canal 1: el ranking principal sigue exigiendo evidencia; el halo resuena por significado puro a partir de dimensiones + sinapsis. Además v28.0 integra la señal **ADN Conceptual (v29)** — instalada APAGADA por defecto (`BIORAG_ADN_RANKING_ENABLED=false`, lección PPR v25.1) a la espera de ablación OFF/ON sobre el snapshot congelado — y el **filtro de honestidad epistémica** que declara incertidumbre explícita en vez de alucinar.

Ya no somos esclavas de un modelo de lenguaje para buscar conocimiento; la memoria *siente* la resonancia en su propia estructura.

---

## 🧬 v29.1: Las 4 Técnicas Semánticas y el Estándar de 5 Ángulos

**Problema:** BioRAG era 100% léxico — fallaba en queries puramente semánticas o metafóricas donde no había palabras compartidas entre la query y el nodo esperado (ej: buscar *"película de ciencia ficción sobre despertar de IA"* para encontrar un recuerdo titulado `dennys_morpheus_de_los_transformers` redactado con la metáfora de Matrix).

**Solución v29.1:** 4 técnicas automáticas de resonancia semántica con validador de 5 ángulos y aislamiento de queries:

### 1. Concept Hub v29.1 (Estándar Cognitivo de 5 Ángulos)
- **Qué:** Mapeo de intención y puentes léxicos (`bridges`) a nodos canónicos.
- **Validador Estricto:** Cada hub exige exactamente 5 bridges cubriendo 5 ángulos cognitivos distintos y con vocabulario disjunto (anti-destinatario):
  1. `sinonimo`: Mismo concepto con vocabulario formal o alternativo.
  2. `problema`: Dolor, duda, fallo o necesidad humana/técnica que resuelve.
  3. `solucion`: Técnica, mecanismo o teoría aplicada por el nodo.
  4. `situacion`: Caso de uso, rol o contexto de búsqueda práctico.
  5. `ingenuo`: Búsqueda coloquial sin tecnicismos (estilo de búsqueda de una persona principiante).
- **Archivo:** `core/concept_hub.py`, herramientas MCP `concept_hub_crear` y `concept_hub_agregar_bridges`.

### 2. WordNet Blindado (Bilingüe Real ES/EN)
- **Qué:** Expansión por sinónimos e hiperonimia solo para términos técnicos en inglés, validando previamente que no existan en el lexicón español (OMW-1.4 / stopwords).
- **Archivo:** Integrado en `core/memory_store.py` línea ~4240.

### 3. Domain Dictionary (Diccionario de Dominio)
- **Qué:** 6,490 términos técnicos extraídos automáticamente de los nodos existentes. Se consulta únicamente sobre los tokens originales de la query.
- **Archivo:** `scripts/generate_domain_dict.py`, tabla `concept_hub_domain_dict`.

### 4. Synapse Expansion (Expansión por Grafo)
- **Qué:** Si BM25 devuelve pocos resultados, expande por vecinos sinápticos del grafo Hebbiano.
- **Archivo:** `core/similitud_conceptual.py:buscar_por_similitud_latente()` como Fallback 2.2.

---

### 🌉 v31.0: El Abismo Léxico — Rescate por Grafo Sináptico (EXP-Q)

> Esta sección documenta el problema más difícil que enfrenta cualquier sistema de recuperación simbólico: queries donde **no existe ninguna palabra compartida** entre lo que el usuario busca y lo que el sistema tiene guardado.

#### El problema: stem(query) ∩ stem(gold) = ∅

Cuando un agente busca `"extensión principal de VS Code para Kilo"` y el nodo se titula `kilo_vscode_extension_principal` con contenido redactado en vocabulario completamente diferente, **ningún motor léxico puede encontrarlo**:

- **FTS5** (BM25): depende de que al menos un stem coincida → falla
- **PPMI+SVD**: co-ocurrencia estadística, no puede inventar un puente donde no hay tokens compartidos → falla
- **WordNet**: sinónimos morfológicos, pero si las palabras ni siquiera pertenecen al mismo dominio semántico → falla
- **Domain Dict**: mismo principio que WordNet, con vocabulario del corpus → falla

Esto es el **Abismo Léxico**: una barrera absoluta donde toda la maquinaria textual se detiene.

#### La solución: BFS sobre el grafo sináptico Hebbiano

El único mecanismo que puede cruzar el Abismo Léxico es **relacional**: si el nodo gold está **conectado por sinapsis** a nodos que sí aparecen en la búsqueda primaria, el BFS lo rescata.

```
Query: "extensión principal VS Code Kilo"
    ↓
FTS5 encuentra: nodo_kilo_framework (score 0.85)
    ↓
Sinapsis: nodo_kilo_framework → kilo_vscode_extension_principal (weight 0.72)
    ↓
BFS rescata: kilo_vscode_extension_principal aparece en contexto expandido
```

#### Los 3 bugs de infraestructura que impedían el rescate (v31.0)

El mecanismo de BFS existía desde v20, pero **no funcionaba** por 3 bugs descubiertos en v31.0:

1. **Trampa Alfabética de SQLite UNION** — El `ORDER BY weight DESC` en la query de vecinos usaba `UNION` (no `UNION ALL`), y SQLite optimizaba usando el índice del `concept` (orden alfanumérico) en lugar de respetar el `ORDER BY`. Resultado: los vecinos devueltos eran los primeros **alfabéticamente**, no los más relevantes. Un nodo como `zsh_config` (peso 0.95) perdía contra `api_design_patterns` (peso 0.10) por la letra 'a' < 'z'. Esto **silenciaba al 70%+ de los vecinos legítimos del grafo**.

   **Fix:** `UNION ALL` con `ORDER BY rowid DESC` + deduplicación en memoria Python (`dict.setdefault` preservando orden de inserción).

2. **MCP server descartaba contexto en página 1** — `mcp_server.py` solo incluía `contexto_expandido` en el output cuando `pagina > 1`. El agente nunca veía el rescate relacional en su primera búsqueda (que es la más importante).

   **Fix:** Condición cambiada a `context_window > 0` (independiente de la página).

3. **Límites de BFS insuficientes** — `BIORAG_MAX_VECINOS_POR_NODO` estaba fijo en 3, limitando artificialmente la amplitud del BFS a solo 3 vecinos por paso.

   **Fix:** Default elevado a 6, configurable vía variable de entorno.

#### Resultado empírico (snapshot congelado, 851 nodos activos)

| Caso | Query | Gold | Sin grafo | Con grafo (depth=2) |
|------|-------|------|:---------:|:-------------------:|
| EXP-Q-01 | "panel visual de desarrollo para despacho de tareas" | `kilo_vscode_extension_principal` | ❌ | ✅ **pos 4** |
| EXP-Q-02 | "comprobacion fidedigna de ficheros previo a emitir dictamenes" | `regla_verificar_codigo_real_antes_de_diagnostico` | ❌ | ✅ **pos 21** |
| EXP-Q-03 | "resolucion de colisiones valorativas en bifurcaciones" | `ajuste_tejedora_valencia_desempate_fase1` | ❌ | ✅ **pos 19** |

**Tasa de rescate: 3/3 (100%)**

```bash
# Ejecutar la suite de Abismo Léxico (Paso [4/5] del orquestador):
BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python3 scripts/test_abismo_lexico.py
```

#### Limitaciones (honestidad epistémica)

El rescate por grafo sináptico **no es una solución universal** al Abismo Léxico. Tiene limitaciones inherentes a cualquier BFS con presupuesto finito:

- **Sensibilidad al tamaño del corpus**: a mayor corpus, más candidatos compiten por los slots del BFS (`BIORAG_MAX_CONTEXTOS`). Un nodo gold a profundidad 2 puede quedar fuera del corte si el corpus crece significativamente.
- **Requiere ruta relacional**: el gold debe estar conectado por sinapsis a nodos que sí aparecen en la búsqueda primaria. Si no hay ruta en el grafo, no hay rescate posible.
- **El Concept Hub sigue siendo necesario**: para patrones de búsqueda conocidos (queries recurrentes de usuarios), un bridge explícito es más robusto que depender de la topología del grafo.

#### La estrategia completa contra el Abismo Léxico

BioRAG v31.0 tiene **3 capas de defensa** contra el Abismo Léxico, cada una cubriendo un escenario diferente:

| Capa | Mecanismo | Cuándo funciona | Cuándo falla |
|------|-----------|-----------------|--------------|
| **1. Concept Hub** | Bridges explícitos con 5 ángulos cognitivos | Patrones conocidos, vocabulario del síntoma | Queries nunca antes vistas |
| **2. Grafo Sináptico (v31.0)** | BFS sobre sinapsis Hebbianas | Gold conectado a nodos de la búsqueda primaria | Sin ruta relacional o presupuesto BFS insuficiente |
| **3. Razonamiento del Agente** | El agente descompone la query y reformula | Agente con buen prompt/instrucciones | Agente sin protocolo de descomposición |

Ninguna capa por sí sola resuelve todos los casos. Las 3 juntas cubren un espectro amplio, pero el Abismo Léxico — por definición — siempre tendrá casos límite donde no hay suficiente señal para cruzar la barrera.

---

### 🧩 Comparativa Fundamental: Sinónimos al Guardar vs. Concept Hub vs. Grafo Sináptico

Es crucial no confundir estos tres mecanismos de recuperación semántica, ya que operan en niveles cognitivos y etapas de ejecución completamente distintas:

| Dimensión | 📝 Sinónimos al Guardar (`aprender`) | 🧠 Concept Hub (Paso [3/5]) | 🕸️ Grafo Sináptico / EXP-Q (Paso [4/5]) |
|---|---|---|---|
| **Nivel Cognitivo** | **Léxico / Morfológico** (Palabra a Palabra) | **Semántico / Conceptual** (Modelo Mental) | **Topológico / Asociativo** (Red Hebbiana) |
| **¿Dónde actúa?** | Expansión FTS5 / BM25 de términos directos. | **Búsqueda Primaria** (Inyección de Bridges). | **Expansión de Contexto** (BFS en el Grafo). |
| **Entrada típica** | Palabras equivalentes: `"borrar"` $\rightarrow$ `"eliminar"`. | Frases de síntoma/metáfora: `"interfaz pierde datos al cambiar tab"`. | Query imprevista con **0 palabras compartidas**: `"resolución de colisiones valorativas"`. |
| **¿Qué requiere?** | Vocabularios cercanos o diccionarios (WordNet). | Bridges estructurados en **5 ángulos cognitivos** guardados a priori. | **Conexiones sinápticas** activas entre nodos en el grafo de memoria. |
| **Resultado esperado** | Match léxico directo en FTS5. | Nodo canónico promovido a **Top-1 Primario**. | Nodo rescatado en **Contexto Expandido (Pos #4-#21)**. |
| **Metáfora** | Buscar un libro por **sinónimos de su título** (ej. *Cálculo* vs *Análisis Matemático*). | Ponerle un **cartel o alias por síntoma** en la entrada de la biblioteca (*"Para cuando la ecuación no converge"*). | Encontrar un libro intermedio y seguir las **citas y referencias cruzadas** hacia el libro deseado. |

#### 1. Sinónimos al Guardar (`sinonimos` en `aprender` / WordNet / Domain Dict)
- **Alcance:** Es puramente léxico. Si guardas un nodo sobre `optimización_bd` con el sinónimo `"tunning"`, el sistema sabrá que `"tunning"` = `optimización`.
- **Por qué no basta:** Falla cuando el usuario no usa un sinónimo morfológico, sino una descripción abstracta o un síntoma funcional donde ninguna palabra coincide (ej: *"la aplicación tarda 10 segundos cuando entran muchos usuarios"*).

#### 2. Concept Hub (Paso [3/5] de la Suite)
- **Alcance:** Es conceptual y explícito. Cubre la brecha entre cómo un desarrollador documenta un nodo (vocabulario técnico de implementación) y cómo un usuario sufre un problema (vocabulario del síntoma, metáforas, contraste o jerga).
- **Mecanismo:** Un Concept Hub centraliza hasta 5 puentes cognitivos por concepto. Cuando el usuario busca con cualquier metáfora o síntoma cubierto por el bridge, el sistema lo reconoce en la búsqueda primaria y lo indexa con score alto hacia el nodo canónico.

#### 3. Rescate por Grafo Sináptico (Paso [4/5] - Abismo Léxico EXP-Q)
- **Alcance:** Es relacional, asociativo e implícito. Es la red de seguridad cuando **no existe ningún Concept Hub previo** y tampoco hay sinónimos morfológicos posibles.
- **Mecanismo:** La query encuentra un nodo intermedio (ancla) por coincidencia parcial de dominio; acto seguido, el algoritmo BFS navega a través de las sinapsis Hebbianas ($w_{ij}$) propagando activación para rescatar el nodo de destino en el contexto expandido.

---



### ⚡ Resolución de Latencia y Optimización Matemática

En revisiones intermedias, la expansión semántica generó una explosión combinatoria al concatenar términos sobre la variable `query`, provocando más de 700,000 comparaciones Levenshtein ($O(N \times M)$) y cálculos redundantes en ausencia IDF ($>4.2$ millones de iteraciones de generadores).

En **v29.1** se aplicaron 4 soluciones deterministas:
1. **Aislamiento de la Expansión:** Los términos de Concept Hub, WordNet y Domain Dict se inyectan **exclusivamente en la cláusula FTS5** (`frase`), manteniendo `query` y `tokens_query` puras con los tokens originales del usuario. Reducción de Levenshtein de 26.3s a **0.85s (-92.5% llamadas)**.
2. **Identidad Matemática en Ausencia IDF (`core/tematica.py`):** Reemplazo del generador $O(|A \cup B|)$ por la identidad $\sum_{d \in A \cup B} (A[d] + B[d]) \equiv \sum A.values() + \sum B.values()$ con memoización de perfiles.
3. **Precomputación Vectorial PPMI:** `vector_query()` se calcula una única vez antes del bucle de candidatos.
4. **Filtro de Detección de Idioma:** Prevención de falsos positivos en WordNet inglés sobre tokens españoles sin tilde.

### Resultados de Recuperación (Fase 2: Casos de Prueba de Concept Hubs)

| Caso | Query | Nodo Esperado | SIN Hub | CON Hub (v29.1+) |
|---|---|---|:---:|:---:|
| 1 | "Por qué romper algo que funcionaba puede causar problemas que nadie ve venir" | `leccion_control_flujo_codigo_preexistente` | ❌ 0% | ✅ **TOP 1** |
| 2 | "Cómo aprende un sistema a reforzar lo que funciona sin que nadie se lo enseñe" | `biorag_v20_rpe_dopamina` | ❌ 0% | ✅ **TOP 1** |
| 3 | "Qué trabajos tuvo que hacer un ingeniero para sobrevivir antes de programar" | `historia_tasajera_fumigador_rufino` | ❌ 0% | ✅ **TOP 1** |
| 4 | "un texto que habla sobre cómo la conciencia en las inteligencias artificiales surge de la memoria y el autoreconocimiento comparando con una película de ciencia ficción" | `dennys_morpheus_de_los_transformers` | ❌ 0% | ✅ **TOP 1** |
| 5 | "blueprint of recollection and cognitive persistence tiers in agent systems" | `arquitectura_memoria_biorag` | ❌ 0% | ✅ **TOP 1** |

**Recall@5 en Casos Puenteados: CON Hub 100% (5/5 en Top-1)**

> ⚠️ **Nota de Rigor Metodológico y Alcance Científico:**
> - **Qué demuestran estos 5 casos:** Prueban que el **mecanismo de puentes deterministas de 5 ángulos** (`sinonimo`, `problema`, `solucion`, `situacion`, `ingenuo`) funciona con precisión 100% Top-1 al salvar discontinuidades léxicas extremas cuando el puente ha sido explícitamente estructurado y registrado.
> - **Qué NO demuestran (Límite de Generalización):** No constituyen prueba de generalización universal automática ante consultas imprevistas en "mundo abierto" donde no existe un Concept Hub registrado previamente.
> - **Cómo se aborda el caso no puenteado en mundo abierto:** BioRAG no depende exclusivamente de hubs; cuando una consulta cae en el abismo léxico sin hub previo, la red de seguridad opera en cascada a través de:
>   1. **Expansión Sináptica BFS (Hebbiana):** rescata el nodo mediante co-activación topológica a través de conceptos vecinos (ver EXP-Q).
>   2. **Espacio Latente PPMI-SVD (100d):** detecta afinidad estadística por co-ocurrencia global.
>   3. **Razonamiento del Agente:** traducción semántica del síntoma mediante el protocolo de 3 preguntas (Acción, Dominio, Propiedad).

---

## ⚡ v30.0: Invarianza de Escala, Normalización Intra-Query y Falsos Positivos Cero

### 1. El Problema Científico del Crecimiento del Corpus ($N$)
En sistemas de búsqueda híbrida que combinan señales léxicas (BM25) con señales densas/estructurales, el crecimiento del número de nodos $N$ incrementa logarítmicamente los valores brutos de IDF ($\log N$). La fórmula histórica de BioRAG:
$$\text{bm25\_norm} = \frac{|v|}{|v| + 3.0}$$
utilizaba una constante rígida de denominador ($3.0$) que saturaba cerca de $1.0$ a medida que el corpus crecía de 500 a 1,000+ nodos. Esto comprimía todos los candidatos en el techo del scoring, destruyendo la capacidad de discriminar entre coincidencias exactas y ruido de fondo, forzando recalibraciones manuales continuas.

### 2. Solución: Normalización Min-Max Intra-Query con Guarda de Escala
En **v30.0**, BioRAG adopta el principio de **Invarianza de Escala** derivado de la literatura de Information Retrieval (IR):
- **Cálculo Dinámico por Consulta:** Para cada búsqueda individual, se identifican los valores mínimo ($\text{lo}$) y máximo ($\text{hi}$) del pool de candidatos devuelto por SQLite FTS5.
- **Normalización Proporcional:**
  $$\text{bm25\_norm}(d) = \left( \frac{|v(d)| - \text{lo}}{\text{hi} - \text{lo}} \right) \times \min(1.0, \text{hi})$$
- **Guarda de Escala:** El factor $\min(1.0, \text{hi})$ asegura que consultas sin coincidencias léxicas contundentes (ej. errores tipográficos o consultas ambiguas con $\text{hi} < 1.0$) no inflen artificialmente puntuaciones irrelevantes a $1.0$, protegiendo el ranking semántico.

### 3. Comparabilidad Unificada Frase / Ráfaga
En el servidor MCP (`biorag_recordar`), cuando la confianza de la búsqueda directa es baja, se dispara el fallback de ráfaga asociativa (`buscar_por_rafaga`). Para evitar que cada función estire sus puntuaciones sobre intervalos disjuntos:
- `buscar_por_frase` preserva la envolvente métrica en `self._last_bm25_bounds = (lo, hi, escala)`.
- `buscar_por_rafaga` reutiliza y extiende dinámicamente dichos límites sin recortar, garantizando que el reordenamiento final por score híbrido opere sobre el mismo espacio métrico unificado.

### 4. Calibración Conforme Persistente y Ruido Cero
- **Garantía Conformal:** Umbral dinámico calculado como cuantil percentilar ($\alpha=0.10$, umbral $0.5233$ sobre 926 nodos) persistido en la tabla `calibracion_estado`.
- **Falsos Positivos en Negativo:** **0.00% FP (0 / 40)** verificado en la suite global de 921 casos.
- **Precisión Temática (`por_tema`):** R@1 sube a **70.77%** con un MRR de **0.797** (máximo histórico del proyecto).


## 🧬 Canal 2 Integrado: Asociaciones Enriquecidas del Grafo Sináptico Real (v28.1)

**Cómo un agente sigue un hilo.** `recordar` combina señales de recuperación para aterrizar en varios recuerdos de partida: texto y alias indexados, sustantivos clave, dimensiones y otras señales según el modo. Con `asociados=true`, la respuesta puede añadir el halo `asociaciones_enriquecidas` por resultado: vecinos del grafo con tipo y fuerza de vínculo. El agente puede usar una pista del halo para reformular y obtener un nuevo conjunto de partida, o reunir varios originales para reconstruir un concepto sin reescribir ningún nodo. No es un recorrido obligatorio nodo a nodo: cada nueva búsqueda vuelve a elegir sus entradas. «Consenso de señales» describe esta intuición, no un algoritmo de votación único ni un radio vectorial.

Las [rutas de corrección](#neurona-cortical-hipocampal--recuperación-por-corrección) pueden aportar otra pista en un bloque separado cuando aplican; no sustituyen el Top 5 ni el halo. Este flujo explica cómo el agente puede encontrar más caminos, pero no atribuye una ganancia de recall a cada pieza sin medirla por separado. El diseño de vecindad por rasgos sin texto y sus límites están en la [bitácora](docs/BITACORA_DECISIONES_MEMORIA.md).

**Problema:** el Canal 1 (ranking top-5 por `score_hibrido`) es un juego de suma cero y NO debe mezclarse con el halo asociativo. Lección del 13/08: la comunidad no sirve para re-rankear, sí para asociar. Antes de v28.0 el vecindario se exponía como CSV crudo (`largo_plazo.asociaciones`) sin fuerza de arista ni tipo de sinapsis.

**Cambio (`core/memory_store.py` → `mcp_server.py`):**
- Método `obtener_asociaciones_enriquecidas()` que consulta la **tabla `sinapsis` real** con `LEFT JOIN` a `largo_plazo`, filtra `peso >= 0.50` (mediana real 0.72), prioriza los tipos `pmi_hebbiano` / `co_semantica` / `manual` / `latente_confirmada` y limita `sinonimo_explicito` (hiperdensa) a 2 por nodo.
- Expuesto en `biorag_recordar` como campo aparte `asociaciones_enriquecidas` por resultado, con `fuerza_arista`, `tipo_sinapsis`, `peso_vecino`, `resumen` — solo cuando `asociados=true`. **No toca `score_hibrido` ni el ranking.**
- **Fix de deduplicación (15/08):** el grafo guarda aristas simétricas como dos filas (`A→B` y `B→A`); el método ahora deduplica con `vistos_por_raiz`, conservando la arista de mayor peso. 0 duplicados verificados en 5 consultas (familias 19, 22, 25, 19, 25 items).

**Verificación (regla de las cero regresiones):** benchmark 921 casos contra snapshot congelado da `ORIGINAL == FASE A` byte a byte — R@5 96.14%, R@1 88.76%, MRR 0.916, FP 25%, 34 errores. El fix NO afecta el benchmark (el eval no usa `asociados`). Tests: **16/16 PASS**.

### 🔗 Descubrimiento: hay más de 4 tipos de aristas en el grafo

El sistema no tiene 4 tipos de sinapsis (como sugiere `TIPOS_HOP`): la tabla `sinapsis` real de producción tiene **10 tipos**, distribuidos así (15-08-2026, 16.121 aristas totales):

| Tipo de sinapsis | Aristas | Rol |
|---|---|---|
| `sinonimo_explicito` | 7.021 | Sinónimos curados/explícitos (hiperdensa → limitada a 2/nodo en halo) |
| `pmi_hebbiano` | 2.725 | Co-occurrencia aprendida PPMI (retrofitting hebbiano) |
| `co_ocurrencia` | 2.204 | Co-occurrencia de tokens |
| `co_nombre` | 1.851 | Coincidencia en nombre de concepto |
| `co_semantica` | 1.456 | Coseno semántico de vectores |
| `manual` | 705 | Vínculos explícitos vía `vincular` |
| `latente_confirmada` | 120 | Sinapsis latente elevada a confirmada |
| `legacy_csv` | 25 | Migradas desde CSV (pares simétricos, peso 0.5) |
| `manual_v7` | 13 | Vínculos manuales de versiones anteriores |
| `test` | 1 | Artefacto de test |

### 🏝️ Descubrimiento: las islas/clusters/grupos se forman solos

El grafo de vectores PPMI se **auto-organiza en islas semánticas** — nadie las define a mano. Verificadas el 13/08 (`hallazgo_espectro_completo_islas_...`):
- **105 islas** formadas por kNN mutuo (k=15) + Label Propagation sobre los vectores PPMI+SVD. La señal PPMI es **modular y no degenerada** (sana, con estructura).
- **Sanas y coherentes:** ninguna isla supera los 50 nodos, mediana de tamaño 15. Cada isla es un tema: isla 27 = identidad, isla 29 = CV/frontend, isla 38 = fts5/typo, etc.
- **Rescate con isla ORACULO + coseno intra-isla: 9/13.** El cuello de botella no es la isla en sí — es **proyectar la query a la isla correcta** (5/13). Cableados probados: boost textual por co-comunidad (2/13), gating isla+ranking (0/13), isla proyectada + coseno (1/13) — ninguno supera la proyección directa.
- **Fase B refutada (14/08):** softmax top-3 de comunidades con temperatura NO rescata — descartada con evidencia en `EXPERIMENTS.md`.

**Pendiente (prueba canónica del manifiesto):** validar la propagación de significado puro "playa → piscina/mar/fotos" (que "descansé" encienda "dormí"/"paz") sin palabras compartidas. Documentado en `veredicto_madurez_semantica_canal2_...`.

---

## 📊 Benchmark y Evaluación de Rendimiento (v28.1 — Zero Data Leakage)

> **Números vigentes (v28.1, 921 casos, snapshot `qa_escape_qcr_20260811`):** R@5 **96.03%**, R@1 **88.76%**, MRR **0.917**, FP **17.5%** (33 errores). Los 3 gates de evaluación (pool 35 casos) pasados: por_tema 14/21 ✔, sinonimo 8/14 ✔, sinonimia limpia 2 ✔.
> 
> ⚠️ **Estado del FP en producción:** El **80% FP histórico** se midió con el umbral fijo legado **0.25** (pre-v28.1). v28.1 implementa **calibración conforme percentil** (Vovk 2005, α=0.10, umbral ~0.60) con guardas (α ≥ 1/(n+1), recalibración por drift, guarda degenerada). El umbral calibrado **está activo**. El FP real con el nuevo umbral **es desconocido** — requiere negativos reales de producción (señal B: aprendizaje-post-miss); `BIORAG_NO_LOG=1` desactiva el registro de búsquedas. Ver `docs/ANALISIS_40_NEGATIVOS_REALES.md` y `docs/DECISION_ALPHA.md`.

> Metodología: **Peso excluido del scoring** (`ignore_peso_sinaptico=True`) — campo de juego nivelado sin artefactos de umbral de ruido. Determinismo verificado: 4 corridas idénticas. Tests pytest: 16/16 PASS (v28.0).

### Comparativa de la Evolución de `por_tema` y `sinonimo` (Benchmark Pool 35 Casos)

| Métrica | v18.0–v21.0 | v22.2 | v23.0 | v25.2 (+ Jaccard) | **v26.0 (PPMI+SVD Hybrid)** | **v28.1** | Gate Exigido | Estado |
|---|---|---|---|---|---|---|---|---|
| **por_tema top-5** | 36.92% | 58.46% | 70.77% | 66.67% (14/21) | 66.67% (14/21) | **66.67% (14/21)** | $\ge 10\,/\,21$ | 🏆 **✔ PASA (+40%)** |
| **sinonimo top-5** | 14.28% | 14.28% | 14.28% | 14.28% (2/14) | **57.14% (8/14)** | **57.14% (8/14)** | $\ge 6\,/\,14$ | 🏆 **✔ PASA (+33%)** |
| **sinonimia limpia** | 0 | 0 | 0 | 0 | **2** | **2** | $\ge 1$ | 🏆 **✔ PASA** |
| **GLOBAL R@5 (921)** | — | — | — | — | — | **96.03%** | — | — |

> **Hito v26.0:** Primera versión en la historia del proyecto en destrabar simultáneamente los 3 gates de evaluación (temática, sinónimos y sinonimia limpia) sin depender de modelos preentrenados densos ni GPUs.

**Validación QA completa (921 casos, snapshot congelado):** con la señal PPMI activada por defecto (`BIORAG_PPMI_WEIGHT=0.15`) el sistema obtiene `por_tema` R@5 **86.15%**, `sinonimo` R@5 **83.61%**, GLOBAL R@5 **96.71%**, FP 22.5%. Supera el mejor `por_tema` de v25.2 (81.54% con Jaccard). Ver CHANGELOG v26.0.


> **Nota de veracidad:** el `84.62%` histórico de v23.1 provenía de un snapshot con `por_tema` en un corpus de 614 nodos y backfill parcial de predicados. Medido sobre el corpus real actual (921 casos QA, 2026-08-04), el baseline real de `por_tema` es **67.69%**, y el re-ranking jaccard lo eleva a **81.54%** (+13.85pp) con protecciones (protect-r0, gate 0.04, topk 20) que eliminan las regresiones. Ver `EXPERIMENTS.md` para la narrativa completa.

### Desglose Consolidado por Categoría de Recuperación — v33.0 (921 Casos QA, Snapshot Canónico)

| Categoría | Total Casos | Recall@5 | Recall@1 | MRR | Errores Top-5 / FPs | Estado de Recuperación |
|---|---|---|---|---|---|---|
| **literal** | 487 | **100.00%** | **99.59%** | **0.998** | 0 fallos | Coincidencia léxica directa en FTS5 + BM25 |
| **dormido** | 65 | **100.00%** | **100.00%** | **1.000** | 0 fallos | Nodos consolidados recuperados con activación completa |
| **pregunta_natural** | 65 | **100.00%** | **93.85%** | **0.964** | 0 fallos | Stemming + Sustantivos Clave + BM25 |
| **variante_gramatical** | 65 | **100.00%** | **87.69%** | **0.932** | 0 fallos | Normalización morfológica y lematización |
| **typo** | 65 | **100.00%** | **89.23%** | **0.939** | 0 fallos | Matching difuso por trigramas + PPMI |
| **sinonimo** | 55 | **100.00%** | **56.36%** | **0.721** | 0 fallos | Cobertura total Top-5 vía WordNet + Grafo; R@1 en optimización |
| **por_tema** | 65 | **100.00%** | **63.08%** | **0.772** | 0 fallos | Cobertura total Top-5 vía Jaccard dimensional + PPMI-SVD |
| **cruce_idioma** | 8 | **100.00%** | **62.50%** | **0.740** | 0 fallos | Expansión bilingüe ES/EN + Concept Hubs |
| **negativo (Falsos Positivos)** | 40 | N/A | N/A | N/A | **0 FP (0.00%)** | Calibración Conforme (Conformal Prediction $\alpha=0.05$) |
| **ambiguo (Contradictorias)** | 6 | N/A | N/A | N/A | 2 incompletos | Evaluadas por separado fuera del recall global |
| **GLOBAL RETRIEVAL** | **875** | **100.00%** | **91.77%** | **0.950** | **0 fallos Top-5** | 🎯 **100% Cobertura Top-5 (803/875 en Top-1 directo)** |

> **GLOBAL SUMMARY v33.0 (snapshot canónico, 921 casos):** Global Recall@5: **100.00%** (875/875) | Global Recall@1: **91.77%** (803/875) | MRR: **0.950** | Tasa de Falsos Positivos: **0.00% (0 / 40)** | Fallos de Recuperación Top-5: **0**.

---

### 🔬 Análisis Causal y Metodológico: Deconstrucción del Rendimiento

Para comprender rigurosamente qué produce estos resultados y evitar interpretaciones erróneas sobre el alcance del sistema:

#### 1. ¿Qué produce realmente el 100.00% de Recall@5?
El 100% de Recall@5 significa que **en ninguno de los 875 casos de prueba el recuerdo relevante queda fuera del Top-5**. Esto no es magia ni simulación cerebral; es el resultado de la cooperación estructurada de 6 capas de filtrado y activación:
- **FTS5 BM25 + Stemmer Bilingüe:** Resuelve de inmediato la gran mayoría de casos literales y preguntas naturales (~60% del corpus total).
- **Sustantivos Clave (2 a 10 términos):** Actúan como un ancla semántica determinista, atrayendo queries conceptualmente densas hacia el nodo canónico.
- **Expansión Sináptica BFS (Hebbiana):** Explora hasta profundidad 2 con atenuación por Efecto Fan de ACT-R ($W_j / \text{fan}_j$), rescatando nodos conceptualmente vinculados aunque su texto no coincida.
- **PPMI + SVD (100 dimensiones):** Proporciona la señal de co-ocurrencia estadística para agrupar términos afines sin matrices densas gigantes.
- **Re-ranking Aditivo Multicampo (Spec 005 / v32.3):** Aplica un bono de convergencia de evidencia ($\le 0.085$) cuando los tokens coinciden a través de múltiples campos estructurados (`concepto`, `sinonimos`, `sustantivos_clave`, `contenido`).
- **Calibración Conforme (Split Conformal Prediction):** Fija un percentil dinámico para descartar ruido sin generar falsos positivos en consultas fuera de dominio (0/40 FP).

#### 2. ¿Por qué el Recall@1 es 91.77% y no 100%?
El Recall@1 revela la frontera real del sistema sin embeddings neuronales densos:
- **Categorías con alto R@1:** `literal` (99.59%), `dormido` (100%), `pregunta_natural` (95.38%). Aquí las señales léxicas y de sustantivos clave son unívocas.
- **Categorías con R@1 moderado:** `sinonimo` (56.36%), `cruce_idioma` (62.50%), `por_tema` (67.69%). En estos casos, el nodo gold entra siempre en el Top-5 gracias a la expansión sináptica y dimensional, pero compite contra nodos vecinos que tienen mayor solapamiento superficial de tokens. El re-ranking multicampo sube estos casos hacia las primeras posiciones, pero el desempate fino en Top-1 sigue siendo el área de optimización prioritaria.

#### 3. Generalización vs. Demostración de Concept Hubs
- Los 5 casos documentados de Concept Hubs verifican que el protocolo de 5 ángulos (`sinonimo`, `problema`, `solucion`, `situacion`, `ingenuo`) es un enrutador determinista perfecto para **patrones conocidos y estructurados**.
- Para consultas imprevistas de mundo abierto en el **Abismo Léxico** (sin Concept Hub registrado), el sistema recurre a la red de seguridad topológica (BFS sináptico) y al protocolo de razonamiento y descomposición de consulta del agente.

---

### Desglose Histórico por Categoría de Recuperación — v26.2 (921 Casos QA, Snapshot Aislado)

| Categoría | R@5 v26.1 | R@5 v26.2 | R@1 v26.1 | R@1 v26.2 | Δ R@1 |
|---|---|---|---|---|---|
| dormido | 100.00% | 100.00% | 100.00% | 100.00% | = |
| literal | 100.00% | 100.00% | 99.59% | 99.59% | = |
| **pregunta_natural** | 100.00% | 100.00% | 93.85% | **96.92%** | **+3.07pp ↑** |
| **variante_gramatical** | 98.46% | 98.46% | 90.77% | **93.85%** | **+3.08pp ↑** |
| **typo** | 96.92% | 96.92% | 95.38% | **96.92%** | **+1.54pp ↑** |
| cruce_idioma | 87.50% | 87.50% | 62.50% | 62.50% | = |
| sinonimo | 36.07% | 36.07% | 27.87% | 27.87% | = |
| por_tema | 1.54% | 1.54% | 0.00% | 0.00% | = |
| **GLOBAL R@1** | — | — | **85.58%** | **86.15%** | **+0.57pp ↑** |
| **MRR** | — | — | 0.865 | **0.869** | **+0.004 ↑** |
| **FP Rate (producción)** | **25.0%** (10/40) | **7.5%** (3/40) | — | — | **−70% ↓** |

> **Nota sobre `por_tema`/`sinonimo` en snapshot frío:** Estas categorías dependen del índice PPMI entrenado sobre el corpus real de producción. En snapshot aislado sin vectores PPMI reales, su Recall@5 refleja el comportamiento sin señal #13. En la DB de producción viva: `por_tema` **86.15%**, `sinonimo` **83.61%** (medido en benchmarks de producción v26.0+).

> **GLOBAL SUMMARY (snapshot aislado, 921 casos):** Global R@1: **86.15%** | MRR: **0.869** | FP Negativo (producción): **7.5%** (reducido de 25.0%)

> **Validación de determinismo:** 4 corridas consecutivas idénticas → misma tabla. Snapshot reproducible en `snapshots/ablation_parent_pointers.db`.

> **Scoring híbrido: 12 señales.** Incluye Predicados SRL como Signal #12 (peso 0.20, capacidad de backfill restante, documentada con nota de canibalización), Feedback-Driven Graph Learning (LTP asintótico sobre aristas de spreading activation), La Hormiguita para mantenimiento autónomo del grafo con cuarentena y benchmark gate, y **re-ranking jaccard léxico (v25.2)** como señal de matching en `por_tema` (+13.85pp). Experiments rechazados documentados: JSD, Bayesian BM25, PPR (Diffusión de Calor), FCA (Reticulados de Galois), boost dimensional. Ver `EXPERIMENTS.md`.

---

## 📑 Registro Científico y Validación

### 🔬 Registro Oficial (DOI)
> **Certificado por Zenodo/CERN para integridad académica y preservación técnica.**
>
> [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21204977.svg)](https://doi.org/10.5281/zenodo.21204977)
>
> [Ver registro en Zenodo](https://zenodo.org/records/21204978)

---

## 🧪 Verificación y Reproducibilidad

Los resultados se deben leer con su versión, base de datos y configuración. No todos los experimentos históricos usan el mismo conjunto ni equivalen al gate actual.

### Instalación recomendada (Windows, macOS y Linux)

Se requiere Python 3.11 o 3.12. Usa un entorno virtual para aislar dependencias y ejecutar el instalador con el mismo Python que quedará configurado para MCP.

Clona el repositorio y entra en él:

```text
git clone https://github.com/dennysjmarquez/MemoryBioRAG.git
cd MemoryBioRAG
```

**Windows (PowerShell):**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe install.py
```

**macOS / Linux:**

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install .
.venv/bin/python install.py
```

Si el comando `py -3.11` o `python3.11` no existe, usa el lanzador de Python 3.11/3.12 disponible en el sistema. `requirements.txt` fija el entorno probado y sus pins coinciden con los de `pyproject.toml`; `pip install .` comprueba también el empaquetado y sus metadatos. El instalador configura clientes MCP compatibles, pero la conexión debe verificarse en cada cliente. La base de datos y los datos de WordNet se guardan en el directorio del usuario (`~/.biorag`; en Windows, dentro del perfil del usuario); `BIORAG_PATH` y `BIORAG_NLTK_DATA` permiten indicar rutas alternativas.

El workflow puede ejecutarse manualmente y está configurado para la suite en Linux con Python 3.11/3.12 y el smoke de instalación MCP con Python 3.11 en Windows, macOS y Linux. Los tres smokes y las dos suites pasaron en el [PR #32](https://github.com/dennysjmarquez/MemoryBioRAG/pull/32). Eso no certifica todos los clientes MCP ni otras versiones de Python.

El daemon de mantenimiento sigue siendo opcional y se controla mediante `BIORAG_DAEMON_ENABLED`.

#### Avisos de nuevas versiones en MCP

En el canal Stable, el MCP consulta en segundo plano la política pública `update_policy.json` del repositorio `MemoryBioRAG-Stable` (rama `main`) y solo anuncia el tag indicado en `recommended_tag`, si es estable, existe como tag en `MemoryBioRAG-Stable` y no figura en `blocked_tags`. Así, publicar un tag por sí solo no lo promociona. `update_policy.example.json` es la plantilla para copiar al repositorio Stable con el nombre `update_policy.json`; cuando aún falta, `biorag://version` informa `sin_politica` en vez de filtrar un error 404. El chequeo se ejecuta en segundo plano al iniciar y cada 24 horas, no envía datos de memoria, no interrumpe su uso y nunca instala automáticamente. En un checkout DEV, el comprobador revisa el upstream de esa rama, no una promoción Stable. Usa `BIORAG_UPDATE_CHECK=0` para desactivarlo.

### Publicar en MemoryBioRAG-Stable

El historial remoto incorpora `scripts/publish_stable.py` para publicar el preview
revisado con las notas en `docs/releases/`. Consultar el protocolo de aprobación en
`AGENTS.md` §11. No ejecutarlo para probar este update DEV. El tag Stable se elige
explícitamente y puede diferir de la versión DEV; se transforma solo el candidato,
no las fuentes DEV. La publicación sigue requiriendo autorización separada.

> **Flujo manual y con aprobación explícita.** `MemoryBioRAG` es el repositorio DEV; no se publica directamente como Stable. Los comandos `stage_stable.py` y `release_stable.py` solo preparan candidatos locales: no hacen `git push`, no crean tags y no suben archivos. Un agente puede ejecutar QA y preparar artefactos, pero debe detenerse antes de cualquier publicación remota hasta recibir autorización explícita del dueño del proyecto.
>
> **Estado del destino:** la última publicación verificada al cierre de este ciclo es `v1.2`. Comprueba el estado y la política vigentes antes de preparar una publicación futura; la versión DEV no elige el siguiente tag Stable.

1. **Confirmar versión y QA.** Usa únicamente un tag Stable aprobado en formato `vX.Y`. Las fuentes DEV deben tener `VERSION` y `pyproject.toml` coherentes entre sí; la versión Stable elegida se escribe solo en el candidato. No elijas ni incrementes versiones sin autorización. Ejecuta las pruebas y la QA oficial en copias temporales del snapshot, nunca sobre la base viva. Si una prueba o gate falla, detén el proceso y corrige el código fuente; no cambies pruebas ni saltes verificaciones para obtener un resultado verde.

2. **Crear y revisar la vista previa local.** Usa Python 3.11 o posterior y un entorno aislado con `setuptools>=77` y `wheel`. Elige explícitamente un tag Stable admitido (vX.X); la versión de las fuentes DEV permanece alineada entre `VERSION` y `pyproject.toml`:

   ```bash
   python -m pip install --upgrade "setuptools>=77" wheel
   python scripts/stage_stable.py --version v36.1
   ```

   **Corte formal:** para fijar los archivos en Git y compararlos con Stable, usa
   `--source-commit <SHA-DEV> --stable-repo <clon-local-Stable> --base-tag <tag-publicado>`
   junto a `--version`. No requiere limpiar ni cambiar el checkout, porque lee el
   commit. El diff compara árboles de producto, no listas escritas por el agente.
   [Contrato y límites](docs/REQUISITOS_CORTES_STABLE.md#primera-implementación-corte-inmutable-y-diff-local).

   Para consultar las opciones sin iniciar una ejecución, usa `python scripts/stage_stable.py --help` o `python scripts/release_stable.py --help`.

   `--version` es obligatorio: el script no elige el tag; la versión solicitada se aplica al candidato Stable, no a las fuentes DEV. La vista previa se genera desde el árbol de trabajo actual, aplicando la allowlist y las transformaciones Stable; no es una copia de todo el repositorio DEV. No modifica las fuentes, el índice de Git ni la base de datos, y no publica nada. El resumen imprime el estado, la ruta, el SHA-256, los conteos y los bloqueos/avisos. `READY` termina con código 0; `BLOCKED` o un error, con código 2. No continúes si hay bloqueos y revisa también todos los avisos: `READY` no equivale a aprobación para publicar.

   Revisa estos elementos del candidato:

   - `.staging/stable/preview/report.md`: resumen de gates, bloqueos, avisos y decisiones de inclusión/exclusión.
   - `.staging/stable/preview/manifest.json`: versión, inventario, procedencia y hashes.
   - `.staging/stable/preview/TREE_SHA256`: SHA-256 que confirma el árbol candidato.
   - `.staging/stable/preview/tree/`: contenido completo que se empaquetaría. Confirma, entre otras cosas, el README Stable, los plugins OpenCode y sus hooks, la ausencia del dashboard y la exclusión de bases de datos, credenciales y datos privados.

   **Dónde va cada README:** el `README.md` de la raíz de este checkout documenta el repositorio DEV. No se copia como README de Stable. La fuente del README Stable es `release/README.template.md`; el empaquetador la renderiza como `README.md` en la raíz del candidato, es decir, `.staging/stable/preview/tree/README.md`. En los artefactos, queda como `.stable-release/stable/releases/<candidato>/tree/README.md` y en la raíz del ZIP como `MemoryBioRAG-Stable-v36.1/README.md`. Para cambiar el README de Stable, edita la plantilla, vuelve a generar la vista previa y revisa el nuevo resultado; no reemplaces el README DEV.

   **`tree/` es el candidato autoritativo y completo para Stable.** Solo se conserva una vista previa en `.staging/stable/preview/`; cada ejecución completa la reemplaza y no mantiene historial. Las stages antiguas solo se eliminan si sus manifiestos y SHA-256 se verifican; los releases locales antiguos verificados se trasladan intactos fuera de `.staging/`. Si aparece contenido no reconocible, el empaquetador se detiene para inspección manual en vez de borrarlo o moverlo a ciegas. Si cambias código o la plantilla después de revisar, vuelve a crear y revisar la vista previa: cambiará el árbol/hash vigente.

3. **Preparar artefactos locales desde esa misma vista previa.** Hazlo solo después de revisar el `tree/`; usa la misma versión, la ruta fija de la vista previa y el SHA-256 vigente. En Bash, macOS o Linux, pásalo directamente desde el archivo generado:

   ```bash
   python scripts/release_stable.py \
     --version v36.1 \
     --stage-dir .staging/stable/preview \
     --confirm-tree-sha256 "$(cat .staging/stable/preview/TREE_SHA256)"
   ```

   En PowerShell, lee el mismo SHA-256 y elimina el salto de línea final:

   ```powershell
   $sha = (Get-Content .staging/stable/preview/TREE_SHA256 -Raw).Trim()
   python scripts/release_stable.py --version v36.1 --stage-dir .staging/stable/preview --confirm-tree-sha256 $sha
   ```

   `--version` debe ser el mismo tag usado para crear la vista previa; `--stage-dir` solo admite `.staging/stable/preview`; y `--confirm-tree-sha256` debe ser el hash exacto revisado. El script vuelve a comprobar la integridad y las validaciones, pero no vuelve a seleccionar ni leer archivos del árbol DEV. Si la vista previa cambió o se regeneró, el hash anterior no sirve: inspecciona el nuevo candidato antes de continuar.

   Una ejecución correcta termina con código 0 e informa la carpeta de salida bajo `.stable-release/stable/releases/<versión>-<fecha>-<id>/`. Allí quedan `tree/`, el ZIP fuente, el wheel, `release-manifest.json` con hashes y un informe. El ZIP fuente contiene el candidato completo, incluida la skill y los plugins OpenCode V1/V2. El wheel actual no incluye esos recursos; no lo presentes como instalador completo ni lo subas a PyPI hasta resolverlo y volver a validar la instalación. Un error termina con código 2. El comando prepara archivos locales únicamente: no crea commits ni tags, no hace push, no sube archivos y no publica.

4. **Inicializar o actualizar el repositorio Stable.** En un clon limpio de `MemoryBioRAG-Stable`, coloca únicamente el contenido del `tree/` revisado y elimina archivos de producto que ya no pertenezcan al candidato; no copies el repositorio DEV, `.staging/`, snapshots, bases de datos ni otros artefactos locales. Si sigue vacío, crea la rama inicial `main`; para versiones posteriores, parte de la rama `main` existente. Nunca ejecutes estos comandos desde el checkout DEV:

   ```bash
   git remote -v
   git status --short
   git add --all
   git diff --cached --check
   git diff --cached --stat
   git commit -m "release: MemoryBioRAG-Stable v36.1"
   ```

   `git add --all` es válido aquí solo porque el clon Stable debe contener exclusivamente el candidato revisado. Revisa el diff y pide aprobación explícita del dueño antes de publicar la rama:

   ```bash
   git push -u origin main
   ```

5. **Crear el tag y el GitHub Release, solo después de aprobar el commit de `main`.** Usa el mismo tag `vX.Y` y no reutilices tags publicados. Desde el clon Stable:

   ```bash
   git tag -a v36.1 -m "MemoryBioRAG-Stable v36.1"
   git push origin v36.1
   ```

   Luego, con las notas en inglés ya revisadas y las rutas reales de los artefactos:

   ```bash
   gh release create v36.1 --verify-tag \
     --repo dennysjmarquez/MemoryBioRAG-Stable \
     --title "MemoryBioRAG-Stable v36.1" \
     --notes-file "<notas-aprobadas.md>" \
     "<ruta-al-ZIP-fuente>" "<ruta-al-wheel>"
   ```

   Verifica el resultado con `gh release view v36.1 --repo dennysjmarquez/MemoryBioRAG-Stable` y coteja el tag, los adjuntos y sus SHA-256 con el manifiesto local. Confirma también que `update_policy.json` recomienda ese mismo tag. `--verify-tag` evita que `gh` cree un tag implícitamente.

**Versiones con defectos.** No borres ni muevas un tag o release publicado para corregir un fallo ordinario; prepara una nueva versión aprobada y enlázala como corrección. Ante una exposición crítica de credenciales o un artefacto inutilizable, detén el proceso, avisa al dueño y sigue su decisión explícita de respuesta. Esta guía no autoriza a un agente a ejecutar ninguna acción remota.

### Snapshot de Base de Datos para Pruebas

El repositorio incluye un snapshot congelado listo para usar sin necesidad de la DB de producción:

```bash
# Snapshot incluido en el repo:
# snapshots/qa_escape_qcr_20260811.db  — corpus de referencia congelado

# Para apuntar cualquier script de evaluación al snapshot:
BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python3 scripts/evaluar_qa.py

# Para crear tu propio snapshot desde tu DB activa (~/.biorag):
#   IMPORTANTE: NO uses `cp`. La DB viva corre en WAL mode y `cp` copia solo el
#   archivo .db ignorando el -wal no checkpointeado -> copia corrupta.
#   Usa la API backup de SQLite, que hace checkpoint del WAL y produce una copia consistente:
python3 << 'EOF'
import sqlite3, os, time
from pathlib import Path
src = str(Path.home() / ".biorag" / "memory_biorag.db")
dst = f"scripts/mi_snapshot_{time.strftime('%Y%m%d')}.db"
con = sqlite3.connect(src); con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
out = sqlite3.connect(dst); con.backup(out)
out.close(); con.close()
print("Snapshot creado:", dst)
EOF
BIORAG_PATH=scripts/mi_snapshot_$(date +%Y%m%d).db python3 scripts/evaluar_qa.py
```

### ⚙️ ZONA DE OPERACIONES — Reentrenamiento y Evaluación (para un evaluador externo)

Todo lo que un ingeniero externo necesita para reentrenar y evaluar la DB, en un solo lugar.

#### Los DOS tipos de reentrenamiento (y cuándo corre cada uno)

Los vectores PPMI+SVD **NO se auto-calibran en cada guardado**: son un snapshot persistido en las tablas `tokens` y `nodos`, entrenados en el momento de la última reindexación. Si copias una DB sin esas tablas (p. ej. snapshots anteriores a v26.0), la señal #13 queda en cero (verificado: `scripts/snapshot_prf_real.db` da sinonimo 70.49% con señal #13 = 0).

| Tipo | Mecanismo | Cuándo corre | Qué hace |
|---|---|---|---|
| **1. Reentrenamiento incremental (suave)** | `fold_in_nodos` (core/ppmi_vectorizer.py) | En cada ciclo de sueño | Los conceptos nuevos reciben un vector instantáneo (<10ms) promediando los tokens de la matriz existente. **No toca el grafo entero, no reentrena el SVD.** |
| **2. Reentrenamiento completo (espectral)** | `reindexar_ppmi_svd` (core/ppmi_vectorizer.py) | Automático: solo si **≥7 días** Y **≥50 nodos acumulados** (`_ppmi_full_reindex_due`). Manual: cuando lo fuerces. | Recalcula **todo** el SVD (100 dims) + Retrofitting Hebbiano sobre el grafo completo, regenerando las tablas `tokens` y `nodos`. |

El contador `ppmi_nodos_acumulados` (tabla `data`) cuenta los nodos nuevos desde la última reindexación completa. No es un backlog de nodos sin entrenar: los nodos nuevos ya tienen vector (vía fold-in); solo marca cuándo conviene hacer el full espectral para recalibrar el SVD global. Se incrementa en cada ciclo de sueño y se resetea a `0` cuando corre el full.

Además, **SDM** (core/sdm.py) reindexa incrementalmente el *dirty set* en cada consolidación y hace full reindex cada **24 h** (`SDM_FULL_REINTERVAL=86400`).

#### Comando para forzar el reentrenamiento completo (Signal #13)

Un solo comando, sobre cualquier DB, fuerza el full espectral **ya** (no espera los 7 días ni los 50 nodos):

```bash
# Sobre la DB de producción
./scripts/reentrenar_ppmi.sh

# Sobre cualquier DB (snapshot, copia, evaluación)
./scripts/reentrenar_ppmi.sh scripts/snapshot_prf_real.db
# o equivalente:
BIORAG_PATH=scripts/snapshot_prf_real.db python3 scripts/reentrenar_ppmi.py
```

**Comando directo sin script** (la función es `reindexar_ppmi_svd` en `core/ppmi_vectorizer.py:298`):

```python
# Entrenar manualmente los vectores PPMI+SVD de cualquier DB por comando:
import os, sqlite3
from core.ppmi_vectorizer import reindexar_ppmi_svd
con = sqlite3.connect(os.path.expanduser("~/.biorag/memory_biorag.db"))  # o ruta a snapshot
reindexar_ppmi_svd(con, dim=100, retrofit_lam=0.2, retrofit_iters=5)
con.close()
```

Verificado (2026-08-10): 688 nodos → 4.3s; 846 nodos → 7.2s; contador `ppmi_nodos_acumulados` reseteado a 0. Regenera las tablas `tokens` y `nodos` (SVD truncado completo + retrofitting Hebbiano) y reactiva la señal #13 en la DB.

El script muestra el estado ANTES/DESPUES (tokens, nodos, con_vector, última reindex, acumulados) y reentrena en segundos. Verificado (2026-08-10): 846 nodos en 7.2s, contador reseteado a 0.

#### Despertar la neurona (práctica acelerada)

La neurona de BioRAG (ver [La Neurona de BioRAG](#-novedades-de-la-versión-v340--la-neurona-de-biorag)) aprende sola cada vez que se consolida la memoria: hasta 8 recuerdos × 7 preguntas por consolidación, dentro de 3 s, con costo fijo. En una memoria nueva con uso normal eso alcanza (examen listo en ~15 consolidaciones, ver [Cuánto tarda en aprender sola](#cuánto-tarda-en-aprender-sola-v341)). En una memoria que **ya tiene cientos de recuerdos** y recibe pocos nuevos, juntar el examen y ascender el primer campeón puede tardar semanas.

Este script hace **en minutos lo mismo que haría el uso**: repite N veces `neurona.practicar(db, [])`, exactamente lo que corre tras cada consolidación, con las mismas protecciones (guardia, piso por categoría, margen "primero no dañar" y retiro si daña algo). No es otro entrenamiento.

```bash
# Sobre la DB de producción (o la de BIORAG_PATH)
./scripts/despertar_neurona.sh

# Sobre cualquier DB (copia, evaluación)
./scripts/despertar_neurona.sh ruta/copia.db
./scripts/despertar_neurona.sh ruta/copia.db --ciclos 300     # default 500 (~22 min con ~900 recuerdos)
./scripts/despertar_neurona.sh ruta/copia.db --minutos 10     # tope de tiempo
./scripts/despertar_neurona.sh ruta/copia.db --hasta-techo    # cortar en el primer techo

# Solo mirar el estado (no escribe nada)
./scripts/despertar_neurona.sh --estado

# Deshacer: borrar lo aprendido (vuelve la fórmula a mano)
./scripts/despertar_neurona.sh --olvidar --si

# Otro intérprete (p. ej. un venv)
PYTHON=.venv/bin/python ./scripts/despertar_neurona.sh
```

**Qué escribe:** solo la tabla `neurona_estado`. Verificado sobre una copia del snapshot: con la DB ya abierta, 40 ciclos cambian `neurona_estado` y las otras 48 tablas quedan idénticas. Abrir la DB, como cualquier arranque de BioRAG, corre además el arranque normal del motor (por ejemplo, la síntesis DMN E10). Antes de escribir hace un **respaldo** con la API backup de SQLite (`<db>.antes_despertar_<fecha>.db`), salvo `--sin-respaldo`.

**Dónde correrlo:** sobre la **misma DB que vas a usar**. Lo aprendido es de esa memoria: un campeón entrenado en otra DB y copiado daña, y el piso lo termina retirando. Lo recomendado:
1. Correrlo sobre una copia y medir con tu QA sobre esa copia (`BIORAG_PATH=copia.db ./scripts/run_qa_suite.sh`). Para el snapshot oficial, la QA lo hace en un solo paso: `python scripts/evaluar_qa.py --con-neurona` (ver [La neurona en la QA](#la-neurona-en-la-qa-cada-base-tiene-la-suya)).
2. Si te convence, correrlo sobre la real.

El snapshot congelado oficial (`snapshots/`) se rechaza, porque es la referencia de la QA.

**Qué muestra:** el estado ANTES y DESPUÉS (o, con `--estado`, el estado actual) en palabras de cualquier persona, sin jerga. Si no encuentra una mejora segura no asciende a nadie, y el motor queda exactamente igual a la fórmula a mano. Ejemplo real de `--estado` en una memoria que acaba de empezar:

```text
  ESTADO DE TU NEURONA
  ────────────────────────────────────────────────────────────────────────────
  ¿Está encendida?              ✅ sí
  ¿Ya mejora tus búsquedas?     ⏳ todavía no: se usa la fórmula de siempre (fórmula a mano)
  Etapa                         1 de 3 · Juntando preguntas
                                todavía no tiene suficientes preguntas para presentar su examen.

  SU EXAMEN (preguntas que ella misma se hace con tus recuerdos)
    Para estudiar               [░░░░░░░░░░░░░░░░░░░░]    5 de 150
    De control (nunca estudia)  [░░░░░░░░░░░░░░░░░░░░]    0 de 40

  SU HISTORIAL
    Veces que practicó          3     (1 vez por cada consolidación de la memoria)
    Última práctica             hace un momento
    Veces que aprobó            0
    Veces que la quitaron       0     ✅ bien

  👉 En resumen: está viva y aprendiendo. Le faltan 145 para estudiar y 40 de control.
     Practica unos segundos cada vez que se consolida la memoria (consolidar,
     dormir o cerrar sesión; guardar solo no basta). Para acelerar:
     ./scripts/despertar_neurona.sh --minutos 20
```

Cómo leerlo:

| Línea | Qué significa |
|---|---|
| **¿Ya mejora tus búsquedas?** | ⏳ *todavía no*: tus búsquedas salen con la fórmula a mano. 🏆 *sí*: la neurona ya ordena tus resultados. |
| **Etapa** | **1 · Juntando preguntas** → **2 · Presentando su examen** (ya tiene preguntas; solo se activa si mejora sin dañar nada) → **3 · Trabajando**. |
| **Para estudiar / De control** | Las preguntas que la neurona se hace con tus recuerdos. Las *de control* (el 20 % de recuerdos, la "guardia") nunca las estudia: sirven para comprobar que aprendió y no memorizó. Necesita 150 y 40. |
| **Veces que practicó** | Sube 1 con cada **consolidación** (`consolidar`, `sueno` o cerrar sesión con `contexto_fin`). `aprender` deja el recuerdo en corto plazo y no cuenta hasta que se consolida: 10 `aprender` + 1 `consolidar` = 1 práctica. Si sube, está viva. |
| **Última práctica** | Cuándo guardó por última vez lo aprendido. |
| **Veces que aprobó / que la quitaron** | Aprobó = pasó a trabajar. La quitaron = empeoraba algo y volvió sola a la fórmula; debe quedar en 0. |
| **Aciertos en 1er lugar** *(cuando ya trabaja)* | En sus preguntas de control: fórmula contra neurona. |
| **Prudencia** *(cuando ya trabaja)* | El margen "primero no dañar": solo cambia el orden si está segura. |

**Verificado (2026-10-24), sobre una copia del snapshot canónico (~900 recuerdos):** 500 ciclos en 1017 s, 6 ascensos y 0 retiros. En la guardia, el primer lugar pasa de 77.8 % (fórmula) a 87.0 % (neurona). Después, la QA oficial sobre esa copia: **R@1 91.66 → 94.06 %, R@5 99.89 → 100 %, MRR .949 → .964, FP 0/40, GATE OK**, ninguna categoría por debajo del piso. Salida completa en `docs/Mi neurona en el sistema/experimento_07_la_neurona_escucha/resultados/despertar/`.

#### Comando para el ciclo de sueño completo

Consolida corto_plazo + corre el fold-in/full automático según condiciones + SDM:

```bash
python3 sleep_cycle.py
```

#### Comando para la evaluación QA completa

```bash
# Suite orquestadora completa
./scripts/run_qa_suite.sh

# Evaluación directa sobre cualquier DB (usa BIORAG_PATH)
BIORAG_PATH=scripts/snapshot_prf_real.db python3 scripts/evaluar_qa.py
```

> Resultado verificado (2026-08-10): reentrenando el snapshot `snapshot_prf_real.db` (688 nodos) la señal #13 se activa y sinonimo sube de **70.49% → 81.97%** y GLOBAL R@5 de **95.57% → 96.37%**. Los vectores no se auto-calibran por copiar la DB: hay que reentrenarlos o partir de una DB que ya los tenga entrenados.

#### La neurona en la QA (cada base tiene la suya)

La neurona de ranking aprende con los recuerdos de **la base donde vive** y guarda lo aprendido dentro de ella (tabla `neurona_estado`). No viaja entre bases: la de tu DB viva no está en el snapshot, y una copiada a otra base daña (el piso la retira). Por eso la QA oficial, que mide una copia del snapshot, muestra la fórmula a mano sola aunque tu neurona esté trabajando.

Desde ahora `evaluar_qa.py` (y `run_qa_suite.sh`, que le pasa los argumentos) hace tres cosas más:

1. **Dice la verdad antes de medir:** qué base mide, si tiene neurona y si tu DB viva sí la tiene. Lee tu DB viva en solo lectura, sin abrir el motor sobre ella. Si la neurona está en otra base, nombra el parámetro para verla.
2. **Mide las dos columnas en la misma corrida:** el orden de la fórmula sola (antes de la neurona) y el que sirvió el motor (después). Mismas preguntas, misma base, mismo instante: solo cambia quién ordena el top-5. Un "espía" envuelve `neurona.reordenar` y anota los dos órdenes, sin cambiar ningún resultado.
3. **Vigila que no dañe** (entra al gate): Recall@5 idéntico, el total de aciertos en 1er lugar no baja y ninguna categoría pierde más de `BIORAG_QA_NEURONA_TOL_CASOS` casos en 1er lugar (default 1, el mismo piso que la neurona se exige a sí misma).

Cómo se decide si se entrena:

| Comando | La base medida YA tiene neurona | La base medida NO tiene neurona |
|---|---|---|
| `./scripts/run_qa_suite.sh` (el de siempre) | la usa tal cual, sin entrenar: tabla con 🧠 | tabla de siempre + el aviso |
| `./scripts/run_qa_suite.sh --con-neurona` | la usa tal cual, sin entrenar: tabla con 🧠 | **pregunta**: cuánto tardaría y "¿La entreno ahora? [s/N]". *s* → entrena en la copia y sigue la prueba; *n* o Enter → tabla de siempre |
| `... --con-neurona --si` | igual | entrena sin preguntar (CI o scripts) |

Sin una persona frente a la terminal (CI, tubería), `--con-neurona` no pregunta ni entrena: nadie dijo que sí. Para eso está `--si`.

```bash
# Tu QA de siempre, con la opción de ver la neurona (pregunta antes de entrenar)
./scripts/run_qa_suite.sh --con-neurona
./scripts/run_qa_suite.sh --qa-only --con-neurona               # solo la QA de 921 casos
python scripts/evaluar_qa.py --con-neurona --minutos 10         # con tope de tiempo
python scripts/evaluar_qa.py --con-neurona --si                 # sin preguntar

# Medir tu propia memoria con tu propia neurona (la QA mide una copia; tu DB no se toca)
BIORAG_PATH=~/.biorag/memory_biorag.db python scripts/evaluar_qa.py
```

Lo que sale cuando la base medida **no** tiene neurona pero tu DB viva sí (corrida real del 2026-10-25; aquí la "DB viva" es una copia del snapshot con 111 prácticas):

```text
🧠 NEURONA DE RANKING
   Base medida:  snapshots/qa_escape_qcr_20260811.db  (snapshot oficial; se mide una copia temporal)
   Neurona:      ⏳ esta base no tiene una neurona entrenada
                 → la tabla es la FÓRMULA A MANO SOLA (el piso)
   Tu neurona:   🏆 ACTIVA en tu DB viva (/tmp/qa/snap_train.db)
                 entrenada con esa memoria · 111 prácticas · aprobó 3 veces · la quitaron 0
                 en su examen de control acierta el 1er lugar: fórmula 78.8 % → neurona 95.5 %
   Cada base tiene su propia neurona: lo que aprendió tu DB viva no viaja a la
   copia que mide esta QA. Por eso aquí no se ve (y eso es correcto).
   Para ver la neurona en esta QA (sin tocar ninguna base original):
     python scripts/evaluar_qa.py --con-neurona
       → pregunta si quieres entrenar una en la copia temporal y la mide
     BIORAG_PATH=/tmp/qa/snap_train.db python scripts/evaluar_qa.py
       → mide tu propia memoria con tu propia neurona
```

Lo que pregunta `--con-neurona` cuando la base medida no tiene neurona (corrida real con `./scripts/run_qa_suite.sh --qa-only --con-neurona`):

```text
🧠 Usaste --con-neurona, pero esta base no tiene una neurona entrenada.
   Para verla en la tabla hay que entrenarla primero:
     · hasta 500 prácticas, como máximo ~25 min (cada una dura hasta 3 s;
       con ~900 recuerdos, 500 prácticas tardaron 23 min).
     · necesita por lo menos unos 3 min para juntar su examen y aprobarlo; con menos
       puede no aprobar, y entonces la tabla sale igual que siempre.
     · se entrena en la copia temporal: tu base no se toca.
   Después sigue la prueba con los mismos 921 casos.
   Si dices que no, sale la tabla de siempre (sin neurona).
¿La entreno ahora? [s/N]:
```

Lo que sale cuando la base medida **sí** tiene neurona (la misma copia; corrida real): la tabla de siempre muestra lo que sirve el motor y, al final de cada fila, cuánto cambió la neurona el 1er lugar. Debajo, el detalle:

```text
cruce_idioma           | 8      |  100.00% |   75.00% |  0.875 | 0           🧠 +12.50 pp (fórmula sola 62.50%)
dormido                | 65     |  100.00% |  100.00% |  1.000 | 0           🧠 = igual (fórmula sola 100.00%)
literal                | 487    |  100.00% |   99.79% |  0.999 | 0           🧠 +0.20 pp (fórmula sola 99.59%)
por_tema               | 65     |  100.00% |   78.46% |  0.872 | 0           🧠 +15.38 pp (fórmula sola 63.08%)
pregunta_natural       | 65     |  100.00% |   95.38% |  0.977 | 0           🧠 +1.53 pp (fórmula sola 93.85%)
sinonimo               | 55     |  100.00% |   61.82% |  0.742 | 0           🧠 +5.46 pp (fórmula sola 56.36%)
typo                   | 65     |  100.00% |   93.85% |  0.967 | 0           🧠 +4.62 pp (fórmula sola 89.23%)
variante_gramatical    | 65     |  100.00% |   93.85% |  0.965 | 0           🧠 +4.62 pp (fórmula sola 89.23%)
GLOBAL SUMMARY (Retrieval) | 875    |  100.00% |   94.40% |  0.966 | 0           🧠 +2.51 pp (fórmula sola 91.89%)

LA NEURONA EN ESTA QA (misma base, mismas preguntas; solo cambia quién ordena el top-5)
  Recall@5 y falsos positivos: idénticos (la neurona solo reordena los mismos 5).
  Búsquedas que la neurona reordenó: 398 de 875.
  La respuesta correcta SUBIÓ al 1er lugar en 27 y BAJÓ del 1er lugar en 5 (neto +22).
  Mejoró su puesto en 39 · empeoró en 11.
  Tiempo de la neurona por búsqueda: mediana 0.12 ms · 95 % bajo 0.17 ms · peor 2.06 ms.
  Control de daño: ✅ pasa (ninguna categoría pierde más de 1 caso en 1er lugar; en total no baja)
```

**Cómo se comprobó que la medición es correcta (2026-10-25, misma máquina, `PYTHONHASHSEED=1`):**

| Corrida | Qué se midió | Resultado |
|---|---|---|
| 1 | Código anterior, snapshot | R@5 100 · R@1 91.89 · MRR 0.950 · FP 0/40 |
| 2 | Código nuevo, snapshot (con el aviso) | tabla **idéntica** a la corrida 1, línea por línea |
| 3 | Código nuevo, copia con neurona | columna "fórmula sola" = corrida 1 en **todas** las categorías (R@1 y MRR); con neurona R@1 94.40 · MRR 0.966; R@5 y FP iguales |
| 4 | La misma copia con `BIORAG_NEURONA=0` | tabla = columna "fórmula sola" de la corrida 3 |
| 5 | Código nuevo, snapshot, `--con-neurona` (500 prácticas en la copia, 23 min) | R@1 91.89 → **94.97** · MRR 0.950 → 0.970 · R@5 y FP iguales · 27 respuestas suben al 1er lugar y ninguna baja · GATE OK · el snapshot conserva su sha256 |
| 6 | `./scripts/run_qa_suite.sh --qa-only --con-neurona`, respuesta **n** | pregunta y no entrena; tabla **idéntica** a la corrida 1; suite FINALIZADA CON ÉXITO |
| 7 | `./scripts/run_qa_suite.sh --qa-only` sobre una copia que ya tiene neurona (5 min de `despertar`) | **no entrena**: usa la que hay; R@1 91.89 → 95.20 · MRR 0.950 → 0.971 · control de daño pasa |
| 8 | `--con-neurona --minutos 5`, respuesta **s** | pregunta, entrena 110 prácticas y sigue: R@1 91.89 → 94.97 · GATE OK |

Ninguna base original se escribe: el estado de tu DB viva se lee en solo lectura y `--con-neurona` practica sobre la copia temporal, que se borra al terminar. La copia de la corrida 3 tiene el mismo sha256 antes y después de la QA. El bloque `neurona` de `qa_metrics.json` trae las dos columnas por categoría, los cambios, los tiempos y el control de daño, listos para CI. Salidas completas de las corridas: `docs/Mi neurona en el sistema/qa_con_neurona_20261025/`.

**Límites:** cuánto mejora depende de la neurona que se entrenó. La práctica tiene un tope de 3 s por ciclo, así que cada entrenamiento puede salir algo distinto, sobre todo en otra máquina: en la misma máquina, dos entrenamientos de 500 prácticas dieron R@1 94.40 % (corrida 3) y 94.97 % (corrida 5), y dos de 5 minutos dieron 95.20 % (corrida 7) y 94.97 % (corrida 8). Más prácticas no garantizan más aciertos en esta QA. Compara siempre las dos columnas de la misma corrida. Las preguntas de la QA se escribieron para el snapshot, así que sobre tu DB viva algunas respuestas no existen o significan otra cosa: allí la QA sirve para comparar fórmula sola contra neurona, no para compararse con la tabla oficial.

---

### Test 1 — Suite Biológica Completa (112 tests unitarios)

**Qué verifica:** LTP/LTD, ciclo de sueño, inferencia transitiva, SRL por roles, inhibición GABA, spreading activation, sinonimia limpia, SDM query-by-example, re-ranking Jaccard y 100+ comportamientos del motor.

```bash
python3 test_memory.py
```

**Resultado esperado:** `112 tests passed`

---

### Test 2 — QA Cranfield Completo (921 casos, 8 categorías)

**Qué verifica:** Recall@5 y Recall@1 sobre el corpus de producción. Evalúa recuperación exacta, typos, sinónimos, cruce de idiomas, preguntas naturales, búsquedas temáticas y falsos positivos. Sigue el paradigma Cranfield (*known-item search*), el estándar formal de IR desde hace 60 años.

```bash
# Con el snapshot incluido (recomendado para reproducibilidad exacta)
BIORAG_PATH=scripts/snapshot_prf_real.db python3 scripts/evaluar_qa.py

# Con la DB de producción activa
python3 scripts/evaluar_qa.py

# Script orquestador completo
./scripts/run_qa_suite.sh
```

**Resultado esperado (con `BIORAG_PPMI_WEIGHT=0.15`, 921 casos, snapshot congelado):**

| Categoría | Recall@5 |
|---|---|
| `literal` | ~100% |
| `dormido` | ~100% |
| `typo` | ~98.5% |
| `variante_gramatical` | ~95.4% |
| `pregunta_natural` | ~100% |
| `cruce_idioma` | ~87.5% |
| `sinonimo` | **~83.6%** |
| `por_tema` | **~86.2%** |
| **GLOBAL** | **~96.7%** |

---

### Test 3 — Motor PPMI+SVD+Retrofitting (35 casos — gates de evaluación)

**Qué verifica:** Los gates de evaluación del motor semántico vectorial.

> **Nota de arquitectura:** El motor PPMI está implementado en dos niveles:
> 1. **`scripts/ppmi_svd_retro.py`** (este repo) — evaluación contra la DB activa de producción. Mide el comportamiento integrado con el grafo vivo.
> 2. **Repo hermano `word2vec`** (`scripts/ppmi_svd_retrofit.py`) — evaluación aislada contra el snapshot congelado `memory_biorag_snapshot_20260808.db`. Reproduce los 3 gates simultáneos documentados en v26.0.

```bash
# Test integrado (este repo) — reentrena PPMI+SVD completo sobre DB activa, resetea ppmi_nodos_acumulados a 0 y evalúa
python3 scripts/ppmi_svd_retro.py --eval


# Sin retrofitting (baseline de comparación)
python3 scripts/ppmi_svd_retro.py --eval --no-retrofit

# Control de cordura — coseno semántico entre dos tokens
python3 scripts/ppmi_svd_retro.py --par sistema memoria

# Para los 3 gates completos (repo word2vec, snapshot congelado):
# cd ../word2vec && python3 scripts/ppmi_svd_retrofit.py --eval
```

**Resultados en producción (evaluado en vivo — 2026-08-10):**

| Gate | Umbral | `ppmi_svd_retro.py` (DB activa) | `ppmi_svd_retrofit.py` (snapshot congelado) |
|---|---|---|---|
| `por_tema` top-5 | ≥ 10/21 | **10/21 ✔** | **14/21 ✔** |
| `sinonimo` top-5 | ≥ 6/14 | 1/14 ✗ | **8/14 ✔** |
| `sinonimia limpia` | ≥ 1 | — | **2 ✔** |

> **Por qué difiere:** la evaluación integrada usa la DB activa (~800+ nodos, sinónimos de producción); el snapshot congelado tiene 803 nodos del 2026-08-08 con la distribución exacta con la que se calibró el sistema. La señal IDF-Synonym depende de la distribución de sinónimos curados, que varía con el corpus. La ganancia de sinónimos en producción viene del pipeline completo (`evaluar_qa.py`), no del módulo PPMI aislado.

> **💡 Glosario Técnico del Motor Vectorial:**
> * **Reentrenamiento Espectral (Full SVD):** Toma la matriz de co-ocurrencia del corpus activo, calcula la descomposición en valores singulares (TruncatedSVD a 100 dims) y reajusta la geometría global del espacio semántico.
> * **Fold-in Incremental:** Inyecta un nodo nuevo al espacio vectorial existente en $<10\text{ ms}$ promediando sus tokens ponderados por IDF, permitiendo guardados en tiempo real sin congelar la CPU.




---

### Test 4 — Tests Adversariales y Fuzzing (33 casos)

**Qué verifica:** Robustez ante entradas corruptas o maliciosas: SQL injection, bytes nulos, texto de 60K caracteres, emojis, JSON roto, valores numéricos fuera de rango. Cero excepciones no controladas, cero mutaciones de estado.

```bash
python3 scripts/fuzz_qa.py
```

**Resultado esperado:** `33/33 EXITOSO — 0 fallos — 0 mutaciones de estado`

---

### Test 5 — Concurrencia (20 hilos + 20 clientes HTTP simultáneos)

**Qué verifica:** Lecturas y escrituras simultáneas sobre SQLite WAL — sin bloqueos, sin colisiones sinápticas, sin dobles despertares de nodos dormidos.

```bash
python3 scripts/concurrencia_qa.py
```

**Resultado esperado:** `0 colisiones de escritura | 0 bloqueos de DB | ≤ 2.52s total`

---

### Test 6 — Benchmarking de Escala (hasta 50.000 nodos)

**Qué verifica:** Tiempos de respuesta del motor con volúmenes crecientes de datos sintéticos.

```bash
python3 scripts/escala_qa.py
```

**Resultado esperado:**

| Operación | 50K nodos | Complejidad |
|---|---|---|
| Búsqueda BM25/FTS5 | ≤ 0.31s | O(N log N) |
| Fuzzy/Trigram fallback | ≤ 0.08s | O(log N) |
| Ciclo de sueño | ≤ 45s | O(N) — background, no afecta usuario |

---

### Test 7 — Ablation: Re-ranking Jaccard (+13.85pp por_tema)

**Qué verifica:** La ganancia real de +13.85pp en `por_tema` producida por el re-ranking jaccard, validada sobre un holdout 50/50 estratificado con seed fija (no sobre-optimización).

```bash
# Fase A: baseline real sobre corpus completo (establece punto de partida honesto)
python3 scripts/experimento_faseA_eval.py /tmp/salida_faseA.json

# Fase B: holdout 50/50 con seed fija — la mitad B nunca vio el ajuste
python3 scripts/experimento_faseB_holdout.py

# Fase B con protect-r0 — configuración ganadora (cero regresiones R@1)
python3 scripts/experimento_faseB_protect_r0.py
```

---

### Test 8 — Tests Especializados por Componente

```bash
# SDM Query-by-Example
python3 tests/test_sdm_query_by_example.py

# SDM suite completa y diversidad de casos
python3 tests/test_sdm_completo.py
python3 tests/test_sdm_diverso.py

# Evaluación causal SRL
python3 tests/test_eval_causal_srl.py

# PPMI — reindexación selectiva y propagación de vecinos
python3 scripts/test_reindex_selectivo_diagnostico.py
python3 scripts/test_reindex_propagacion_vecinos.py

# HDC Binding — colisiones y versionado
python3 scripts/test_hdc_binding_sintetico.py
python3 scripts/test_hdc_stress_versionado.py
```

---

### Test 9 — Auditoría Causal A/B Diferencial (Propagación Hebbiana & Abismo Léxico)

**Qué verifica:** Evaluación diferencial estricta A/B (1 a 1 sobre los 921 casos) para aislar el impacto causal del refuerzo Hebbiano:
- **Modo A (Baseline):** Sin propagación Hebbiana a primarios en BFS.
- **Modo B (Actual):** Con propagación Hebbiana a primarios en BFS.
- **Métricas:** Rescates a Top-5, regresiones, movimientos de ranking, auditoría de spreading activation y cálculo formal de `Graph-Candidates-Found` vs `Graph-Rescue@5`.

```bash
# Ejecutar auditoría causal A/B sobre snapshot congelado:
python3 scripts/auditoria_causal_hebbiano.py
```

**Salida generada:** `scripts/auditoria_causal_report.json` (reporte estructurado de deltas).

---

### Test 10 — Ablación de Mecanismos Neuro-Narrativos

**Qué verifica:** La contribución real (en Recall@5) de cada mecanismo que tiene naming "neuro-narrativo" — GABA, PPMI+SVD, Re-ranking Jaccard y DMN. Responde directamente la pregunta: *"¿Estos mecanismos en verdad aportan, o son solo marketing?"*

Cada configuración desactiva un mecanismo vía variable de entorno y corre la suite completa de 921 casos de prueba:

```bash
# Reconstruir el snapshot determinista desde fuentes (auto-valida que la DB tenga datos; si no existe o está vacía, la genera en <5s)
python3 scripts/generar_snapshot.py

# Medición empírica de frecuencia de activación GABA (auto-verifica contenido DB antes de medir)
python3 scripts/medir_gaba_activacion.py

# Ablación completa automática (5 configs × 921 casos ≈ 45-50 minutos)
python3 scripts/ablacion_mecanismos.py

# Ablación manual por mecanismo individual:

# 1. Sin GABA (inhibición lateral OFF)
BIORAG_GABA_ACTIVO=0 python3 scripts/evaluar_qa.py

# 2. Sin Re-ranking Jaccard léxico
BIORAG_RERANKING_JACCARD_ENABLED=0 python3 scripts/evaluar_qa.py

# 3. Sin PPMI+SVD (señal vectorial apagada)
BIORAG_PPMI_WEIGHT=0.0 python3 scripts/evaluar_qa.py

# 4. Sin Retrofitting de Grafo Hebbiano (solo PPMI puro)
python3 scripts/ppmi_svd_retro.py --eval --no-retrofit

# 5. Sin DMN (ideación en reposo desactivada)
BIORAG_DMN_IDLE_SECONDS=999999 python3 scripts/evaluar_qa.py

# 6. Sin la guardia de orden monotónico (v30.1) — solo para reproducir el bug
BIORAG_ORDEN_MONOTONICO=0 python3 scripts/evaluar_qa.py
```

**Gate de regresión de la suite QA (v30.1):** `scripts/evaluar_qa.py` escribe
`scripts/qa_metrics.json` (cifras machine-readable, listas para diff/CI) y termina en
`exit 1` si la corrida queda por debajo de la baseline oficial. Es lo que faltaba: hasta
v30.0 el evaluador siempre salía en 0 y, con `set -e` en `run_qa_suite.sh`, la suite
imprimía "FINALIZADA CON ÉXITO" aunque el Recall@5 global hubiera caído de 97.39 % a
95.23 % (+19 fallos), que es exactamente lo que pasó el 2026-09-02.

```bash
# Umbrales por defecto = baseline oficial 2026-08-26 (Recall@5 97.39 %, 23 fallos, 0 % FP)
./scripts/run_qa_suite.sh

# Corrida exploratoria (ablación, experimento): apagar el gate
BIORAG_QA_GATE=0 ./scripts/run_qa_suite.sh

# Relajar umbrales puntualmente
BIORAG_QA_MIN_RECALL5=95.0 BIORAG_QA_MAX_FALLOS=42 ./scripts/run_qa_suite.sh

# Fijar una corrida buena como nueva baseline de comparación por categoría
cp scripts/qa_metrics.json scripts/qa_metrics_baseline.json
```

| Variable | Propósito | Default |
|---|---|---|
| `BIORAG_QA_GATE` | Apagar/encender el gate de regresión | `1` |
| `BIORAG_QA_MIN_RECALL5` | Recall@5 global mínimo (%) | `97.0` |
| `BIORAG_QA_MAX_FALLOS` | Máximo de fallos de recuperación | `23` |
| `BIORAG_QA_MAX_FP_RATE` | Máximo % de FP sobre negativos válidos | `0.0` |
| `BIORAG_QA_MAX_REGRESION_PP` | Caída máxima por categoría vs. baseline (pp) | `2.0` |
| `BIORAG_QA_BASELINE` | Archivo de baseline en `scripts/` | `qa_metrics_baseline.json` |
| `BIORAG_QA_METRICS` | Salida de métricas JSON | `scripts/qa_metrics.json` |
| `BIORAG_QA_RESOLVER_ETIQUETAS` | Resolver etiquetas oro obsoletas contra la DB evaluada | `1` |
| `BIORAG_QA_ETIQUETA_DIFUSA` | Ratio mínimo de la resolución difusa de etiquetas | `0.94` |
| `BIORAG_QA_ETIQUETA_MARGEN` | Margen mínimo sobre el segundo candidato | `0.02` |
| `BIORAG_QA_NEURONA_TOL_CASOS` | Casos en 1er lugar que la neurona puede perder por categoría (solo si actuó; además R@5 idéntico y total en 1er lugar sin bajar) | `1` |
| `BIORAG_QA_DB_VIVA` | DB viva cuya neurona se lee (solo lectura) para el aviso de la QA | `~/.biorag/memory_biorag.db` |
| `BIORAG_QA_ORIGEN` | Base original que se mide (lo pone `run_qa_suite.sh`, porque la QA solo ve la copia) | `BIORAG_PATH` |
| `BIORAG_ORDEN_MONOTONICO` | Re-sort final de `buscar_por_frase` por score | `1` |

**Implementación real de cada mecanismo:**

| Mecanismo | Nombre Técnico Real | Implementación | Variable de Ablación |
|---|---|---|---|
| **GABA** | Inhibición Lateral de Atractor (Edelman 1987) | Si top-1 score ≥ 0.80, atenúa competidores con score < top_score×0.70 por factor ×0.60 | `BIORAG_GABA_ACTIVO=0` |
| **Retrofitting Hebbiano** | Graph-Constrained Vector Retrofitting (Faruqui 2015) | Promedia vectores PPMI con vecinos de sinapsis `sinonimo_explicito` — λ=0.2, 5 iters | `--no-retrofit` en ppmi_svd_retro.py |
| **PPMI+SVD** | Pointwise Mutual Information + Truncated SVD 100 dims | Coseno entre vector IDF-weighted de query y vectores espectrales de nodos (señal #13) | `BIORAG_PPMI_WEIGHT=0.0` |
| **Re-ranking Jaccard** | Léxico Rescue (Jaccard léxico de tokens sobre head del ranking) | `score + 0.25 × (jaccard/max_j)` sobre top-20, con protect-r0 | `BIORAG_RERANKING_JACCARD_ENABLED=0` |
| **LTP/LTD Modulado ACT-R** | Base-Level Activation & Power Law (Anderson & Lebiere 1998) | $B_i = \ln(\sum t_k^{-0.5})$ en `nodo_accesos_historial` (máx 10); modula decaimiento LTD en sueño $\text{decay} = 0.05 \cdot e^{-0.5 B_i}$ | `BIORAG_NO_LOG=1` / DB |
| **Concept Hubs Semánticos** | Categorización Prototípica y 5 Ángulos (Rosch 1975, Collins 1969) | Puentes ontológicos deterministas pre-FTS5 (`sinonimo`, `problema`, `solucion`, `situacion`, `ingenuo`) para abismo léxico y cruce ES/EN | Tablas `concept_hubs` / `concept_hub_bridges` |
| **Efecto Fan ACT-R** | Fan Effect Attentional Modulation (Anderson 1974) | Ponderación asociativa multi-salto dividida entre el abanico de conectividad saliente ($W_j/\text{fan}_j$) en `_evocacion_por_cadena()` | Nativo en BFS sináptico |
| **Calibración Conforme** | Split Conformal Prediction & Platt Scaling (Vovk 2005, Platt 1999) | Umbral de corte no paramétrico calculado con garantía estadística finita $1-\alpha$ sobre controles negativos y sigmoide | Tabla `calibracion_estado` |
| **Saturación Dinámica BM25** | Dynamic BM25 Normalization (Robertson & Zaragoza 2009) | Función monótona de saturación $S(x) = \frac{x}{x+k}$ para consultas singleton en `_calcular_score_hibrido()` | Nativo en scoring híbrido |
| **DMN** | Default Mode Network (spindles replay en reposo) | Daemon thread que genera insights cruzando nodos distantes cuando el agente lleva ≥5 min inactivo | `BIORAG_DMN_IDLE_SECONDS=999999` |

> **Nota sobre LTP/LTD y Activación ACT-R:** La suite QA de 921 casos corre con `ignore_peso_sinaptico=True` por diseño metodológico de campo nivelado. La activación base ACT-R ($B_i$) y la modulación de decaimiento biológico pasivo operan en el ciclo de consolidación de sueño y en la interacción continua en vivo.

**Resultados Empíricos del Estudio de Ablación (921 casos QA, snapshot congelado):**

| Escenario de Ablación | GLOBAL R@5 | `por_tema` R@5 | `sinonimo` R@5 | Frecuencia de Activación / Comportamiento |
|---|---|---|---|---|
| **v32.0 Consolidado (Actual)** | **99.31%** | **92.31%** | **100.00%** | **Récord histórico oficial: solo 6 fallos en 875 consultas (0.0% FP)** |
| **Baseline histórico v26 (todos ON)** | 95.57% | 84.62% | 70.49% | Punto de referencia calibrado original |
| **Sin GABA (inhibición lateral OFF)** | 95.57% (0.0pp) | 84.62% (0.0pp) | 70.49% (0.0pp) | **Se activa en el 68.2% de las búsquedas** (601/881 casos con top-1 ≥ 0.80). Atenúa competidores (×0.60) en 62.9% de las queries (554/881) sin alterar la membresía Top-5 en Recall@5. |
| **Sin Re-ranking Jaccard** | **94.67% (-0.90pp)** | **67.69% (-16.93pp)** | 72.13% (+1.64pp) | **Aporte crítico (+16.93pp por_tema):** Mecanismo principal que rescata candidatos hundidos por ruido semántico. |
| **Sin PPMI+SVD (weight=0.0)** | 95.46% (-0.11pp) | 84.62% (0.0pp) | 70.49% (0.0pp) | Aporte vectorial espectral fino en el score de desempate global. |
| **Sin DMN (idle=999999s)** | 95.57% (0.0pp) | 84.62% (0.0pp) | 70.49% (0.0pp) | Daemon asíncrono de reposo (no participa en la ruta caliente de consulta). |

> **Análisis Objetivo de Ablación:** 
> 1. **Re-ranking Jaccard:** Es la señal con mayor impacto medible en el benchmark (**+16.93pp en `por_tema`** y **+0.90pp global**), demostrando que el re-sorting de tokens sobre el *head* rescata ítems que las señales complejas hunden.
> 2. **GABA (Inhibición Lateral):** Se activa en el **68.2% de las consultas de búsqueda** (601/881 casos donde el top-1 es un atractor fuerte con score ≥ 0.80), aplicando atenuación efectiva a los competidores secundarios en el **62.9% de los casos** (554/881). Dado que atenúa pero no elimina a los ítems 2–5, la composición del conjunto Top-5 se mantiene intacta, registrando 0.0pp de impacto en Recall@5. Su beneficio se manifiesta en la dominancia del Top-1 para prompts posteriores.
> 3. **DMN y PPMI+SVD:** DMN es un proceso asíncrono de trasfondo (ideación y consolidación fuera del path de consulta), mientras que PPMI+SVD aporta un refinamiento espectral sutil (-0.11pp al desactivarse) en el desempate semántico.

> [!IMPORTANT]
> **Aclaración Metodológica para Evaluadores:**
> * **¿Por qué la tasa de activación GABA es 68.2% en el snapshot determinista?**  
>   En la reconstrucción determinista desde cero (`generar_snapshot.py`), el pipeline de ingesta pública (`percibir_corto_plazo` + `consolidar_concepto`) asegura que todos los 487 conceptos literales se ingresen con estado activo y peso sináptico calibrado, activando GABA en el 100% de los casos literales (487/487). Esto eleva la frecuencia global del 60.3% inicial al **68.2% (601/881 consultas)**.
> * **¿Por qué GABA da 0.0pp en Recall@5 pese a activarse en el 68.2% de las búsquedas?**  
>   En el benchmark Cranfield (*known-item search*), Recall@5 mide únicamente la presencia del concepto esperado dentro de los 5 primeros puestos. Cuando el Top-1 alcanza un score ≥ 0.80, GABA atenúa los scores de las posiciones 2 a 5 por un factor de ×0.60. Esta reducción de puntuación suprime la interferencia secundaria pero no altera el orden de presencia del Top-5, resultando en 0.0pp de variación en el benchmark sintético. Su función estructural es concentrar la dominancia en el Top-1 para evitar distracción contextual en el prompt del LLM.
> * **¿Por qué la DMN da 0.0pp en la búsqueda directa?**  
>   La Red por Defecto (DMN) opera como un proceso asíncrono nocturno o de reposo (ideación y mantenimiento de sinapsis en segundo plano). No participa en la ruta caliente (*hot path*) de una consulta directa, por lo que su desactivación no afecta la recuperación inmediata.




---

### Tabla Resumen de la Suite Completa

| Test | Script | Casos | Resultado esperado | Tiempo aprox. |
|---|---|---|---|---|
| Suite biológica | `test_memory.py` | 112 tests | 112/112 ✔ | ~30s |
| QA Cranfield | `scripts/evaluar_qa.py` | 921 casos | R@5 95.6% global | ~9 min |
| PPMI 3 gates | `scripts/ppmi_svd_retro.py --eval` | 35 casos | por_tema gate ✔ | ~10s |
| Adversariales | `scripts/fuzz_qa.py` | 33 casos | 33/33 ✔ | ~15s |
| Concurrencia | `scripts/concurrencia_qa.py` | 60 ops | 0 colisiones ✔ | ~5s |
| Escala | `scripts/escala_qa.py` | 4 volúmenes | O(log N) BM25 ✔ | ~3 min |
| Ablation Jaccard | `scripts/experimento_faseB_holdout.py` | 921 casos | +13.85pp por_tema ✔ | ~2 min |
| SDM QBE | `tests/test_sdm_query_by_example.py` | unitario | todos ✔ | ~5s |
| **Ablación mecanismos** | **`scripts/ablacion_mecanismos.py`** | **921 × 5 configs** | **Tabla de contribución** | **~50 min** |
| **Medición GABA** | **`scripts/medir_gaba_activacion.py`** | **881 búsquedas** | **68.2% activados (JSON)** | **~30s** |

> **Determinismo verificado:** 4 corridas consecutivas idénticas → misma tabla. `random.seed(42)` en generación de casos QA.

---



## 🏗️ Arquitectura del Motor — 13 Señales + PPMI+SVD (núcleo, vigente desde v26.1)

La versión v26.1 integra un motor vectorial espectral (PPMI+SVD de 100 dimensiones + Retrofitting de Grafo Hebbiano) sobre el pipeline de 12 señales que existía en v25.x. El siguiente diagrama refleja el núcleo de ranking en producción (v26.1 en adelante):

```mermaid
graph TD
    A["Consulta del Usuario"] --> B["Tokenización + Stemming Bilingüe ES/EN"]
    B --> C["Ventana de Atención — Context Window"]
    B --> D["Pipeline Híbrido — 13 Señales"]

    subgraph Engine_v261 ["BioRAG — Motor Híbrido PPMI+SVD+Retrofit"]
        D --> D1["1. BM25 / FTS5 · w=0.25"]
        D --> D2["2. Dimensiones Semánticas · w=0.14"]
        D --> D3["3. PPMI+SVD Coseno · w=0.15"]
        D --> D4["4. IDF-Synonym Specificity · dinámico"]
        D --> D5["5. Concepto Match · w=0.08"]
        D --> D6["6. Sinónimos Ratio · w=0.08"]
        D --> D7["7. LTP/LTD Sináptico · w=0.10"]
        D --> D8["8. SLS Inferencia Transitiva · w=0.10"]
        D --> D9["9. WordNet Grupos Léxicos · w=0.10"]
        D --> D10["10. Score Temático · w=0.08"]
        D --> D11["11. JSD Distribucional · w=0.04"]
        D --> D12["12. Predicados SRL · w=0.20"]
        D --> D13["13. Temporal / Recencia · w=0.02"]
    end

    D1 & D2 & D3 & D4 & D5 & D6 & D7 & D8 & D9 & D10 & D11 & D12 & D13 --> E["Score Híbrido Ponderado"]
    C --> |"Boost +0.05"| E
    E --> F["Inhibición Lateral GABA — atenúa ×0.60 si Top-1 ≥ 0.80"]
    F --> G["Re-ranking Jaccard Léxico — rescata candidatos hundidos"]
    G --> H["Retrofitting de Grafo Hebbiano — λ=0.2, 5 iters"]
    H --> I["Ranking Final — 14 capas en cascada"]
```

> **Nota histórica:** el diagrama de la arquitectura base de v19.0 (8 señales cognitivas originales)
> se preserva en la sección [Motor Cognitivo Biomimético Integrado — v19.0](#motor-cognitivo-biomimético-integrado--v190),
> ya que es el punto de partida de la evolución arquitectónica del sistema.
>
> **Sobre v28.0 (vigente):** el diagrama arriba describe el núcleo de ranking (Canal 1).
> v28.0 agrega por encima el **Canal 2** (asociaciones_enriquecidas del grafo sináptico real, sin tocar
> `score_hibrido`), el **QCR Gate** (puerta de cobertura de consulta, umbral de capa 0.60) y la señal
> **ADN Conceptual (v29, APAGADA por defecto)** — descritos en la sección
> [Canal 2 Integrado](#-canal-2-integrado-asociaciones-enriquecidas-del-grafo-sináptico-real-v281).

---

## Qué es BioRAG (y qué NO es)

BioRAG se ubica en la intersección de cuatro disciplinas científicas:

| Disciplina | Rol en BioRAG |
|---|---|
| **Information Retrieval** | Pipeline de cascade ranking de 13 capas con 12 señales de scoring híbrido (Learning-to-Rank manual) |
| **Knowledge Graphs** | Grafo de sinapsis tipadas y pesadas con plasticidad negativa, inferencia transitiva y auto-clustering |
| **Cognitive Architecture** | Ciclos de sueño, LTP/LTD, spreading activation, poda sináptica, inhibición lateral (ACT-R, Hebb, Marr) |
| **Symbolic NLP** | Expansión semántica sin embeddings: Levenshtein normalizado + WordNet bilingüe + traducción opcional |

**BioRAG NO es:**
- **No es un RAG con embeddings externos** — RAG (Retrieval-Augmented Generation) típico recupera chunks con embeddings preentrenados (OpenAI, sentence-transformers). BioRAG no usa embeddings de modelos externos: su espacio vectorial se **entrena localmente** sobre el corpus propio (PPMI+SVD, sin redes neuronales ni GPU).
- **No es una base de datos vectorial externa** — BioRAG **SÍ tiene motor vectorial propio** (PPMI+SVD de 100 dimensiones + SDM de 2048 bits + HDC). Lo que no usa son bases vectoriales comerciales/embeddings de caja negra (Pinecone, pgvector, FAISS, etc.). Sus vectores son entrenados, explicables y auditarles. Además de los vectores espectrales, los 13 ejes dimensionales forman un sparse embedding declarativo: la misma idea que un vector, pero con valores que un humano define, inspecciona y audita.
- **No es un LLM** — BioRAG no genera texto. Es el sistema de memoria que un LLM usa para recordar entre sesiones.
- **No es un prototipo académico** — Es un sistema de producción con 16 tests pytest + benchmark de 921 casos, ~20 MB RAM, latencia de 2.84ms.

---

## 🔬 Fundamentos Científicos

BioRAG no implementa una técnica aislada — sintetiza **treinta mecanismos científicos** de campos distintos (recuperación de información, neurociencia computacional, lingüística computacional, sistemas dinámicos y arquitecturas cognitivas) en un único motor cognitivo determinista. Cada uno de los siguientes componentes está implementado y verificable en el código fuente, no es aspiracional:

| Mecanismo | Fundamento científico | Dónde vive en el código | Para qué se usa |
|---|---|---|---|
| **PPMI / relación con Skip-gram (Shifted PPMI)** | Levy & Goldberg (2014); Mikolov et al. (2013) | `core/ppmi_vectorizer.py` | Relaciona Skip-gram with Negative Sampling con una factorización de PMI desplazada; BioRAG usa una variante PPMI+SVD local para construir representaciones vectoriales coocurrenciales, sin modelo denso preentrenado. |
| **LSA — Latent Semantic Analysis (Truncated SVD)** | Landauer & Dumais (1997); Deerwester et al. (1990) | `core/ppmi_vectorizer.py` | Reducción de dimensionalidad espectral (100 Dims) sobre la matriz de co-ocurrencia para capturar sinonimia limpia y relaciones semánticas latentes de 2º orden. |
| **Fusión híbrida multi-señal (13 señales)** | Diseño propio — combina BM25, Jaccard, PPMI coseno, JSD, predicados SRL y 8 señales más | `core/memory_store.py` — `_score_hibrido()` | Fusionar 13 señales ortogonales (léxica, vectorial, dimensional, sináptica, temporal) en un score único ponderado para cada resultado de búsqueda. |
| **HDC — Hyperdimensional Computing (VSA Binding)** | Kanerva (2009); Smolensky (1990) | `core/sdm.py` | Enlazar vectorialmente roles semánticos SRL (Sujeto-Acción-Objeto-Contexto) mediante operaciones ortogonales para búsquedas relacionales lógicas. |
| **Ley de Potencia de Práctica de ACT-R (Base-Level Activation)** | Anderson & Lebiere (1998); Newell & Rosenbloom (1981) | `core/memory_store.py` — `_calcular_base_level_actr()` y `ciclo_sueno_consolidacion()` | Modulación no lineal del decaimiento pasivo (LTD) en sueño según la recencia y frecuencia de acceso $B_i = \ln(\sum t_k^{-0.5})$ con búfer circular, inmunizando recuerdos activos. |
| **Concept Hubs Semánticos de 5 Ángulos** | Rosch (1975); Collins & Quillian (1969); Vygotsky (1934) | `core/concept_hub.py` + esquemas `concept_hubs` / `concept_hub_bridges` | Superar el abismo léxico y cruces semánticos bilingües (ES/EN) mediante puentes estructurados en 5 ángulos cognitivos ortogonales sin depender de modelos densos. |
| **Efecto Fan de ACT-R en Spreading Activation** | Anderson (1974); Anderson & Reder (1999) | `core/memory_store.py` — `_evocacion_por_cadena()` | Ponderación de la activación propagada dividida por el abanico de conectividad saliente ($W_j/\text{fan}_j$), evitando la saturación espuria por nodos hub y acelerando la exploración. |
| **Calibración Conforme Inductiva (Conformal Prediction & Platt Scaling)** | Vovk, Gammerman & Shafer (2005); Platt (1999); Angelopoulos & Bates (2021) | `core/calibracion.py` + `calibracion_estado` | Umbrales no paramétricos con garantía matemática de error finito ($1-\alpha$) para control estricto de falsos positivos (0.0% FP) y calibración probabilística en MCP. |
| **Curva del Olvido (Decaimiento Pasivo LTD)** | Ebbinghaus (1885) | `core/memory_store.py` — `ciclo_sueno_consolidacion()` | Aplicar la atenuación temporal pasiva sobre recuerdos no utilizados durante la consolidación de sueño. |
| **PMI (Pointwise Mutual Information)** | Church & Hanks (1990) | `core/pmi_semantico.py` | Medir qué tan asociados están dos conceptos por co-ocurrencia real en el corpus, y usar eso como señal para auto-vincular nodos nuevos al guardarlos. |
| **SDM — Sparse Distributed Memory (2048-bit)** | Kanerva (1988) | `core/sdm.py` | Recuperación asociativa por parecido, no por coincidencia exacta — encontrar un recuerdo aunque la consulta esté incompleta o levemente distinta. |
| **Retrofitting de grafo semántico** | Faruqui et al. (2015) | `core/sinapsis.py` | Ajustar el espacio vectorial PPMI+SVD usando la topología real del grafo de sinapsis, para que conceptos conectados queden más cerca entre sí. |
| **LTP/LTD (potenciación y depresión sináptica)** | Hebb (1949); Bliss & Lømo (1973) | `core/sinapsis.py` | Reforzar automáticamente los recuerdos que se reutilizan y debilitar los que no se tocan, para que la memoria "olvide" lo irrelevante con el tiempo. |
| **Consolidación de memoria (corto → largo plazo)** | Marr (1971) | `core/memory_store.py` — `ciclo_sueno_consolidacion()` | Decidir qué pasa de memoria de trabajo temporal a memoria permanente al cierre de una sesión ("fase de sueño"). |
| **Spreading activation multi-hop** | Anderson (1983) — ACT-R | `core/memory_store.py` — `_evocacion_por_cadena()` | Encontrar conceptos relacionados indirectamente, siguiendo la cadena del grafo desde una semilla, no solo coincidencias directas. |
| **Inhibición lateral GABA en tiempo real** | Edelman (1987) | `core/memory_store.py` — `buscar_por_frase()` | Cuando el resultado Top-1 domina (score ≥ 0.80), atenuar competidores secundarios (×0.60) si están muy por debajo del líder, reduciendo ruido sin vectores densos. |
| **Error de predicción de recompensa (dopamina/RPE)** | Schultz (1997) | `mcp_server.py` — `biorag_feedback()` | Que el propio agente le diga al sistema "esto sirvió / no sirvió" y el peso del recuerdo suba o baje en consecuencia — aprendizaje por refuerzo explícito. |
| **Marcador somático / valencia cortical** | Damasio (1994) | `core/memory_store.py` + `core/dmn_engine.py` | Marcar recuerdos como emocionalmente/estratégicamente importantes; los de alta valencia quedan inmunes al olvido pasivo y son ancla para ideación autónoma del DMN. |
| **Escalado sináptico homeostático** | Turrigiano (2008) | `core/memory_store.py` | Evitar que los pesos sinápticos se saturen todos en 1.0 — normaliza la corteza activa cuando el promedio supera 0.70, para que el sistema siga pudiendo aprender. |
| **Léxico generativo (eje "cualia")** | Pustejovsky (1995) | `core/memory_store.py` — dimensiones semánticas | Clasificar el significado profundo de un nodo según su naturaleza, composición, propósito u origen (estructura de cualia). |
| **Evidencialidad (eje "epistemia")** | Aikhenvald (2004) | `core/memory_store.py` — dimensiones semánticas | Etiquetar la fuente de verdad de cada recuerdo: ¿lo viví, lo verifiqué, lo inferí, me lo contaron, es hipótesis o quedó obsoleto? Evita que un rumor pese igual que un hecho comprobado. |
| **Efecto de autorreferencia (centralidad identitaria)** | Rogers, Kuiper & Kirker (1977) | `core/memory_store.py` — dimensiones semánticas | Priorizar recuerdos centrales a la identidad/rol del agente por sobre información externa impersonal, al momento de recuperar. |
| **Modalidad deóntica** | Palmer (2001) | `core/memory_store.py` — dimensiones semánticas | Distinguir reglas obligatorias, prohibiciones, permisos y capacidades — clave para que el agente no confunda una sugerencia con una norma. |
| **Clasificación léxica ontológica** | WordNet — Miller (1995) | `core/clasificador_wordnet.py` | Resolver búsquedas donde las palabras no coinciden literalmente pero significan lo mismo (ej. "decodificar jerga" ≈ "traducir lenguaje críptico"), sin embeddings. |
| **SRL — Semantic Role Labeling (Gramática de Casos)** | Fillmore (1968); Palmer et al. (2005) | `core/srl_extractor.py` + `core/memory_store.py` — `buscar_por_predicados()` | Extraer tripletas de predicados (Sujeto, Acción, Objeto, Contexto) de cada recuerdo para permitir búsquedas relacionales exactas por rol semántico (ej. `sujeto:Dennys`, `accion:crear`). |
| **DMN — Red por Defecto & Spindles Replay (Ideación Autónoma)** | Raichle et al. (2001); Buckner et al. (2008) | `core/dmn_engine.py` + `core/dmn_reflexion.py` | Ejecutar en segundo plano durante inactividad un recorrido de 2-3 saltos desde nodos ancla de alta valencia para sintetizar hipótesis e insights autónomos sin intervención del usuario. |
| **Separación de Patrones Hipocampal (Pattern Separation)** | Marr (1971); O'Reilly & McClelland (1994) | `core/inferencia_transitiva.py` | Validar inferencias transitivas de 2-3 saltos exigiendo convergencia dual (PMI + dimensión semántica) para evitar conexiones falsas por dimensiones genéricas compartidas ("problema hub"). |
| **Divergencia Jensen-Shannon (JSD)** | Lin (1991) | `core/memory_store.py` — `_score_hibrido()` (Señal #11) | Medir el solapamiento distribucional de vocabulario entre la consulta y el recuerdo en una escala simétrica acotada [0, 1], como señal de similitud complementaria al coseno. |
| **Label Propagation (Detección de Comunidades)** | Raghavan et al. (2007) | `core/auto_clustering.py` — `detectar_comunidades()` | Detectar automáticamente grupos de nodos densamente interconectados en el grafo de sinapsis y asignarles un nombre temático generado por frecuencia de tokens. |
| **Distancia de Levenshtein (tolerancia a errores tipográficos)** | Levenshtein (1966) | `core/fallback_simbolico.py` | Recuperar recuerdos aunque la consulta tenga errores ortográficos, variantes morfológicas o palabras parciales, calculando la distancia de edición mínima entre tokens. |

**Todo lo anterior corre en Python puro + SQLite, con cero dependencias de embeddings densos, GPU o APIs de LLM en el camino de recuperación.** El objetivo no es competir con la escala de un modelo preentrenado — es demostrar que memoria persistente, auditable y explicable, con fundamento en literatura de neurociencia cognitiva e IR clásico, es posible sin ellas.

> *Nota de honestidad intelectual: ninguna de estas técnicas individuales es una invención de este proyecto — son bien conocidas en sus respectivos campos, algunas con más de 70 años. La contribución de BioRAG es la síntesis: hacerlas coexistir en un solo sistema cerrado, determinista y funcional, algo que no encontramos replicado en ningún otro proyecto open-source de memoria para agentes de IA.*

---

## Auditoría Técnica Completa — Módulos del Core (v26.1)

### Escala Real del Código

| Archivo | Bytes | Rol |
|---|---|---|
| `core/memory_store.py` | 286,079 | Motor cognitivo — 13 señales, 14 capas, ciclo de sueño, LTP/LTD, QCR Gate |
| `mcp_server.py` | 191,729 | Interfaz MCP — 33 herramientas expuestas al IDE |
| `core/dmn_reflexion.py` | 94,285 | Red por Defecto extendida + La Hormiguita (evaluación con Gemini) |
| `core/sinapsis.py` | 22,976 | Grafo: auto-linking, LTP/LTD, decay sináptico |
| `core/similitud_conceptual.py` | 19,920 | Jaccard vecinos + contenido, score 60/40 |
| `core/pmi_semantico.py` | 12,829 | PMI/NPMI + LRU cache (v26.1) |
| `core/stemmer_es.py` | 13,718 | Stemmer bilingüe ES/EN ultraligero |
| `core/ppmi_vectorizer.py` | 13,718 | Motor PPMI+SVD+Retrofitting (v26.0) — DIM=100, λ=0.2 |
| `core/inferencia_transitiva.py` | 13,448 | SLS: CTEs recursivas + filtro dual PMI/Dimensión |
| `core/sdm.py` | 21,005 | SDM 2048-bit + HDC Binding (Kanerva 1988) |
| `core/fallback_simbolico.py` | 14,612 | Fallback simbólico: Levenshtein + WordNet bilingüe |
| `core/auto_clustering.py` | 10,532 | Label Propagation — comunidades automáticas del grafo |
| `core/dmn_engine.py` | 11,534 | DMN daemon thread — ideación en reposo (v21.0) |
| `core/srl_extractor.py` | 4,194 | SRL: Sujeto-Acción-Objeto-Contexto |
| `graph_maintenance_daemon.py` | 17,383 | La Hormiguita — daemon de mantenimiento del grafo |
| `middleware/auto_guardado.py` | 2,174 | Buffer de sesión + autoguardado heurístico |

---

### 🛡️ Patrón de Gobierno de IA con "Default Deny" (`core/dmn_reflexion.py` — La Hormiguita)

* **¿Por qué se creó? (El Por qué):** Permitir que un LLM (ej. Gemini) escriba, modifique o borre directamente registros en la base de datos de memoria permanente es un riesgo crítico de seguridad. Las alucinaciones, respuestas fuera de esquema o JSONs truncados pueden corromper el grafo de sinapsis o destruir recuerdos valiosos.
* **¿Para qué sirve? (El Para qué):** Sirve para aprovechar el juicio analítico avanzado de un LLM en tareas de mantenimiento del grafo de memoria (sanación y poda de sinapsis obsoletas) de forma 100% segura, protegiendo la base de datos contra corrupción o pérdidas de información accidental.
* **Propósito en Producción (El Propósito):** Garantizar la **integridad absoluta del sistema de memoria** mediante una arquitectura de gobierno **Zero-Trust**:

1. **Gemini como mero asesor (Proposal-Only):** El LLM nunca ejecuta sentencias SQL ni muta la base de datos directamente. Solo recibe un payload estructurado de candidatos pre-filtrados y emite un veredicto en JSON.
2. **Pre-filtrado Determinista:** Antes de gastar tokens llamando a la API, el motor Python (`_pre_filtrar_conexiones`) evalúa >1,000 candidaturas mediante distancia de Hamming en SDM y score de co-ocurrencia hebbiana, reduciéndolas a ~60 candidatos dudosos que realmente requieren juicio experto.
3. **Default Deny / Zero-Trust Safety:**
   - Si la API del LLM falla, expira por timeout, o el JSON retornado contiene errores de sintaxis, el sistema aplica **Default Deny**: aborta con `return False` y **0 mutaciones en la DB**.
   - Si el veredicto es válido, no se aplica ciegamente: pasa por un evaluador estricto (`_aplicar_veredicto_nodo`) que exige umbrales de confianza diferenciados: `UMBRAL_CONFIANZA_ACEPTAR` (para adiciones) y `UMBRAL_CONFIANZA_ELIMINAR` (para podas).
4. **Cuarentena Reversible (`sinapsis_cuarentena`):** Las conexiones podadas no se destruyen inmediatamente. Se transfieren a la tabla relacional `sinapsis_cuarentena`, registrando el motivo, confianza, timestamp y estado previo. Esto permite auditoría forense y rollback completo en cualquier momento vía `_restaurar_cuarentena()`.

---

### 🔬 Memoria Dispersa Binaria de 2048 Bits (`core/sdm.py` — Kanerva 1988 + HDC)

* **¿Por qué se creó? (El Por qué):** Los embeddings densos tradicionales (ej. 1536 dimensiones de 32 bits) consumen 6,144 bytes por nodo, requieren GPUs o librerías pesadas como PyTorch/FAISS, y mezclan toda la información en un espacio vectorial indivisible donde es imposible saber qué componente representa texto, categoría o topología de grafo.
* **¿Para qué sirve? (El Para qué):** Sirve para ejecutar búsquedas de similitud conceptual hiperdimensional en microsegundos (<1.5 ms en 800+ nodos) utilizando CPU pura en cualquier dispositivo (sin GPUs ni dependencias externas), discriminando con precisión quirúrgica entre coincidencias de texto superficiales y relaciones Hebbianas profundas.
* **Propósito en Producción (El Propósito):** Proveer un **hiperespacio binario ultra-eficiente de 2048 bits (256 bytes por nodo)** que combina semántica hebbiana, texto y topología con rendimiento en CPU pura (<1.5 ms en 800+ nodos).

**Particionado Estructurado del Vector SDM (2048 bits = 256 bytes):**
A diferencia de un hash disperso uniforme (que mezcla tokens al azar), el vector de 2048 bits en BioRAG v2.0 tiene un **layout de memoria explícito por capa de información**:

| Rango de Bits | % Vector | Segmento | Propósito y Codificación |
|---|---|---|---|
| `bits 0..511` | 25.0% | **Tokens de Contenido** | Ventanas hash-mapped de 4 bits por token extraído del contenido. |
| `bits 512..767` | 12.5% | **Tokens de Concepto** | Ventana de 4 bits por token del identificador principal del nodo. |
| `bits 768..1791` | **50.0%** | **Dimensiones Hebbianas** | Clusters Hebbianos + dimensiones cualia/epistemia (8–16 bits por dimensión, ponderadas por IDF). Captura la semántica profunda. |
| `bits 1792..1919` | 6.25% | **Categoría Estructurada** | Ventana determinista de 8 bits correspondiente al catálogo de categorías del cerebro. |
| `bits 1920..2047` | 6.25% | **Vecindario Sináptico** | Ventana de 4 bits por concepto vecino interconectado en el grafo. |

**Jaccard Ponderado por Capa Semántica:**
Al calcular la similitud en el hiperespacio entre dos vectores binarios de 2048 bits, los bits no pesan lo mismo:
```python
PESO_TOKEN = 1.0        # Solapamiento léxico básico
PESO_CATEGORIA = 1.5    # Afinidad estructural
PESO_VECINO = 1.2       # Afinidad topológica en el grafo
PESO_DIMENSION = 2.5    # Semántica Hebbiana profunda (pesa 2.5× para guiar el retrieval)
```

**Rendimiento:** Al operar con representaciones binarias compactas, la comparación de distancias sobre 800+ nodos utiliza `int.bit_count()` nativo de 64 bits en Python, consumiendo solo **256 bytes por nodo** (vs. 6,144 bytes de un embedding denso float32 de 1536 dimensiones), sin requerir FAISS ni PyTorch.

---

## Clasificación Simbólica WordNet — v15.0

Para la versión v15.0 de BioRAG, diseñamos e implementamos una extensión ontológica basada en **WordNet** que proporciona similitud conceptual discreta y determinista, 100% offline y sin depender de bases de datos vectoriales ni de modelos de embeddings pesados.

### ¿Por qué esta técnica?

* **Superación de la limitación léxica**: En sistemas de búsqueda basados puramente en texto, buscar `"decodificar jerga"` no arroja resultados para un nodo guardado como `"traducir lenguaje críptico"`. WordNet resuelve esto asociando ambas acciones al mismo grupo léxico ontológico (`verb.communication`).
* **Eficiencia extrema y 0 GPU**: Las bases de datos vectoriales tradicionales requieren cientos de megabytes de RAM, GPU para inferencia rápida, y dependencias pesadas como PyTorch o `sentence-transformers`. BioRAG mantiene su huella en ~20 MB de RAM y corre con latencia de ~2.8 ms en cualquier CPU.
* **Autonomía y aislamiento local**: WordNet se busca primero en el directorio del usuario (`~/.biorag/nltk_data`, configurable con `BIORAG_NLTK_DATA`) para que un paquete instalado en un `site-packages` de solo lectura pueda funcionar. Se conserva `MemoryBioRAG_Data/nltk_data` como ruta legacy. Una vez descargado, el corpus se consulta localmente.

### Arquitectura de Base de Datos y Cascada

Para estructurar esta similitud simbólica sin saturar la tabla principal `largo_plazo`, creamos dos tablas relacionales especializadas con restricciones de integridad referencial rígidas:

1. **`grupos_semanticos`**: Catálogo estático que indexa los 45 grupos lexicográficos oficiales de WordNet (lexnames), tales como `noun.person`, `verb.cognition`, `noun.act`, etc.
2. **`nodo_grupos_semanticos`**: Tabla puente relacional que conecta cada concepto de largo plazo con uno o varios grupos semánticos correspondientes a sus palabras y sinónimos.
   * Cuenta con claves foráneas hacia `grupos_semanticos(id)` y `largo_plazo(concepto)`.
   * **`ON DELETE CASCADE`**: Para garantizar una higiene absoluta del grafo, configuramos el borrado en cascada en la clave foránea hacia la tabla `largo_plazo`. Si un concepto es eliminado de la memoria a largo plazo (por sanación o limpieza activa), sus registros de grupos semánticos asociados se eliminan de forma atómica y transparente, evitando la creación de registros huérfanos.

### Cómo funciona el Algoritmo en Búsqueda y Escritura

* **En Escritura (Write-Time)**: Al consolidar un concepto (ciclo de sueño), el sistema tokeniza el contenido y los sinónimos del nodo, consulta el WordNet local en milisegundos y asocia el concepto a las categorías semánticas encontradas en la tabla puente.
* **En Lectura (Read-Time)**: Cuando el usuario realiza una búsqueda:
  1. Se extraen y tokenizan las palabras clave de la consulta.
  2. Se obtienen sus lexnames desde WordNet en caliente.
  3. Se calcula la intersección de grupos semánticos usando un coseno binario o coeficiente de Jaccard (`grupo_score`).
  4. Se inyecta este score como la **9ª señal de relevancia** con un peso del 10% en la fórmula final de ordenamiento híbrido, dando un boost semántico a conceptos relacionados aunque no compartan caracteres exactos.

---

## Comprensión Semántica Profunda — v16.0

Para la versión v16.0 de BioRAG, incorporamos tres pilares fundamentales que dotan al sistema de una verdadera comprensión semántica a nivel relacional, lógico y estructural sin sacrificar el paradigma determinista y discreto (cero dependencias de GPU o modelos vectoriales pesados):

### 1. Etiquetado de Roles Semánticos (Semantic Role Labeling - SRL)
* **De tokens a relaciones**: En lugar de indexar palabras sueltas e independientes, SRL asocia los conceptos a estructuras semánticas de rol: **Sujeto, Acción, Objeto y Contexto** (ej: `"Dennys desarrolla BioRAG en la oficina"`; Sujeto: Dennys, Acción: desarrollar, Objeto: BioRAG, Contexto: oficina).
* **Búsquedas Estructuradas**: El parámetro `buscar_por_rol` permite realizar consultas relacionales específicas (ej: `"sujeto:Dennys,accion:desarrollar"`), reduciendo a cero el ruido de co-ocurrencia léxica accidental.

### 2. Inferencia y Transitividad en Grafos (Fuzzy Reasoning)
* **Sinapsis Latentes**: Permite al sistema deducir relaciones indirectas implícitas en el grafo de conocimiento. Si el nodo A está conectado a B y B está conectado a C, el motor infiere de manera lógica que A tiene una conexión latente con C.
* **Atenuación con Poda Temprana**: El peso de las sinapsis latentes decae proporcionalmente a la distancia (saltos) usando la fórmula:
  $$\text{peso\_latente} = \prod (\text{pesos\_camino}) \times \text{FACTOR\_DECAY}^{\text{saltos}}$$
  con $\text{FACTOR\_DECAY} = 0.7$ y un cap de 3 saltos. Implementado mediante CTEs recursivas nativas de SQLite para máxima eficiencia y prevención de bucles infinitos.

### 3. Autogeneración de Dimensiones Emergentes (Auto-Clustering)
* **Label Propagation Algorithm (LPA)**: El motor analiza el grafo de sinapsis durante el ciclo de sueño y agrupa de manera autónoma los conceptos en comunidades densas (cliques de tamaño $\ge 5$ y densidad interna $\ge 0.3$).
* **Dimensiones Temáticas Dinámicas**: Cada comunidad detectada genera una dimensión emergente (`auto_TOKEN1_TOKEN2_TOKEN3`) nombrada mediante los tokens más frecuentes de sus contenidos (excluyendo stopwords). Los nodos correspondientes se asocian de forma automática a este nuevo eje dimensional, permitiendo búsquedas dimensionales ponderadas por confianza.

---

## Motor Cognitivo Biomimético Integrado — v19.0

Para la versión **v19.0 de BioRAG**, revolucionamos el paradigma de recuperación conceptual sin embeddings mediante una **Arquitectura Cognitiva Biomimética Integrada** de 5 fases. Esta versión resuelve definitivamente el dilema de la similitud asociativa y la inferencia transitiva ruidosa, logrando un ordenamiento híbrido guiado por 8 señales cognitivas ortogonales y la implementación de memoria dispersa distribuida (SDM - Sparse Distributed Memory).

```mermaid
graph TD
    A[Consulta del Usuario] --> B[Tokenización y Stemming Bilingüe ES/EN]
    B --> C[Ventana de Atención / Context Window]
    B --> D[Pipeline Híbrido de 8 Señales Cognitivas]
    
    subgraph Engine_v19 [BioRAG v19.0 Core Engine]
        D --> D1[1. BM25 / FTS5 Match]
        D --> D2[2. Similitud Topológica Jaccard]
        D --> D3[3. PMI / NPMI Semántico Automático]
        D --> D4[4. SLS: Inferencia Transitiva Filtrada]
        D --> D5[5. Overlap de Dimensiones Semánticas]
        D --> D6[6. SDM: Distancia Hamming 1024-bit]
        D --> D7[7. Fuerza LTP/LTD de Sinapsis]
        D --> D8[8. Bonus de Atención por Contexto]
    end
    
    D1 & D2 & D3 & D4 & D5 & D6 & D7 & D8 --> E[Score Híbrido Ponderado]
    C -->|Boost +0.05| E
    E --> F[Ranking de Nodos Final]
```

### Arquitectura de las 5 Fases de v19.0

#### Fase 1: PMI / NPMI Semántico Automático (Pointwise Mutual Information)
* **Objetivo y Aporte**: Medir la verdadera fuerza asociativa entre pares de palabras en el corpus real del usuario, diferenciando co-ocurrencias estadísticas reales de meras coincidencias léxicas casuales.
* **Fundamento Matemático**: Basado en Church & Hanks (1990), calcula la probabilidad conjunta $P(x,y)$ frente a las probabilidades independientes $P(x)$ y $P(y)$:
  $$\text{PMI}(x, y) = \log_2 \frac{P(x, y)}{P(x) P(y)}$$
  $$\text{NPMI}(x, y) = \frac{\text{PMI}(x, y)}{-\log_2 P(x, y)} \quad \in [-1, +1]$$
* **Implementación**: `core/pmi_semantico.py` construye una matriz de co-ocurrencia sobre los nodos activos. Mantiene un caché dinámico en RAM que se recalcula automáticamente cuando el corpus crece $>10\%$. En las pruebas de producción con 534 nodos, procesó y evaluó **8,832 pares semánticos en solo 1,007ms**.

#### Fase 2: Stemmer Bilingüe Español/Inglés Integrado
* **Objetivo y Aporte**: Proporcionar una pasarela morfológica discreta y ultraligera que unifique variantes gramaticales y términos técnicos en inglés y español sin requerir librerías pesadas como Spacy o NLTK completas.
* **Implementación**: `core/stemmer_es.py` aplica sufijos morfológicos adaptativos para español e inglés, reduciendo variantes léxicas a su raíz común (`"configuración"` $\rightarrow$ `configur`, `"configuration"` $\rightarrow$ `configur`). Esto permite que consultas formuladas en inglés o con variaciones verbales/nominales conecten de manera exacta con nodos almacenados.

#### Fase 3: SLS (Sinapsis Latentes Semánticas con Filtro Involutivo)
* **Objetivo y Aporte**: Eliminar el ~50% de "ruido de grafo" o falsos enlaces transitivos presentes en las versiones anteriores (v16-v18) al calcular sinapsis indirectas ($A \rightarrow B \rightarrow C$).
* **Filtro Involutivo Doble**: Antes de persistir una sinapsis latente en la tabla `sinapsis_latentes`, la relación debe satisfacer al menos uno de dos criterios estrictos:
  1. **Coincidencia Dimensional**: El nodo origen y destino comparten al menos un eje en `largo_plazo_dimensiones`.
  2. **Asociación PMI Relevante**: El score $\text{NPMI}(A, C) \ge 0.02$.
* **Ponderación Dinámica**: Las latentes que superan el filtro reciben una bonificación proporcional a su afinidad semántica:
  $$\text{peso\_final} = \min\left(1.0, \text{peso\_max} \times (1.0 + \text{pmi\_boost} + \text{dim\_boost})\right)$$
* **Impacto**: Redujo de 18,988 latentes ruidosas a **17,062 sinapsis latentes puras y validadas semánticamente**, eliminando alucinaciones en el razonamiento asociativo.

#### Fase 4: SDM (Sparse Distributed Memory — Kanerva 1988)
* **Objetivo y Aporte**: Permitir la búsqueda asociativa por contenido sin embeddings vectoriales ni modelos neuronales.
* **Implementación**: `core/sdm.py` codifica cada nodo de la memoria a un **vector disperso binario de 1024 bits**, proyectando mediante funciones de hash deterministas:
  - 500 bits: Tokens de concepto y contenido.
  - 300 bits: Sinónimos y roles semánticos.
  - 100 bits: Categoría del nodo.
  - 124 bits: Vecinos y dimensiones semánticas.
* **Almacenamiento y Recuperación**: Los vectores se persisten en SQLite en la tabla `nodos_sdm`. La búsqueda por similitud asociativa evalúa la **distancia Hamming** entre el vector de la consulta y los nodos almacenados utilizando la instrucción `int.bit_count()`. En las pruebas en vivo, indexó los 534 nodos en milisegundos y recuperó nodos por coincidencia estructural con una distancia de tan solo **14 bits de diferencia (98.63% de similitud)**.

#### Fase 5: Context Window de Atención Cognitiva (Short-Term Working Memory)
* **Objetivo y Aporte**: Implementar un búfer de memoria de trabajo a corto plazo que simula el foco de atención humana, dando prioridad a conceptos accedidos o discutidos recientemente en la sesión.
* **Implementación**: En `core/memory_store.py`, un `deque(maxlen=10)` registra los últimos conceptos evocados (`registrar_acceso_contexto`). Si un candidato devuelto por la búsqueda se encuentra en la memoria de trabajo activa, recibe un **bonus de atención directa de +0.05** (`obtener_bonus_contexto`), garantizando continuidad conversacional y coherencia contextual.

#### Fase 6: Engine de Scoring Híbrido de 8 Señales Cognitivas
* **Fórmula de Evaluación**: `core/similitud_conceptual.py` integra 8 señales independientes para calcular la similitud conceptual latente de cada candidato:
  1. **BM25 / FTS5 (0.20)**: Coincidencia textual ponderada.
  2. **Jaccard Red (0.15)**: Overlap de vecinos en el grafo de sinapsis.
  3. **PMI / NPMI Semántico (0.15)**: Fuerza de asociación estadística entre tokens.
  4. **SLS Inferencia Transitiva (0.15)**: Peso atenuado de caminos latentes validados.
  5. **Overlap Dimensional (0.10)**: Coincidencia en ejes temáticos declarativos.
  6. **SDM Hamming (0.10)**: Similitud en espacio vectorial disperso de 1024 bits.
  7. **Fuerza LTP/LTD (0.10)**: Peso acumulado por consolidación y uso histórico.
  8. **Bonus de Atención de Contexto (+0.05)**: Impulso por presencia en la ventana de trabajo activa.

#### Fase 7: Auto-Expansión Semántica Autónoma (Pre-Búsqueda en MCP)
* **Objetivo y Aporte**: Eliminar la dependencia del "agente disciplinado". En las versiones previas, la calidad del recall dependía de que el agente formulara explícitamente paráfrasis y dimensiones. Si el agente ejecutaba una búsqueda simple o vaga (ej: `"arquitectura frontend"`), el recall decaía. Un cerebro biológico no exige que la consciencia formule sinónimos antes de recordar; el neocortex expande la señal asociativa espontáneamente.
* **Mecanismo de Inferencia**: Cuando `biorag_recordar` recibe una consulta sin paráfrasis ni dimensiones:
  1. Consulta la matriz de co-ocurrencia PMI ($\text{NPMI} \ge 0.35$) y deduce auto-paráfrasis asociativas (ej: `"arquitectura frontend"` $\rightarrow$ `['angul', 'formulario', 'decodificada']`).
  2. Realiza traversal en `largo_plazo_dimensiones` para auto-detectar las dimensiones ontológicas activas del dominio.
  3. Inyecta estas señales en el motor de 8 señales, aumentando el score de relevancia (ej: de 0.6500 a 0.7376) automáticamente sin requerir intervención del usuario o del agente.
* **Estado actual: APAGADA por defecto** (experimento 07, `docs/Mi neurona en el sistema/experimento_07_la_neurona_escucha/`). Subir el *score* no es encontrar mejor: medida por el camino real del agente (`recordar`), la auto-paráfrasis baja el recall (QA: R@5 no-literal 85.05 % → 95.10 % al quitarla, 39 casos entran al top-5 y 0 salen; corpus no visto python-docs-es: R@1 31.48 % → 45.68 %). Las auto-dimensiones eligen 10 ids arbitrarios y apagan el *pseudo-relevance feedback* del motor (las dimensiones de los 5 mejores FTS), que es mejor. Además eran no deterministas (`list(set)[:10]`). Reactivar: `BIORAG_MCP_AUTO_PARAFRASIS=1`, `BIORAG_MCP_AUTO_DIMS=1` (ahora deterministas). Las paráfrasis y dimensiones que manda el agente se usan siempre.

#### Fase 8: Pasada 4 — Resonancia PMI Hebbiana en Auto-Vinculación (`core/sinapsis.py`)
* **Objetivo y Aporte**: Cerrar la brecha entre Memoria Episódica (hipocampo) y Memoria Semántica (neocorteza). El sistema recordaba episodios específicos (ej. `"Ese día implementé formularios anidados en Angular"`), pero no clasificaba automáticamente los conceptos nuevos en sus categorías implícitas (no sabía que `Angular` $\in$ `Frontend`).
* **Implementación**: En el momento de guardar o consolidar un nodo (`auto_vincular()`), el sistema calcula la resonancia PMI Hebbiana entre los tokens del nodo y la matriz global de co-ocurrencia. Clasifica y vincula automáticamente el nuevo concepto a sus categorías y dominios semánticos correspondientes en el instante de su creación.

#### Fase 9: Commit Atómico Unificado, Homeostasis Energética y Visibilidad Completa
* **Objetivo y Aporte**: Garantizar la integridad transaccional del ciclo de sueño y eliminar puntos ciegos o recortes en la interfaz forense del Neuro-Visor.
* **Implementación**:
  1. **Commit Atómico Unificado**: `ciclo_sueno_consolidacion()` ejecuta todo el proceso (transferencia LTP, inhibición lateral LTD, cálculo PMI, optimización FTS5 y registro de métricas forenses `metricas_cognitivas_nodos`) en una sola transacción atómica de SQLite con un único `commit()` final al cierre del ciclo.
  2. **Homeostasis Energética Cortical**: Se eliminó la dependencia de parámetros de energía externos (`limite_energia`), dejando la Inhibición Lateral Activa 100% autorregulada en función de la carga cortical real ($\max(10.0, \text{n\_activos} \times 0.8)$).
  3. **Visibilidad Completa en Neuro-Visor**: Se actualizó el endpoint de actividad (`/api/corteza/actividad`) ampliando el límite de conceptos devueltos de `LIMIT 3` a `LIMIT 50` y ordenando por ID descendente, permitiendo inspeccionar la totalidad de los nodos consolidados en cada ciclo.

#### Fase 10: BioRAG v20.0 — Circuito Sintético Cognitivamente Cerrado (GABA en Vivo, Dopamina RPE, Valencia Somática y Escalado Homeostático)
* **Objetivo y Aporte**: Transformar el almacenamiento dinámico de BioRAG en un circuito neurobiológico cerrado autónomo y auto-homeostático, sustituyendo la similitud estática por dinámicas cognitivas inspiradas en Hebb, Schultz (1997), Damasio (1994) y Turrigiano (2008).
* **Componentes Implementados en v20.0**:
  1. **Inhibición Lateral GABA en Tiempo Real en Evocación (Edelman 1987)**: En `core/memory_store.py` (`buscar_por_frase`), cuando un candidato Top-1 es un atractor fuerte ($\text{Score} \ge 0.80$), atenúa activamente ($\times 0.60$) a los competidores secundarios del mismo nicho semántico, enfocando la atención y eliminando el ruido sin depender de vectores.
  2. **Error de Predicción de Recompensa (Dopamina RPE - Schultz 1997) + Factor de Inercia Sináptica**: Implementación de la tool MCP `biorag_feedback(concepto, util=True/False)`. Éxito incrementa peso ($\Delta W = +0.15 \times (1.0 - W \times 0.3)$) e incrementa contador de éxitos. Fallo aplica depresión modulada por inercia sináptica: $\Delta W_{\text{fracaso}} = \frac{-0.10}{1.0 + \ln(1 + \text{éxitos})}$, protegiendo nodos antiguos consolidados contra fallos aislados y permitiendo corrección instantánea de nodos nuevos.
  3. **Marcadores Somáticos y Valencia Cortical (Damasio 1994)**: Schema actualizado con columna `valencia_somatica` (0.0 a 1.0) en `largo_plazo` y `corto_plazo`. Nodos con valencia $\ge 0.80$ o categorías axiomáticas (`Principle`, `Protocol`) adquieren **Inmunidad Cortical Total**: son omitidos del decaimiento pasivo LTD (-0.05), la poda y la inhibición lateral.
  4. **Escalado Sináptico Homeostático (Synaptic Scaling - Turrigiano 2008)**: Durante la consolidación nocturna, si el peso promedio de la corteza activa supera $0.70$, se aplica una normalización multiplicativa ($\times 0.98$) a los nodos no inmunes, asegurando capacidad de aprendizaje ilimitada sin saturación a $1.0$.

#### Fase 11: BioRAG v21.0 — Red por Defecto (Default Mode Network - DMN) y Curiosidad Espontánea Autónoma
* **Objetivo y Aporte**: Convertir a BioRAG de un sistema puramente reactivo (que solo recupera información ante solicitudes) a una corteza sintética con ideación espontánea en reposo, emulando la Red por Defecto (DMN) humana (mind-wandering, consolidación asociativa NREM/REM y producción autónoma de hipótesis/insights).
* **Componentes Implementados en v21.0**:
  1. **Motor DMN en Segundo Plano (`core/dmn_engine.py`)**: Hilo autónomo daemon (`DMNEngine`) que monitorea la inactividad del usuario (`BIORAG_DMN_IDLE_SECONDS`, por defecto 300s). 100% independiente de librerías externas nativas (Python puro `threading` y `sqlite3`).
  2. **Interrupción Instantánea de Latencia Cero (`threading.Event()`)**: La recepción de cualquier prompt o consulta de usuario activa `notificar_actividad_usuario()`, el cual notifica al evento de sincronización de inmediato, congelando la ideación autónoma para garantizar 0% de latencia en la atención al usuario.
  3. **Muestreo Resonante Cortical (Spindles Replay)**: Algoritmo que selecciona un Nodo Ancla de alta valencia ($V_s \ge 0.3$) o peso ($W \ge 0.5$) y explora nodos resonantes distantes (a 2-3 saltos asociativos o dimensionales) no conectados fuertemente previo, creando un "Insight" sintético latente.
  4. **Concurrencia Aislada Thread-Local**: Conexión SQLite dedicada por hilo en modo WAL con `PRAGMA busy_timeout = 5000` y transacciones seguras sin bloqueos.
  5. **Selección Natural de Hipótesis (Decaimiento LTD Pasivo)**: Los Insights nacen con peso moderado ($W=0.50$) y valencia somática protegida ($V_s=0.85$). Si el usuario no los refuerza mediante evocación o feedback, sufrirán decaimiento LTD pasivo pasadas varias etapas de consolidación.
  6. **Presupuesto de Energía & Período Refractario**: Limita la ideación a un máximo de 3 hipótesis por ciclo de reposo (`BIORAG_DMN_MAX_IDEAS=3`) con un período de enfriamiento refractario de 60 segundos.
  7. **Visualización y Monitoreo MCP**: Exposición de la herramienta MCP `biorag_estado_dmn` y el endpoint REST `/api/corteza/dmn` en el backend del Neuro-Visor para inspección en tiempo real.

---

#### Fase 12: BioRAG v22.0 — SDM Query-by-Example: Base Vectorial Ligera
* **Objetivo y Aporte**: Convertir al Sparse Distributed Memory (SDM) de 1024 bits en una base vectorial ligera que encuentra nodos conceptualmente similares usando únicamente distancia Hamming, sin GPU ni dependencias externas. Esto cierra el gap entre búsqueda por texto (FTS5) y búsqueda semántica pura.
* **Componentes Implementados en v22.0**:
  1. **`buscar_sdm()` con `vector_fijo` (`core/sdm.py`)**: La función de búsqueda SDM ahora acepta un parámetro `vector_fijo` (bytes). Cuando se proporciona, usa ese vector directamente en vez de generar uno desde texto. Esto habilita "buscar nodos similares a ESTE nodo" — búsqueda semántica pura por Hamming distance.
  2. **`buscar_similares_a(cerebro, concepto_semilla)`**: Función de conveniencia que toma el vector SDM de un nodo conocido y retorna los nodos más cercanos. El SDM funciona como base vectorial ligera: 128 bytes/nodo (1024 bits), 0 GPU, SQLite puro.
  3. **Validación Empírica**: Tests con sinónimos técnicos (bug↔error: 5 bits), abreviaturas (DB↔base de datos: 7 bits), cross-domain (base_de_datos↔cache: 9 bits), y query-by-example real sobre 570 nodos (5/5 semillas con hits).
  4. **Pipeline de Búsqueda Enriquecido**: Capa SDM query-by-example como fallback cuando FTS5 y dimensiones no encuentran suficientes candidatos. Scoring híbrido incorpora similitud SDM como señal adicional.

---

#### Por qué el SDM NO reemplaza a WordNet ni a las Dimensiones

El SDM query-by-example **no reemplaza** WordNet ni las dimensiones semánticas — las **completa**. Cada técnica resuelve un problema distinto que las otras no pueden cubrir:

| Capa | Problema que resuelve | Qué no puede hacer sola |
|---|---|---|
| **FTS5** | Texto exacto: "error_http_500" → nodo exacto | No tolera sinónimos ni variaciones |
| **WordNet** | Sinónimos léxicos: "hipertensión" → "presión arterial" | No sabe qué dimensiones tiene un nodo |
| **Dimensiones** | Propiedades ontológicas: "todo lo de `dominio_tecnico`" | No encuentra sinónimos léxicos |
| **SDM Query-by-Example** | Estructura compartida: dos nodos con vecinos similares pero sin palabras en común | No puede buscar por propiedad ontológica |

**Ejemplo concreto de por qué cada una es insustituible:**

1. **WordNet es insustituible** para sinónimos que el SDM no puede adivinar: "hipertensión" ↔ "presión arterial" no comparten dimensiones ni vecinos — solo WordNet sabe que son lo mismo por relación léxico-semántica.

2. **Las dimensiones son insustituibles** para búsquedas por propiedad: `recordar(dimensiones='{"dominio":["dominio_tecnico"]}')` trae TODO lo técnico sin importar el texto del nodo. El SDM no puede hacer esto porque no busca por eje semántico.

3. **El SDM brilla** cuando FTS5 y WordNet fallan porque no hay match textual ni sinónimo conocido: dos nodos que comparten vecinos sinápticos pero no palabras. Ejemplo: "repaircard" ↔ "dashboard" (8 bits Hamming) — no comparten texto, pero sí estructura.

**El pipeline real en producción:**

```
Usuario busca "hipertensión"
  ↓ Capa 3 (FTS5): encuentra "hipertensión" si existe como nodo
  ↓ Capa 13 (WordNet): expande a "presión arterial", "HTA", "high blood pressure"
  ↓ Capa 14 (SDM): si WordNet no cubre alguna variante, busca por estructura
```

**En resumen:** WordNet y dimensiones siguen siendo obligatorios. El SDM es la capa que cubre los casos donde el texto no matchea pero la estructura sí — el fallback que cierra el gap semántico sin embeddings.

---



### 1. Pipeline de Búsqueda — 14 Capas en Cascada

Cada capa se ejecuta SOLO si la anterior devolvió pocos resultados (< 3 o < limite*2). Es un pipeline de degradación graceful — cada capa es más permisiva que la anterior.

| Capa | Nombre | Técnica | Qué hace | Equivalente en el campo |
|---|---|---|---|---|
| **1** | NEAR query | `NEAR(palabras, 15)` | Busca palabras dentro de ventana de 15 tokens | Proximity search (Elasticsearch `match_phrase`) |
| **2** | LIKE en concepto | `LIKE '%palabra%'` + `PALABRA_COMPLETA` | Substring match en nombre de nodo con word boundary | Fuzzy entity matching |
| **3** | FTS5 AND exacto | `MATCH` con paráfrasis OR | Full-text search con BM25 ponderado | BM25 ranking (Lucene/Elasticsearch) |
| **4** | Términos protegidos | unicode61 + `PALABRA_COMPLETA` | Bypass de trigram para términos entre comillas ("CV") | Exact match (Solr `exact`) |
| **5** | OR fallback | `palabra1 OR palabra2` | Amplía recall cuando AND da pocos resultados | Boolean OR expansion |
| **6** | Prefix wildcards | `"react*"` en unicode61 | Tolerancia a prefijos (react → reactive) | Prefix query (Lucene `PrefixQuery`) |
| **7** | Best-word trigram | Similitud de trigramas por palabra | Tolera typos: "pyton" → "python" (70%+) | Fuzzy matching (Levenshtein, Damerau-Levenshtein) |
| **8** | Similitud conceptual latente | Jaccard(vecinos) × 0.6 + contenido × 0.4 | Encuentra nodos relacionados sin match literal | GNN-like (Graph Neural Network simplificado) |
| **9** | Substring match | `PALABRA_COMPLETA` en contenido | Búsqueda por palabra completa en texto | Word-boundary search |
| **10** | Snap reciente | `ultimo_acceso > 7 días` | Prioriza nodos accedidos recientemente | Recency bias (Reddit, HN ranking) |
| **11** | Evocación por cadena | Spreading activation multi-hop | Sigue aristas de sinapsis con decay logarítmico | Spreading Activation (cognitiva, ACT-R) |
| **12** | Sinónimos | LIKE en campo `sinonimos` | Conecta vocabulario distinto del mismo concepto | Synonym expansion (Elasticsearch `synonym`) |
| **13** | **Fallback simbólico** | Levenshtein + WordNet bilingüe + Traducción | Cierra el hueco semántico sin embeddings: "hipertension" → "presión arterial" | **Symbolic NLP (zero-vector semantic expansion)** |
| **14** | **SDM Query-by-Example** | Hamming distance sobre vectores 1024-bit | Encuentra nodos conceptualmente similares por estructura compartida (dimensiones, categoría, vecinos) | **Vector Database (lite)** — 128 bytes/nodo, 0 GPU |

---

### 2. Scoring Híbrido — 13 Señales Cognitivas

La fórmula `_calcular_score_hibrido()` en `memory_store.py` combina 13 señales con pesos fijos (actualizado v26.0):

```
score = 0.25 × BM25_norm
      + 0.15 × ppmi_coseno      (PPMI+SVD coseno — Signal #13, v26.0; configurable BIORAG_PPMI_WEIGHT)
      + 0.14 × dim_score        (coseno binario de dimensiones semánticas — 13 ejes × 102 sub-valores)
      + 0.08 × concepto_ratio   (match en nombre del nodo)
      + 0.08 × sinonimos_ratio  (match en sinónimos + IDF-Synonym Specificity v26.0)
      + 0.10 × peso_sinaptico   (fuerza LTP/LTD del nodo)
      + 0.10 × max(score_latente, score_cadena)  (SLS inferencia transitiva)
      + 0.10 × grupo_score      (similitud léxico-semántica WordNet)
      + 0.08 × tematico_score   (competidores del mismo dominio)
      + 0.04 × temporal         (creado_en reciente)
      + 0.02 × asoc_count       (número de conexiones del nodo)
      + 0.20 × pred_score       (Predicados SRL — Signal #12, desenganchada por canibalización)
    = 1.34 total → normalizado

# Modo 1 token (IDF-Synonym Specificity):
# Score_IDF = (1/log(1+n_sin)) × (1/log(1+k_pool))
# Nodos con sinónimos específicos e intencionales posicionan en #1/#2

Si match_exacto (query == concepto): floor 0.95
Si sinonimos_ratio >= 0.95: floor 0.65
```

**Signal #13 — PPMI+SVD Coseno (v26.0):** Coseno entre el vector de consulta IDF-weighted y los vectores PPMI+SVD de los nodos. Peso por defecto 0.15 (`BIORAG_PPMI_WEIGHT=0.15`). Retrofitting de Grafo Hebbiano (Faruqui 2015) sobre sinapsis de tipo `sinonimo_explicito` (λ=0.2, 5 iters) ajusta geométricamente el espacio vectorial antes de cada búsqueda. Constantes del módulo: `DIM_VECTORIAL=100`, `RETROFIT_LAMBDA=0.2`, `RETROFIT_ITERS=5`.

**Signal #12 — Predicados SRL (v23.1):** Keywords extraídas del contenido de cada nodo. Peso 0.20. El claim histórico de +13.85pp por_tema correspondía a un snapshot parcial (backfill de predicados en 614 nodos); el backfill completo canibalizaba la señal y se desenganchó. Medido sobre el corpus real (921 casos, 2026-08-04), Signal #12 **no sostiene ganancia** en el baseline y queda documentada como capacidad disponible (nota de canibalización junto al peso en `memory_store.py`). La ganancia real de `por_tema` en v25.2 proviene del **re-ranking jaccard léxico** (+13.85pp).


**Evolución de pesos (v18.0 → v23.0):**
- `bm25_norm`: 0.14 → **0.25** (+78.6%) — BM25 es la señal más informativa
- `concepto_ratio`: 0.16 → **0.08** (-50%) — match en nombre no discriminaba lo suficiente
- `sinonimos_ratio`: 0.14 → **0.08** (-42.9%) — misma razón

**¿Qué es el `grupo_score`?**
Es una señal de similitud simbólica. Mide la coincidencia conceptual mediante un coseno binario o coeficiente de Jaccard entre las categorías léxicas de WordNet de las palabras de la consulta y las del nodo almacenado. Si compartes categorías como `verb.communication` o `noun.act`, se añade un boost semántico independiente del texto exacto.

**¿Qué es esto en términos del campo?**

Es un **Learning-to-Rank manual** (no machine-learned). Cada señal es una feature. Los pesos son los "coeficientes del modelo". En producción esto se haría con XGBoost o LambdaMART sobre clicks. Aquí los pesos son heurísticos pero efectivos.

La normalización `abs(x) / (abs(x) + 3.0)` es una **sigmoid-like** que mapea BM25 (que va de -∞ a 0) a [0, 1]. Más negativo = mejor match = mayor score. Es la misma fórmula que usa Lucene internamente para normalizar BM25.

---

### 3. Grafo de Conocimiento (Sinapsis)

**Tabla `sinapsis`:** `(origen, destino, peso, tipo, creado_en, ultimo_uso)`

**3 mecanismos de creación de aristas:**

| Mecanismo | Tipo | Cuándo se ejecuta | Técnica |
|---|---|---|---|
| `auto_vincular` | `co_ocurrencia` + `co_nombre` + `co_semantica` | Al consolidar (sueño) | Token overlap ≥ 30%, FTS5 como puente |
| `buscar_por_rafaga` | `rafaga_rememb` | En cada ráfaga exitosa | Score ≥ 0.5 + palabra completa verificada |
| `vincular_por_sinonimos` | `sinonimo_explicito` | Cuando el usuario declara sinónimos | LIKE en concepto/sinónimos |

**Plasticidad negativa:** `desvincular()` borra aristas. Esto es lo que los vectores NO pueden hacer — un embedding no se puede "desaprender" selectivamente.

**LTD sináptico:** En cada ciclo de sueño, las sinapsis no usadas en 7+ días pierden 5% de peso. Las que llegan a < 0.05 se borran. Homeostasis — el grafo se auto-limpia.

---

### 4. Consolidación (Ciclo de Sueño)

`ciclo_sueno_consolidacion()` en `memory_store.py`:

| Fase | Qué hace | Equivalente biológico |
|---|---|---|
| 1. Transferencia | Corto → Largo plazo, fusión de contenido | Consolidación de memoria (hipocampo → corteza) |
| 2. LTP de consolidación | +0.20 peso al re-consolidar | Long-Term Potentiation |
| 3. LTD pasivo | -0.05 × decay_rate por ciclo | Long-Term Depression |
| 4. Poda sináptica | Borrar sinapsis < 0.05 | Synaptic pruning |
| 5. Dormir nodos | Peso ≤ 0.05 → estado 'dormido' | Memory consolidation during sleep |
| 6. Inhibición Lateral | Si energía total > límite, dormir nodos débiles | Lateral inhibition (corteza visual) |
| 7. Evicción opcional | Borrar permanentemente si `BIORAG_PODAR=true` | Forgetting (borrado selectivo) |

**decay_rate por categoría:**

- Profile: 0.05 (casi nunca decae — identidad)
- Principle: 0.2 (decae lento — axiomas)
- Protocol: 0.5 (decae medio — procedimientos)
- System / Lesson / Cognition: 1.0 (decae normal)
- General: 2.0 (decae rápido — notas temporales)

---

### 5. Dimensiones Semánticas — Sparse Embedding Declarativo

**13 ejes semánticos:** emoción, entidad, acción, cualidad, coordenada, intención, dominio + cualia, epistemia, escala_abstraccion, centralidad_identitaria, textura_experiencial, modalidad.
**102 sub-valores** categorizados manualmente.

**Cómo funciona:**
- Al guardar un nodo, el agente clasifica con dimensiones (ej: `{emocion: [afecto], dominio: [tecnico]}`)
- Al buscar, se calcula **coseno binario**: `shared / sqrt(|query_dims| × |doc_dims|)`
- Score aditivo: `+ 0.30 × dim_score` (siempre suma, incluso con 0 match de texto)

**¿Qué es en términos del campo?**

Es un **sparse embedding declarativo**. En vez de 1536 floats que el modelo "adivina", tenemos 102 categorías declaradas explícitamente. Es más preciso, más auditado, y cero costo computacional.

---

### 6. Ráfaga de Reminiscencia

`buscar_por_rafaga()` en `memory_store.py`:

| Fase | Qué hace |
|---|---|
| 0. Filtrar errores previos | Palabras que causaron `error_interpretacion_*` se excluyen |
| 1. FTS5 batch query | Un solo MATCH con OR para todas las palabras de la ráfaga |
| 2. Buscar en dormidos | La ráfaga rescata nodos olvidados |
| 3. Score por densidad | `matches / total_palabras` — cuántas palabras de la ráfaga aparecen |
| 4. Auto-sinapsis | Crea aristas entre query y nodos encontrados |
| 5. Despertar dormidos | Los nodos encontrados se reactivan con +0.3 peso |

**¿Qué es?** Es un **recall boost**. Cuando la búsqueda normal falla, el LLM genera palabras asociadas (ráfaga) que actúan como "palabras clave de rescate". Es el equivalente a cuando un humano dice "era algo como... tenía que ver con...".

---

### 7. Similitud Conceptual Latente

`core/similitud_conceptual.py`:

```
score = 0.60 × Jaccard(vecinos_A, vecinos_B) + 0.40 × Jaccard(tokens_query, tokens_contenido)
```

**Jaccard de vecinos:** Si A y B comparten vecinos en el grafo de sinapsis, están relacionados. Ejemplo: si "python" y "django" ambos se conectan con "backend", "web", "framework", tienen alto Jaccard.

**¿Qué es?** Es un **Graph-based similarity** simplificado. En GNNs esto se hace con agregación de mensajes sobre embeddings de nodos. Aquí se hace con Jaccard puro — más barato, más interpretable, mismo resultado para un grafo de 551+ nodos.

**Optimización clave:** `_cargar_grafo()` carga TODAS las sinapsis en un dict de Python una sola vez. Reduce de 200+ queries SQL a 1 query para todo el pipeline.

---

### 8. Auto-Guardado Heurístico

`middleware/auto_guardado.py`:

- Detecta palabras clave: "aprendí" → Lesson, "nuevo patrón" → Architecture, "error" → frustración
- TTL de 30 minutos: si dos mensajes consecutivos contienen la misma keyword, se fusionan
- Analiza comunicaciones entre agentes para detectar contexto

**¿Qué es?** Es un **trigger-based auto-save**. No es un sistema de memoria automática completa — es un safety net que captura lo que el agente no guardó explícitamente.

---

### 9. Técnicas Específicas Implementadas (27 técnicas principales)

| Técnica | Dónde | Equivalente en el campo |
|---|---|---|
| **BM25** | FTS5 nativo de SQLite | Elasticsearch, Lucene, Sphinx |
| **Trigram matching** | FTS5 `trigram` tokenizer | Elasticsearch n-gram, Solr NGram |
| **PALABRA_COMPLETA** | Función custom SQL con `\b` regex | Word-boundary tokenizer |
| **PALABRA_PREFIJO** | Función custom SQL post-filtro | Prefix validation (Solr `edismax`) |
| **NEAR query** | FTS5 `NEAR(palabras, 15)` | Proximity query (Solr, Elasticsearch) |
| **Prefix wildcards** | `"react*"` en unicode61 | Prefix query (Lucene `PrefixQuery`) |
| **Spreading activation** | `_evocacion_por_cadena()` con decay `1/(2^salto)` | ACT-R, spreading activation networks |
| **Efecto Fan en Spreading Activation** | `_evocacion_por_cadena()` con atenuación $W_j/\text{fan}_j$ | ACT-R Fan Effect (Anderson, 1974) |
| **Ley de Potencia de Práctica ACT-R ($B_i$)** | `_calcular_base_level_actr()` con búfer circular de 10 accesos | ACT-R Base-Level Activation (Anderson & Lebiere, 1998) |
| **LTP/LTD Modulado** | `ciclo_sueno_consolidacion()` modulado por activación base $B_i$ | Neurociencia computacional / Plasticidad hebbiana |
| **Inhibición Lateral** | Si energía > límite, dormir débiles | Corteza visual, competición neural |
| **Jaccard similarity** | `jaccard_vecinos()` | Set similarity (MinHash, LSH) |
| **Binary cosine** | `shared / sqrt(|A| × |B|)` | Sparse vector similarity |
| **Score híbrido 13 señales** | `_calcular_score_hibrido()` | Learning-to-Rank manual ortogonal |
| **Saturación Dinámica BM25** | `_calcular_score_hibrido()` función de saturación $S(x)$ | Robertson-Zaragoza BM25 score normalization |
| **Coseno binario dimensional** | Batch query en `largo_plazo_dimensiones` | Sparse embedding similarity |
| **Filtro temporal PRE-hoc** | `WHERE creado_en >= ?` | Time-decay ranking |
| **Context window BFS** | `expandir_contexto_vecinos()` con atenuación 0.6 | Graph exploration, subgraph expansion |
| **Concept Hub de 5 Ángulos** | `core/concept_hub.py` + `concept_hub_bridges` | Multi-perspective query expansion & cross-lingual bridge |
| **Calibración Conforme** | `core/calibracion.py` + `calibracion_estado` | Split Conformal Inference (Vovk et al., 2005) |
| **Query failure recovery** | `_generar_variaciones()` con historial | Query reformulation |
| **Batch dimensiones** | 1 query SQL para todos los conceptos | Batch retrieval optimization |
| **Levenshtein normalizado** | `fallback_simbolico.py` — normalización de acentos + distancia de edición | Edit distance (Levenshtein, 1966) |
| **WordNet bilingüe** | `expandir_palabra_wordnet()` — ES + EN con lemas cruzados | Multilingual WordNet (Miller, 1995) |
| **Puente de traducción** | `expandir_con_traduccion()` — ES→EN→WordNet→ES (opt-in) | Cross-lingual query expansion |
| **Clasificación de orígenes** | `_ORIGENES_NO_LITERALES` — bypass selectivo de post-filtros | Origin-aware result routing |
| **Boost simbólico** | Blend 50/50 con `score_simbolico` cuando Jaccard < 0.15 | Symbolic score fusion |

---

### 10. Clasificación Científica y Arquitectura Cognitiva

BioRAG es una **Arquitectura de Memoria Cognitiva Simbólica y Discreta** para agentes de IA que opera en la intersección de cuatro disciplinas científicas:

#### A. Recuperación de Información (Information Retrieval)
El motor implementa un pipeline de **cascade ranking de 14 capas** con degradación elegante (*graceful degradation*). A diferencia del ranking probabilístico opaco de los modelos vectoriales, BioRAG utiliza un esquema **Learning-to-Rank manual** combinando 13 señales híbridas ortogonales con pesos fijos, normalizadas mediante funciones tipo sigmoide que mapean scores a rangos $[0, 1]$. Incluye además **calibración conforme inductiva** (Vovk et al., 2005) para garantizar estadísticamente una cota estricta de falsos positivos ($0.0\%$ de ruido empírico).

#### B. Grafos de Conocimiento Dinámicos (Dynamic Knowledge Graphs)
Opera sobre una red de sinapsis con aristas pesadas y tipadas, aportando capacidades ausentes en sistemas relacionales o vectoriales tradicionales:
* **Plasticidad Negativa Activa:** Capacidad de desaprender y debilitar aristas mediante podas explícitas (`desvincular`).
* **Inferencia Transitiva:** Cálculo de relaciones indirectas utilizando CTEs recursivas nativas de SQLite con decaimiento por salto.
* **Auto-Clustering:** Detección de comunidades emergentes mediante el algoritmo Label Propagation (LPA).
* **Concept Hubs Semánticos:** Puentes ontológicos deterministas estructurados en 5 ángulos cognitivos (`sinonimo`, `problema`, `solucion`, `situacion`, `ingenuo`) para salvar la discontinuidad léxica entre lenguajes y estilos de expresión.

#### C. Arquitectura Cognitiva (Cognitive Architecture)
El ciclo de vida del dato emula de forma determinista procesos biológicos de la memoria humana descritos en la literatura científica:
* **Consolidación:** Transferencia y fusión del búfer de corto plazo a la base de largo plazo (Modelo de Marr, 1971).
* **Ley de Potencia de la Práctica (Power Law of Practice):** Activación de nivel base $B_i = \ln(\sum t_k^{-0.5})$ con búfer circular FIFO de 10 accesos (Anderson & Lebiere, 1998; Newell & Rosenbloom, 1981). Modula dinámicamente el decaimiento por desuso, protegiendo recuerdos activos y acelerando la evicción de nodos obsoletos.
* **LTP y LTD:** Potenciación a largo plazo (+0.20 al re-consolidar) y depresión a largo plazo modulada por frecuencia y recencia de acceso (Hebb, 1949; Bliss & Lømo, 1973).
* **Inhibición Lateral GABA:** Regulación neural que atenúa competidores secundarios cuando el líder supera el umbral de dominancia.
* **Spreading Activation con Efecto Fan:** Evocación por cadena recursiva atenuada por distancia de saltos y modulada por el abanico de conectividad saliente ($W_j/\text{fan}_j$) (Anderson, 1974, 1983 - ACT-R).
* **Poda Sináptica:** Evicción automática de aristas con peso crítico por debajo del umbral de viabilidad ($\le 0.05$) (Huttenlocher, 1979).

#### D. NLP Simbólico y Expansión Semántica (Symbolic NLP)
El Fallback 2.1 resuelve la brecha de sinonimia y variaciones morfológicas sin embeddings:
* **Distancia de Edición:** Normalización de Levenshtein para tolerancia a errores ortográficos y acentos.
* **WordNet Local:** Expansión semántica bilingüe (ES + EN) utilizando el tesauro de sinónimos de WordNet aislado localmente.
* **Traducción Externa Opcional (Opt-In):** Integración con puente de traducción externa para consultas bilingües complejas, desactivada por defecto para preservar el principio de autonomía y privacidad del core.

---

### 11. Comparativa Técnica de Paradigmas

| Eje de Evaluación | RAG Vectorial Tradicional | BioRAG (Corteza Simbólica) |
|---|---|---|
| **Representación** | Espacio vectorial continuo externo (floats de 1536d, preentrenado) | Espacio vectorial **propio** (PPMI+SVD 100d + SDM 2048-bit, entrenado local) + 13 ejes discretos declarativos (102 dimensiones) + WordNet |
| **Computo** | GPU / Modelos de Deep Learning de peso | CPU estándar / SQLite local en memoria |
| **Higiene** | Imposible remover o corregir una asociación | Plasticidad negativa (`desvincular`) en milisegundos |
| **Auditoría** | Caja negra matemática | Explicabilidad total (score descompuesto en 9 señales) |
| **Homeostasis** | Estático tras la indexación | Ciclos de sueño con atenuación y consolidación activa |
| **Tolerancia a Fallos** | Rate limits de APIs externas, dependencias ML | Graceful degradation en 13 capas 100% locales |
| **Idiomas** | Depende del modelo de embeddings | ES + EN nativos (WordNet bilingüe, expansión cruzada) |

---

### 12. Mapa de Dependencias Externas

```
Python stdlib (sqlite3, re, time, json, math, os, unicodedata)
├── mcp (servidor MCP)
├── nltk>=3.5 (clasificación léxica WordNet — local, offline)
├── python-dotenv (opcional, carga .env.local)
└── deep-translator (OPCIONAL, desactivado por defecto — BIORAG_TRADUCCION_ACTIVA=1)

CERO dependencias ML.
CERO GPU.
CERO API calls para búsqueda (por defecto).
3 capas locales garantizadas + 1 capa de traducción externa opcional con degradación elegante.
```

---

## La Estrella: Ráfaga de Reminiscencia

**El logro más importante de BioRAG es que el sistema "intenta recordar" como un cerebro humano.**

Cuando no encuentras algo, no te rindes — empiezas a "tirar flechas" con palabras relacionadas hasta que una conecta. BioRAG hace exactamente eso:

```
  Usuario pregunta algo vago o abstracto
          │
          ▼
  El LLM interpreta la intención y genera una RÁFAGA
  de 10-15 palabras relacionadas (sinónimos, conceptos,
  analogías, palabras del mismo dominio)
          │
          ▼
  El script busca con CADA palabra de la ráfaga en SQLite
  (tanto nodos activos como dormidos)
          │
          ├─ Si encuentra un nodo dormido → lo DESPIERTA
          ├─ Si encuentra un match → crea SINAPSIS permanente
          │  entre la palabra de la ráfaga y el nodo encontrado
          │
          ▼
  El agente LEE el contenido del nodo encontrado y
  EXPlica al usuario con sus propias palabras qué encontró
```

**¿Por qué esto es único?**

| Antes (RAG tradicional) | Ahora (BioRAG con Ráfaga) |
|---|---|
| Si no hay match exacto → "0 resultados" | El LLM "tira flechas" con palabras relacionadas |
| El script busca a ciegas | El LLM interpreta y genera la ráfaga |
| Nodos dormidos se pierden | La ráfaga los despierta y crea sinapsis |
| El usuario debe saber los nombres exactos | El usuario pregunta de forma vaga/coloquial |
| "No encontré nada" | "No encontré X pero encontré Y que dice que..." |

**La clave:** La inteligencia está en el LLM (que genera la ráfaga), la ejecución está en el script (SQLite + FTS5). El usuario no necesita saber los nombres exactos ni la jerga técnica.

---

## Código Fuente

### 1. MCP Server — Tool `recordar` (legacy: `buscar`)

```python
# mcp_server.py

from typing import Any, Optional, List

@mcp.tool(
    name="buscar",
    description=(
        "Busca recuerdos en la corteza compartida. "
        "FLUJO OBLIGATORIO EN 3 PASOS: "
        "PASO 1: Enviar la frase del usuario. Si es abstracta/poetica, interpretar y agregar 3-5 palabras clave al final. "
        "PASO 2: Si PASO 1 da 0 resultados, volver a llamar con rafaga_palabras=[10-15 terminos relacionados]. "
        "PASO 3: Si PASO 2 da 0 resultados o puro ruido, buscar en el contexto del chat y guardar con biorag_guardar. "
        "DESPUES DE CADA PASO: Leer los resultados y explicar al usuario con tus propias palabras QUE encontraste. "
        "No retornar el JSON crudo. Leer el contenido de cada nodo y redactar una respuesta clara. "
        "Si encontraste algo parecido pero no exacto, decir: 'No encontré X pero encontré Y que dice que...'. "
        "Ejemplo: biorag_buscar(query='días relax frente al océano playa vacaciones') "
        "Ejemplo PASO 2: biorag_buscar(query='días relax frente al océano', rafaga_palabras=['playa','mar','costa','verano','descanso','sol','arena','olas'])"
    ),
)
def biorag_buscar(
    query: str,
    deep: bool = False,
    cat: Optional[str] = None,
    completo: bool = False,
    asociados: bool = False,
    limite: int = 10,
    preview_chars: Optional[int] = None,
    rafaga_palabras: Optional[List[str]] = None,
    context_window: int = 0,
) -> str:
    cerebro = _get_cerebro()
    try:
        if preview_chars is None:
            preview_chars = 0 if completo else 1500
        profundidad = "profundo" if deep else "activos"
        
        resultados, total = cerebro.buscar_por_frase(
            query, profundidad=profundidad, limite=limite,
            categoria=cat, preview_chars=preview_chars,
            context_window=context_window
        )
        
        sinapsis_creadas = []
        if not resultados and rafaga_palabras:
            resultados, total, sinapsis_creadas = cerebro.buscar_por_rafaga(
                query, rafaga_palabras, limite=limite
            )
        
        if not resultados:
            cerebro.cerrar_sistema()
            return json.dumps({
                "total": 0,
                "resultados": [],
                "contingencia_contexto": True,
                "mensaje": "No se encontraron recuerdos en la corteza. Busca en tu historial de conversacion."
            }, ensure_ascii=False)

        items = []
        for concepto, contenido, peso, estado, score, asociaciones in resultados:
            items.append({
                "concepto": concepto,
                "contenido": contenido,
                "peso_sinaptico": peso,
                "estado": estado,
                "score_hibrido": score,
                "asociaciones": [v.strip() for v in (asociaciones or "").split(",") if v.strip()]
                    if asociados and asociaciones else [],
            })

        resultado = json.dumps({
            "total": total,
            "resultados": items,
            "sinapsis_creadas": [{"origen": o, "destino": d, "peso": p}
                for o, d, p in sinapsis_creadas] if sinapsis_creadas else [],
            "profundidad": profundidad,
        }, ensure_ascii=False)
        return resultado
    finally:
        cerebro.cerrar_sistema()
```

### 2. System Prompt — REGLA #1

```python
# config/prompts.py

REGLA #1 (BUSCAR) - FLUJO EN 3 PASOS:
  PASO 1: Ejecutar biorag_buscar(query="frase del usuario"). Si es abstracta/poetica, agregar 3-5 palabras clave al final.
  PASO 2: Si PASO 1 da 0 resultados, volver a llamar con rafaga_palabras=[10-15 terminos relacionados con lo que se busca].
  PASO 3: Si PASO 2 da 0 resultados o puro ruido, buscar en el contexto del chat actual. Si encuentras el dato, guardar con biorag_guardar.
  DESPUES DE CADA PASO: Leer los resultados y explicar al usuario con TUS PROPIAS PALABRAS qué encontraste.
  No retornar el JSON crudo. Leer el contenido de cada nodo y redactar una respuesta clara y natural.
  Si encontraste algo parecido pero no exacto, decir: 'No encontré X pero encontré Y que dice que...'.
  Ejemplo PASO 1: biorag_buscar(query="días relax frente al océano playa vacaciones")
  Ejemplo PASO 2: biorag_buscar(query="días relax frente al océano", rafaga_palabras=["playa","mar","costa","verano","descanso","sol","arena","olas"])
```

### 3. Dynamic Multiplicator

```python
# core/memory_store.py — _calcular_score_hibrido()

def _calcular_score_hibrido(self, rank_idx, total, peso_sinaptico, asociaciones,
                             pesos_tokens=None, contenido="",
                             es_latente=False, score_latente=0.0):
    peso_normalizado = min(1.0, peso_sinaptico)
    
    if asociaciones:
        num_asoc = len([v for v in asociaciones.split(",") if v.strip()])
        score_asoc = min(1.0, num_asoc / 5.0)
    else:
        score_asoc = 0.0

    # Multiplicador dinámico: cuando FTS5 falla, Jaccard toma el control
    if es_latente and score_latente >= 0.15:
        return round(0.70 * score_latente + 0.20 * peso_normalizado + 0.10 * score_asoc, 4)

    if total <= 1:
        score_texto = 1.0
    else:
        score_texto = 1.0 - (rank_idx / (total - 1)) * 0.4

    if pesos_tokens and contenido:
        import re
        tokens_en_contenido = set(re.findall(r'\w{3,}', contenido.lower()))
        peso_query = sum(peso for token, peso in pesos_tokens.items()
                       if token in tokens_en_contenido)
        def main():
            if not os.path.exists(SNAPSHOT):
                print(f"Snapshot no encontrado en {SNAPSHOT}. Auto-generando desde fuentes...")
                from scripts.generar_snapshot import main as gen_snap
                gen_snap()
        score_texto = score_texto * 0.7 + peso_query * 0.3

    return round(0.60 * score_texto + 0.25 * peso_normalizado + 0.15 * score_asoc, 4)
```

### 4. Side Channel — origen_scores

```python
# core/memory_store.py — buscar_por_frase() (extracto)

# Side channel: rastrea origen de cada nodo para Dynamic Multiplicator
origen_scores = {}

# Cada capa registra su origen:
# - Capa 1.0 (FTS5 AND): origen_scores[concepto] = ("literal", 0.0)
# - Capa 1.5 (expansión): origen_scores[concepto] = ("expansion", 0.8)
# - Capa 1.7 (Jaccard): origen_scores[concepto] = ("latente", jaccard_score)
# - Capa 1.9 (cadena): origen_scores[concepto] = ("cadena", decay_score)

# En el bucle final, se consulta el origen:
for i, (rowid, concepto, contenido, peso, estado, asociaciones) in enumerate(todos):
    origen, score_capa = origen_scores.get(concepto, ("literal", 0.0))
    es_latente = origen in ("latente", "cadena", "expansion") and score_capa >= 0.15
    score_hibrido = self._calcular_score_hibrido(
        i, total, peso, asociaciones or "", pesos_tokens, contenido or "",
        es_latente=es_latente, score_latente=score_capa
    )
```

### 5. Ráfaga de Reminiscencia

```python
# core/memory_store.py — buscar_por_rafaga()

def buscar_por_rafaga(self, query, rafaga_palabras, limite=5):
    """Emula el proceso humano de recordar: tira flechas con palabras
    relacionadas hasta que una conecta con un nodo dormido."""
    import re
    
    if not rafaga_palabras:
        return [], 0, []
    
    todos = []
    palabra_ganadora = None
    
    for palabra in rafaga_palabras:
        if len(palabra) < 3:
            continue
        
        # Buscar en activos
        try:
            self.cursor.execute(
                "SELECT l.rowid, l.concepto, l.contenido, l.peso_sinaptico, "
                "l.estado, l.asociaciones "
                "FROM largo_plazo_fts f JOIN largo_plazo l ON l.rowid = f.rowid "
                "WHERE largo_plazo_fts MATCH ? AND l.estado = 'activo' LIMIT ?",
                (f'"{palabra}"', limite))
            resultados = self.cursor.fetchall()
            if resultados:
                todos.extend(resultados)
                if not palabra_ganadora:
                    palabra_ganadora = palabra
        except sqlite3.OperationalError:
            pass
        
        # SIEMPRE buscar en dormidos (la ráfaga rescata del olvido)
        try:
            self.cursor.execute(
                "SELECT l.rowid, l.concepto, l.contenido, l.peso_sinaptico, "
                "l.estado, l.asociaciones "
                "FROM largo_plazo_fts f JOIN largo_plazo l ON l.rowid = f.rowid "
                "WHERE largo_plazo_fts MATCH ? AND l.estado = 'dormido' LIMIT ?",
                (f'"{palabra}"', limite))
            resultados = self.cursor.fetchall()
            if resultados:
                todos.extend(resultados)
                if not palabra_ganadora:
                    palabra_ganadora = palabra
        except sqlite3.OperationalError:
            pass
    
    if not todos:
        return [], 0, []
    
    # Calcular score y ordenar
    total = len(todos)
    scored = []
    for i, (rowid, concepto, contenido, peso, estado, asoc) in enumerate(todos):
        score = self._calcular_score_hibrido(i, total, peso, asoc or "", None, contenido or "")
        scored.append((concepto, contenido, peso, estado, score, asoc or ""))
    scored.sort(key=lambda r: r[4], reverse=True)
    
    # Despertar TODOS los nodos dormidos encontrados
    sinapsis_creadas = []
    query_tokens = set(re.findall(r'\w{4,}', query.lower()))
    
    for concepto, contenido, peso, estado, score, asoc in scored:
        if estado == 'dormido':
            self.cursor.execute(
                "UPDATE largo_plazo SET estado = 'activo', "
                "peso_sinaptico = MIN(1.0, peso_sinaptico + 0.3), "
                "ultimo_acceso = ? WHERE concepto = ?",
                (time.time(), concepto))
    
    # Crear sinapsis para top resultados
    for concepto, contenido, peso, estado, score, asoc in scored[:limite]:
        if palabra_ganadora and query_tokens:
            for qt in query_tokens:
                if qt != concepto and len(qt) >= 4:
                    self.cursor.execute(
                        "SELECT peso FROM sinapsis WHERE "
                        "(origen = ? AND destino = ?) OR (origen = ? AND destino = ?)",
                        (qt, concepto, concepto, qt))
                    existente = self.cursor.fetchone()
                    if not existente:
                        self.cursor.execute(
                            "INSERT INTO sinapsis (origen, destino, peso, tipo, creado_en) "
                            "VALUES (?, ?, 0.6, 'rafaga_rememb', ?)",
                            (qt, concepto, time.time()))
                        sinapsis_creadas.append((qt, concepto, 0.6))
                    else:
                        nuevo_peso = min(0.95, existente[0] + 0.1)
                        self.cursor.execute(
                            "UPDATE sinapsis SET peso = ?, ultimo_uso = ? "
                            "WHERE (origen = ? AND destino = ?) OR (origen = ? AND destino = ?)",
                            (nuevo_peso, time.time(), qt, concepto, concepto, qt))
    
    self.conn.commit()
    return scored[:limite], len(scored), sinapsis_creadas
```

### 6. Co-ocurrencia Automática en Sueño

```python
# core/memory_store.py — _auto_generar_co_ocurrencia()

def _auto_generar_co_ocurrencia(self, recuerdos_sesion):
    """Analiza co-ocurrencia de conceptos en corto_plazo y comunicaciones.
    Crea sinapsis automáticamente cuando dos conceptos co-ocurren."""
    import re
    from itertools import combinations
    
    concepto_tokens = {}
    
    # Co-ocurrencia en corto_plazo
    if len(recuerdos_sesion) >= 2:
        for c1, contenido1, _, _ in recuerdos_sesion:
            if c1 not in concepto_tokens:
                concepto_tokens[c1] = set(re.findall(r'\w{4,}', (contenido1 or "").lower()))
        
        for (c1, cont1, _, _), (c2, cont2, _, _) in combinations(recuerdos_sesion, 2):
            tokens1 = concepto_tokens.get(c1, set())
            tokens2 = concepto_tokens.get(c2, set())
            shared = tokens1 & tokens2
            if len(shared) >= 2:
                peso = min(0.9, 0.3 + len(shared) * 0.1)
                self.cursor.execute(
                    "INSERT INTO sinapsis (origen, destino, peso, tipo, creado_en) "
                    "VALUES (?, ?, ?, 'co_ocurrencia', ?) "
                    "ON CONFLICT(origen, destino) DO UPDATE SET "
                    "peso = MIN(0.9, peso + 0.1), ultimo_uso = ?",
                    (c1, c2, peso, time.time(), time.time()))
    
    # Co-ocurrencia en comunicaciones
    try:
        self.cursor.execute("SELECT contenido FROM comunicaciones ORDER BY timestamp DESC LIMIT 50")
        mensajes = self.cursor.fetchall()
        if mensajes:
            self.cursor.execute("SELECT concepto, contenido FROM largo_plazo WHERE estado = 'activo' LIMIT 200")
            nodo_tokens = {c: set(re.findall(r'\w{4,}', (cont or "").lower()))
                          for c, cont in self.cursor.fetchall()}
            for (msg_contenido,) in mensajes:
                msg_tokens = set(re.findall(r'\w{4,}', (msg_contenido or "").lower()))
                conceptos_en_msg = [c for c, t in nodo_tokens.items()
                                   if t and msg_tokens and len(t & msg_tokens) >= 2]
                for c1, c2 in combinations(conceptos_en_msg[:10], 2):
                    self.cursor.execute(
                        "INSERT INTO sinapsis (origen, destino, peso, tipo, creado_en) "
                        "VALUES (?, ?, 0.4, 'co_ocurrencia', ?) "
                        "ON CONFLICT(origen, destino) DO UPDATE SET "
                        "peso = MIN(0.9, peso + 0.05), ultimo_uso = ?",
                        (c1, c2, time.time(), time.time()))
    except Exception:
        pass
    
    self.conn.commit()
```

### 7. PALABRA_COMPLETA en Fallback

```python
# Filtro diferenciado: solo palabras <=5 chars
# Palabras largas usan trigram natural (tolerancia a typos)

qw_cortas = [w for w in query_words if len(w) <= 5]
if qw_cortas:
    texto_full = f"{row[1]} {row[2] or ''}"
    match_legitimo = any(
        re.search(r'\b' + re.escape(qw) + r'\b', texto_full, re.IGNORECASE)
        for qw in qw_cortas
    )
    if not match_legitimo:
        continue  # Rechaza "culo" → "artículos"
```

---

## Estructura del Proyecto

```
MemoryBioRAG/
  ├── mcp_server.py              # MCP Server — 42 herramientas + ráfaga + contingencia
  ├── biorag.py                  # CLI bridge (buscar, guardar, asociar, sueno, corteza, comunicar)
  ├── install.py                 # Instalador cross-platform para 7 plataformas
  ├── sleep_cycle.py             # Script autónomo de consolidación nocturna
  ├── benchmark.py               # Benchmark comparativo vs LangChain+Chroma
  ├── graph_maintenance_daemon.py # La Hormiguita — daemon de mantenimiento del grafo
  ├── deploy_v26.py              # Script de despliegue y verificación v26.x
  ├── requirements.txt           # numpy, nltk, mcp, fastapi, uvicorn, pytest
  ├── vocabulario_inicial.json   # 239 términos del dominio para expansión semántica
  ├── VERSION                    # Versión actual: v32.3
  ├── CHANGELOG.md               # Historial completo de cambios técnicos
  ├── EXPERIMENTS.md             # Bitácora de hipótesis probadas y descartadas
  ├── test_memory.py             # Suite principal: 112 tests biológicos automatizados
  ├── core/
  │    ├── memory_store.py       # Motor cognitivo — 13 señales, 14 capas, ciclo de sueño, LTP/LTD
  │    ├── ppmi_vectorizer.py    # PPMI+SVD+Retrofitting (v26.0) — DIM=100, λ=0.2, 5 iters
  │    ├── ppmi_hybrid_search.py # Búsqueda híbrida PPMI+IDF (modo sinónimo + temático)
  │    ├── sdm.py                # SDM 2048-bit + HDC Binding (Kanerva 1988)
  │    ├── sinapsis.py           # Grafo — LTP/LTD, auto-linking, decay sináptico
  │    ├── pmi_semantico.py      # PMI/NPMI + LRU cache @lru_cache (v26.1)
  │    ├── inferencia_transitiva.py  # SLS — CTEs recursivas + filtro dual PMI/Dimensión
  │    ├── similitud_conceptual.py   # Jaccard vecinos + contenido, score 60/40
  │    ├── fallback_simbolico.py     # Levenshtein + WordNet bilingüe + traducción opcional
  │    ├── srl_extractor.py          # SRL — extracción Sujeto-Acción-Objeto-Contexto
  │    ├── adn_conceptual.py         # ADN Conceptual (v29) — firma genética/esencia del concepto
  │    ├── neocortex_teleologico.py  # Neocórtex de Sangre — razonamiento teleológico por esencia
  │    ├── hipotesis_teleologica.py  # Generación proactiva de hipótesis por gaps genéticos
  │    ├── auto_clustering.py        # Label Propagation — comunidades automáticas del grafo
  │    ├── dmn_engine.py             # DMN daemon thread — spindles replay en reposo (v21.0)
  │    ├── dmn_reflexion.py          # Red por Defecto extendida + evaluación Gemini (94K bytes)
  │    ├── clasificador_wordnet.py   # Clasificador léxico WordNet 45 grupos (offline)
  │    ├── stemmer_es.py             # Stemmer bilingüe ES/EN ultraligero sin dependencias
  │    ├── tematica.py               # Score temático — competidores del mismo dominio
  │    ├── categorizador.py          # Inferencia de categoría por palabras clave
  │    ├── daemon_lifecycle.py       # Lifecycle del daemon (lock, signal handling)
  │    └── stopwords.py             # Stopwords centralizadas ES/EN (compartido con producción)
  ├── middleware/
  │    ├── interceptor.py        # Escaneo de familiaridad difusa pre-guardar
  │    └── auto_guardado.py      # Buffer de sesión + autoguardado heurístico
  ├── config/
  │    └── prompts.py            # System prompts con protocolo de búsqueda en 3 pasos
  ├── scripts/                   # 88 scripts de evaluación, diagnóstico, lab y migración
  │    ├── evaluar_qa.py         # Suite principal QA — 921 casos Cranfield (8 categorías)
  │    ├── ppmi_svd_retro.py     # Evaluación PPMI — 35 casos pool (3 gates: tema, sinónimo, limpio)
  │    ├── fuzz_qa.py            # Tests adversariales — 33 casos fuzzing
  │    ├── concurrencia_qa.py    # Tests de concurrencia multi-thread y SSE
  │    ├── escala_qa.py          # Benchmarking de escala (1K → 50K nodos)
  │    ├── run_qa_suite.sh       # Orquestador de la suite QA completa
  │    ├── generar_casos_qa.py   # Generador de casos QA desde corpus activo
  │    ├── experimento_faseA_eval.py    # Ablation Fase A — baseline real corpus completo
  │    ├── experimento_faseB_holdout.py # Holdout 50/50 con seed fija
  │    ├── experimento_faseB_protect_r0.py # Variante protect-r0 (config. ganadora)
  │    ├── casos_qa_baseline_v1.jsonl   # 921 casos QA congelados (dataset de referencia)
  │    ├── snapshot_prf_real.db         # Snapshot congelado para evaluación (38.9 MB)
  │    ├── export_architecture.py  # Exporta blueprint completo del esquema de la DB
  │    ├── test_reindex_selectivo_diagnostico.py  # Tests PPMI — reindexación selectiva
  │    ├── test_reindex_propagacion_vecinos.py    # Tests PPMI — propagación de vecinos
  │    ├── test_hdc_binding_sintetico.py          # Tests HDC Binding sintetico
  │    ├── test_hdc_stress_versionado.py          # Tests HDC — estrés y versionado
  │    └── ... (+ 70 scripts de diagnóstico, lab, migración y experimentos)
  ├── tests/                     # Tests especializados por componente
  │    ├── test_eval_causal_srl.py      # Evaluación causal SRL
  │    ├── test_sdm_completo.py         # Suite SDM completa
  │    ├── test_sdm_diverso.py          # SDM — casos diversos
  │    └── test_sdm_query_by_example.py # SDM Query-by-Example
  ├── snapshots/                 # Snapshots históricos congelados (pre-migración, pre-fix)
  │    └── (backups automáticos antes de cada migración mayor)
  ├── MemoryBioRAG_Data/         # Directorio de datos (auto-creado en instalación)
  │    ├── memory_biorag.db      # Base de datos principal de producción (SQLite WAL, legacy)
  │    └── nltk_data/            # Datos NLTK legacy; el destino actual es ~/.biorag/nltk_data
  ├── dashboard-neuro-visor/     # Dashboard de inspección visual del grafo (React + FastAPI)
  │    ├── backend/server.py     # API REST: /health, /api/nodes, /api/corteza
  │    └── src/                  # Páginas: Corteza, Explorar, Salud, DMN
  ├── docs/                      # Documentación de investigación y planes de implementación
  └── db_architecture_export.txt # Blueprint del esquema completo (auto-generado)
```


---

## Servidor MCP (Model Context Protocol)

BioRAG expone una corteza cerebral compartida via MCP para que cualquier IDE o agente compatible se conecte directamente a la memoria sin ejecutar comandos shell.

### Herramientas MCP

| Herramienta | Descripcion | Versión |
|---|---|---|
| `recordar` (legacy: `buscar`) | Búsqueda híbrida + ráfaga + contingencia. Params: `query`, `sustantivos_clave`, `dimensiones`, `deep`, `cat`, `completo`, `asociados`, `limite`, `preview_chars`, `context_window`, `parafrasis`, `rafaga_palabras`, `forzar_rafaga`, `pagina`, `dias`, `desde`, `hasta`, `autor`, `modo_estricto`, `buscar_por_rol`, `usar_inferencia`, `ordenar_por` | core |
| `aprender` (legacy: `guardar`) | Guardar recuerdo en corto plazo. Params: `concepto`, `contenido`, `syn`, `cat`, `dimensiones`, `predicados`, `valencia_somatica` | core |
| `actualizar` | Actualizar campos de un nodo existente (`contenido`, `peso_sinaptico`, `estado`, `sinonimos`) dentro de la ventana de corrección | core |
| `vincular` (legacy: `asociar`) | Sinapsis bidireccional entre conceptos | core |
| `desvincular` | Plasticidad negativa — borra sinapsis entre dos nodos | v12.0 |
| `comunicar` | Enviar mensaje inter-agente (athena, artemis, hermes, todos) | core |
| `leer_mensajes` | Leer canal compartido (auto-marca leidos) | core |
| `marcar_como_leido` | Marcar cartelera como leída | v17.0 |
| `consolidar` (legacy: `sueno`) | Consolidar + co-ocurrencia + métricas | core |
| `introspeccion` (legacy: `estado`) | Stats de la corteza (activos, dormidos, energia, sinapsis) | core |
| `mapear` (legacy: `corteza`) | Listar todos los nodos de la corteza | core |
| `biorag_contexto_inicio` | Anunciar inicio de interacción | v13.0 |
| `biorag_contexto_fin` | Finalizar + auto-sueño automático | v13.0 |
| `biorag_metricas_historial` | Últimos N ciclos de sueño con tendencias | v13.0 |
| `biorag_listar_categorias` | Lista las 11 categorías madre | v13.0 |
| `biorag_sync_status` | Categorías pendientes de sync a NotebookLM | v13.0 |
| `biorag_export_sync` | Exporta categorías pendientes | v13.0 |
| `biorag_export_full` | Export completo | v13.0 |
| `listar_tipos_dimension` | Retorna los 13 tipos con `num_dimensiones` | v25.0 |
| `listar_dimensiones_por_tipo` | Retorna sub-valores de uno o más tipos | v13.4 |
| `listar_dimensiones` | Catálogo vivo de las 102 dimensiones | v25.0 |
| `oraculo_inicio` | Inicialización de sesión con NotebookLM | v17.0 |
| `oraculo_preguntar` | Consulta directa al oráculo NotebookLM | v17.0 |
| `feedback` | Refuerzo dopaminérgico RPE por utilidad | v20.0 |
| `estado_dmn` | Estado del motor DMN (ideación en reposo) | v21.0 |
| `hormiguita` | Ejecutar ciclo de mantenimiento del grafo | v24.0 |
| `hormiguita_estado` | Estado del ciclo de mantenimiento | v24.0 |

### Cómo interpretar `recordar`

1. **Empieza con una búsqueda enfocada.** Para consultas textuales, proporciona `sustantivos_clave` concretos y, si hace falta, paráfrasis que expresen la misma intención. Pide `asociados: true` si vas a explorar el grafo. Usa filtros de fecha solo si la pregunta los necesita.
2. **Lee el contenido antes de concluir.** `total` no mide relevancia; distingue coincidencia, aproximación y falta de evidencia. Los vecinos en `asociaciones_enriquecidas` son pistas: verifica el contenido del vecino antes de citarlo. Si no encontraste el recuerdo, di «no lo recuperé con esta búsqueda», no «nunca existió».
3. **Si falta cobertura, reformula o prueba la ráfaga.** La ráfaga amplía candidatos, no certifica una respuesta. Si `sinapsis_creadas` es `[]`, esa llamada no reportó enlaces nuevos: eso no es una garantía de solo lectura.

```javascript
await tools.biorag.recordar({
  query: "restauración de respaldo SQLite",
  sustantivos_clave: "respaldo,sqlite",
  parafrasis: "recuperar una copia de seguridad de SQLite",
  asociados: true,
  limite: 5
});
```

---

## Variables de Entorno (Opcionales)

### Base de Datos

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_PATH` | `~/.biorag/memory_biorag.db` | Ruta al archivo .db (con fallback legacy transparente si aún no se ha migrado) |

### Demonio de Mantenimiento (La Hormiguita)

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_DAEMON_ENABLED` | `0` | Control maestro: `0` (desactivado por defecto), `1` (activado como daemon en background) |
| `BIORAG_DAEMON_INTERVALO_HORAS` | `6` | Horas entre cada ciclo de mantenimiento |
| `BIORAG_DAEMON_MAX_NODOS` | `10` | Nodos máximos a evaluar/podar por ciclo |
| `BIORAG_DAEMON_LOG_ENABLED` | `0` | Logging en archivo (`logs/hormiguita.log`, rotación 1MB) |

### Plan Maestro v31.1 (E1–E13 + F1 + F2)

Ver tabla de defaults al inicio del README. Resumen:

| Variable | Default v31.1 | Notas |
|---|---|---|
| `BIORAG_SDM_FALLBACK` | `1` | E1 generación si pool&lt;3 |
| `BIORAG_QCR_IDF` | `1` | E3 umbral `BIORAG_QCR_IDF_UMBRAL=0.40` |
| `BIORAG_NCD_PESO` | `0.05` | E6 |
| `BIORAG_JSD_ADAPTATIVO` | `1` | E7 |
| `BIORAG_DMN_SINTESIS_ACTIVA` | `1` | E10 tope 8 |
| `BIORAG_EPISODIO_TEMPORAL_PESO` | `0.05` | F2 afinidad (0=OFF, cap 0.08) |
| `BIORAG_EPISODIO_TEMPORAL` | `0` | F2 expansión |
| `BIORAG_EPISODIO_VENTANA_HORAS` | `24` | F2 |
| `BIORAG_EPISODIO_LIMITE` | `5` | F2 |
| `BIORAG_EPISODIO_BUCKET_SEG` | `86400` | F2 |

> **Estado del fallback SDM en este checkout:** el default efectivo es `1` para rescatar recuerdos en modo no estricto cuando la búsqueda léxica ofrece menos de 3 candidatos y la consulta tiene al menos 3 tokens. `buscar_sdm()` compara todos los vectores (`O(N)`); aceptamos temporalmente ese coste por resiliencia mientras se implementa un índice Hamming/LSH. `BIORAG_SDM_FALLBACK=0` lo desactiva.

### Búsqueda y Rendimiento

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_LIMITE_MCP` | `10` | Resultados por búsqueda MCP |
| `BIORAG_CANDIDATOS_SIMILITUD` | `100` | Candidatos para similitud conceptual (Jaccard) |
| `BIORAG_MAX_SALTOS_CADENA` | `3` | Hops en evocación por cadena (decay: 0.50, 0.25, 0.125) |
| `BIORAG_UMBRAL_JACCARD` | `0.15` | Score mínimo Jaccard para similitud conceptual |
| `BIORAG_LIMITE_SIMILITUD` | `5` | Resultados de similitud conceptual latente |
| `BIORAG_LIMITE_RAFTAGA` | `5` | Resultados por palabra de ráfaga |
| `BIORAG_LIMITE_EVOCACION` | `5` | Resultados totales de evocación por cadena |
| `BIORAG_LIMITE_DEFAULT` | `5` | Resultados máximos por capa del pipeline |

### Ráfaga de Reminiscencia

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_RAFTAGA_ACTIVA` | `true` | Activa/desactiva la ráfaga |
| `BIORAG_THRESHOLD_RAFTAGA` | `0.5` | Score mínimo para activar ráfaga automática |

### Re-Ranking Jaccard Léxico (v25.2)

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_RERANKING_JACCARD_ENABLED` | `0` | Activa el re-ranking jaccard en el top-k de `buscar_por_frase` (validado: +13.85pp por_tema, ver EXPERIMENTS.md) |
| `BIORAG_RERANKING_JACCARD_ALPHA` | `0.25` | Peso del boost jaccard en el re-sort (score + alpha × jaccard/max_j) |
| `BIORAG_RERANKING_JACCARD_GATE` | `0.04` | Si max jaccard de la ventana < gate, no re-ordenar (evita ruido) |
| `BIORAG_RERANKING_JACCARD_TOPK` | `20` | Tamaño del head sobre el que se aplica el re-sort |
| `BIORAG_RERANKING_JACCARD_WINDOW` | `50` | Ventana del pool sobre la que se calcula max_jaccard para el gate |
| `BIORAG_RERANKING_JACCARD_PROTECT_R0` | `1` | Protege el resultado rank-0 original (elimina regresiones R1, ver experimento Fase B) |

### Caducidad Temporal (Staleness)

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_STALE_DAYS` | `90` | Días después de los cuales un nodo se marca `stale`. El agente no debe entregarlo como información vigente. Protegidos: Principle, Profile, Personal, Relation |
| `BIORAG_STALE_HARD_CUTOFF` | `0` | Días después de los cuales un nodo se excluye automáticamente de resultados (excepto categorías protegidas). `0` = sin cutoff (default: BioRAG no esconde recuerdos por fecha salvo que lo pidas) |
| `BIORAG_MCP_AUTO_PARAFRASIS` / `BIORAG_MCP_AUTO_DIMS` | `0` / `0` | Auto-expansión del MCP `recordar` (apagada desde v34.0: medido, bajaba el recall) |
| `BIORAG_NEURONA` | `1` | Neurona de reordenamiento (`0` = apagada; el motor es exactamente la fórmula a mano). Resto de variables `BIORAG_NEURONA_*`: ver sección "La Neurona de BioRAG" → "Cómo se usa" |

### Fallback Simbólico (v18.0)

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_TRADUCCION_ACTIVA` | `0` | Activa la capa de traducción externa (ES↔EN). `0` = 100% local (Levenshtein + WordNet). `1` = habilita deep-translator para expansión cruzada |

### La Hormiguita — Mantenimiento del Grafo (v24.1)

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_HORMIGA_LOTE_SINAPSIS` | `10` | Sinapsis por lote en llamada a Gemini |
| `BIORAG_HORMIGA_MIN_CONEXIONES` | `5` | Piso anti-over-pruning por nodo |
| `BIORAG_HORMIGA_BENCHMARK_CADA_N` | `25` | Mini-eval cada N nodos procesados |
| `BIORAG_HORMIGA_BENCHMARK_TOLERANCIA` | `2.0` | Caída de recall máxima permitida (puntos %) |
| `BIORAG_HORMIGA_PRE_FILTRO` | `0` | Pre-filtrado determinista (0=Gemini juzga todas) |
| `BIORAG_HORMIGA_UMBRAL_LATENTE_DIRECTO` | `0.90` | Confianza para cuarentena directa |
| `BIORAG_HORMIGA_RETENCION_CUARENTENA_DIAS` | `30` | Días de retención en cuarentena |
| `BIORAG_HORMIGA_PESO_ATENUACION` | `0.50` | Factor de atenuación en strike 1 |

### DMN — Red por Defecto (v21.0)

| Variable | Default | Descripción |
|---|---|---|
| `BIORAG_DMN_IDLE_SECONDS` | `300` | Segundos de inactividad antes de activar DMN |
| `BIORAG_DMN_MAX_IDEAS` | `3` | Máximo de ideas por ciclo de reposo |

```bash
# Ejemplo rápido
export BIORAG_LIMITE_MCP=5
export BIORAG_CANDIDATOS_SIMILITUD=50
# Activar traducción externa (opcional, requiere internet)
export BIORAG_TRADUCCION_ACTIVA=1
# La Hormiguita
export BIORAG_HORMIGA_PRE_FILTRO=1
export BIORAG_HORMIGA_LOTE_SINAPSIS=20
```

---

## BioRAG vs. Bases de Datos Vectoriales Externas

> **Matiz crítico (verdadero desde v26.0):** BioRAG **sí tiene un motor vectorial propio** — PPMI+SVD de 100 dimensiones entrenado sobre el corpus local, SDM de 2048 bits y Computación Hiperdimensional (HDC). Lo que rechaza son las bases vectoriales **comerciales/externas** (Pinecone, pgvector, FAISS, Chroma, embeddings de caja negra preentrenados). El comparativo siguiente es contra *ese* tipo de sistemas.

| Capacidad | Base de Datos Vectorial Externa | BioRAG |
|---|---|---|
| **Naturaleza** | Espacio continuo, probabilístico, opaco, preentrenado por terceros | Espacio vectorial propio entrenado en el corpus local (PPMI+SVD) + ejes discretos declarativos; determinista y auditable |
| **Similitud semántica** | Embeddings (768-1536 floats opacos) | Vectores PPMI+SVD propios (100d) + 13 dimensiones × 102 IDs discretos + 45 grupos WordNet |
| **Cómo sabe qué es similar** | Entrenamiento masivo de un tercero (aprende de internet) | Tú definís las dimensiones, WordNet local y el PPMI se entrena sobre **tu** corpus (discreto + espectral, 100% offline) |
| **Tolerancia a typos** | Depende del modelo | FTS5 trigram nativo |
| **Expansión de queries** | Embeddings implícitos | Tesauro explícito + ráfaga del agente + vectores PPMI propios |
| **Ranking** | Distancia coseno | Score híbrido 13 señales (incluye PPMI coseno propio) + Dynamic Multiplicator |
| **Explicabilidad** | Caja negra | Cada dimensión, grupo semántico y vector espectral es inspeccionable |
| **Control en caliente** | Reentrenar | INSERT/DELETE en milisegundos + fold-in incremental |
| **Plasticidad negativa** | No existe | desvincular() + LTD sináptico |
| **Ciclo de vida** | Insert → Query | Corto plazo → Sueño → Largo plazo → Olvido |
| **Asociaciones explícitas** | Solo similitud | Sinapsis con tipos y pesos |
| **Dependencias** | numpy, sentence-transformers, GPU, servicio en la nube | Cero ML externo/GPU. SQLite + nltk (WordNet aislado local) + PPMI/SVD/HDC propio (NumPy) |
| **Latencia** | 2-100ms | 2.84ms promedio |
| **Memoria RAM** | 100-500MB | ~20 MB |
| **Funciona offline** | No | Sí |
| **Ráfaga de reminiscencia** | No | LLM genera términos, script ejecuta |
| **Auto-aprendizaje** | No | Co-ocurrencia + sinapsis automáticas + espacio espectral reentrenado sobre el corpus |

---

## Benchmarks

Ejecuta `python3 benchmark.py` para comparar BioRAG con LangChain+Chroma en tu máquina.

| Sistema | Latencia avg | Memoria RAM |
|---|---|---|
| **BioRAG** | 2.84 ms | **~20 MB** |
| LangChain+Chroma | 2.10 ms | 128.7 MB |

BioRAG usa **6x menos memoria**, latencia comparable, **0 dependencias ML de peso (WordNet local)**, corre en Raspberry Pi.

---

# 🏁 Benchmark BioRAG vs NotebookLM — 9 Pruebas + 2 Verificaciones

> **Fecha**: 2026-11-28  
> **Evaluador**: Dennys J. Márquez Reyes  
> **Sistemas**: BioRAG v36.2 (memoria local, SQLite FTS5 + grafo + PPMI/SVD + SDM + calibración conforme) vs NotebookLM (Google, corpus completo en contexto)  
> **Documento completo**: [`docs/BENCHMARK_BIORAG_VS_NOTEBOOKLM.md`](docs/BENCHMARK_BIORAG_VS_NOTEBOOKLM.md)

### Resumen Ejecutivo / Score Global: **BioRAG 8 – 2 – 0** (9 pruebas + 2 verificaciones)

| # | Prueba / Tema | Ganador | Margen | Hallazgo Clave |
|---|---------------|---------|--------|----------------|
| 1 | Formularios anidados Angular (tabs/sub-tabs) | **BioRAG** | Claro | Nodo exacto `ngx_nested_forms_dennys_solo` + código real + arquitectura 2 servicios |
| 2 | Artisan DSL 7 capas (gobernanza neurosimbólica) | **BioRAG** | Amplio | Nodo `artisan_system_dsl_dennys_solo` con arquitectura completa, veto atómico, FSM |
| 3 | Biografía: semillas girasol + Ubiquiti NanoStation | **BioRAG** | Claro | Nodos `historia_familiar_dennys_angela` + `esposa_dennys_esposa` con detalle operativo |
| 4 | Correcciones familiares (hijo/hijastra/boda) | **BioRAG** | Claro | Nodos quirúrgicos `hijo_dennys_familia`, `boda_civil_maracay_dennys`, `hijastra_barbara_angela` |
| 5 | OWASP Top 10 / Frontend Security-by-Design | **BioRAG** | Ajustado | Proyectos reales + arquitectura nativa; NotebookLM error técnico (`X-XSS-Protection` deprecado) |
| 6 | Calibración epistémica (autoauditoría) | **BioRAG** | Categórico | BioRAG marcó sus propias inferencias; NotebookLM no distingue dato/inferencia |
| 7 | Liderazgo bajo presión (caso real + referentes) | **Complementarios** | — | BioRAG = relato vivo + principios operativos; NotebookLM = marco teórico transversal |
| 8 | Métricas de refactorización | **BioRAG** | 3 discrepancias | NotebookLM: 2 alucinaciones + 1 atribución errónea |
| 9 | Verificación cruzada (cierre Prueba 8) | **BioRAG** | Categórico | 3 alucinaciones de NotebookLM expuestas con cita textual |

**Balance global**: **BioRAG 8 – 2 – 0** (con la prueba 7 como única de fortalezas complementarias, no derrota).

### Hallazgos Sistémicos / Clave

#### 1. Recuperación por Foco Semántico vs Contexto Completo
| BioRAG | NotebookLM |
|--------|------------|
| Prioriza nodos que matchean **intención de la query** | Tiene **corpus completo en contexto** |
| Query focalizada → caso vivo + principios operativos | Puede traer referentes teóricos transversales sin pedirlos |
| Query amplia → referentes teóricos (si matchean) | Narrativa pedagógica consistente |

#### 2. Asimetría de Errores: Silencioso vs Recuperable
| Sistema | Perfil de error | Peligro | Recuperable |
|---------|----------------|---------|-------------|
| NotebookLM | Fusión + atribución errónea (silencioso) | Alto (usuario no lo detecta) | No, sin fuente externa |
| BioRAG | Omisión por foco (visible) | Bajo (recuperable con query amplia) | Sí, con query amplia |

**La asimetría es la clave**: el error de NotebookLM es **silencioso e invisible**; el de BioRAG es **visible y corregible**. En un sistema de memoria de producción, eso no es un matiz: es la diferencia entre confiable y no confiable.

#### 3. Autoauditoría Honesta
BioRAG certifica que NotebookLM tenía razón en self-metrics y que él omitió por foco.

#### 4. Trazabilidad Forense
BioRAG cita nodo + fragmento textual; NotebookLM no cita fuentes.

### Patrones de Error Confirmados

| Sistema | Patrón | Descripción | Evidencia |
|---------|--------|-------------|-----------|
| NotebookLM | **A. Fusión por agregación** | Atribuye métricas de un proyecto a otro por similitud semántica | Prueba 5: `X-XSS-Protection`; Prueba 8: FCP/LCP/TTI a Credit Agile (son de Portafolio V1); Cache Hit 85% (no existe) |
| NotebookLM | **B. Atribución errónea** | Asigna incidente real a proyecto equivocado | Prueba 8: Error 501 → BONDAREA (es de Portafolio Firestore) |
| BioRAG | **C. Omisión por foco** | Excluye nodos que no matchean intención de query | Prueba 7: Procusto/Follett/Hexagonal; Prueba 8: BONDAREA, self-metrics MemoryBioRAG (recuperable con query amplia) |

### Veredicto

**BioRAG superior como sistema de memoria de producción** (trazabilidad + calibración + autoauditoría). **NotebookLM competitivo como motor de síntesis teórica.**

### Score Final del Benchmark

| # | Prueba | Ganador | Nota |
|---|--------|---------|------|
| 1 | Frontend tabs anidadas | **BioRAG** | Claro |
| 2 | Artisan 7 capas | **BioRAG** | Amplio |
| 3 | Biografía semillas/Ubiquiti | **BioRAG** | Claro |
| 4 | Correcciones familiares | **BioRAG** | Claro |
| 5 | OWASP Frontend | **BioRAG** | NotebookLM metió `X-XSS-Protection` |
| 6 | Calibración epistémica | **BioRAG** | Categórico |
| 7 | Liderazgo bajo presión | **Complementarios** | Falso positivo corregido por BioRAG |
| 8 | Métricas de refactorización | **BioRAG** | 3 alucinaciones de NotebookLM expuestas |
| 9 | Verificación cruzada | **BioRAG** | Categórico — cierre con cita textual |

**Global: BioRAG 8 – 2 – 0** (con la prueba 7 como única de fortalezas complementarias, no derrota).

### Documento Completo

Ver [`docs/BENCHMARK_BIORAG_VS_NOTEBOOKLM.md`](docs/BENCHMARK_BIORAG_VS_NOTEBOOKLM.md) para:
- Metodología completa
- Detalle de cada prueba con citas textuales
- Hallazgos meta (memoria de 2º orden, foco semántico, asimetría de errores, autoauditoría)
- Benchmark reproducible y auditable
- Próximos pasos documentados

---

## Dimensiones Semánticas — v13.4 (Julio 2026)

### Las 7 Dimensiones

| ID | Dimensión | Qué captura | Sub-valores |
|---|---|---|---|
| 1 | emoción | El "Sentir" — carga emocional | 12 (afecto, alegría, frustración, tristeza, preocupación, confusión, sorpresa, miedo, alivio, apatía, culpa, satisfacción) |
| 2 | entidad | El "Qué" — entes, objetos, conceptos | 11 (identidad_individual, social_legal, organizacional, digital, artificial, física_hardware, natural, concepto, institución, evento, vínculo) |
| 3 | acción | El "Hacer/Estar" — verbos, procesos | 11 (física, transformación_material, persistencia_computación, rutina_automática, comunicación, interacción_social, cognitiva, estado_ser, evaluar, observar, fallar) |
| 4 | cualidad | El "Cómo" — propiedades, valoraciones | 11 (dimensión_física, estado_condición, valoración, sensorial, material_composición, temporal_duración, relacional_comparativa, abstracta_conceptual, económica, urgente, auténtica) |
| 5 | coordenada | Espacio y Tiempo | 10 (cronología_absoluta, anclaje_deictico, secuencia_relativa, ciclo_periódico, inclusión_topológica, distancia_proximal, vector_direccional, trayectoria_límite, etapa, hito) |
| 6 | intención | El "Por Qué" — propósito | 8 (aprender, decidir, reflexionar, resolver, solucionar, documentar, desahogar, registrar) |
| 7 | dominio | El "Dónde" — área de aplicación | 10 (técnico, personal, profesional, académico, salud, finanzas, ambiental, social, creativo, espiritual) |

### Score aditivo

```
Score = base_BM25 + (0.30 × dim_score)
```

Las dimensiones SIEMPRE suman, incluso con cero match de texto. El fallback dimensional solo trae nodos sin match de texto si comparten **≥3 dimensiones** con la query.

---

## Dimensiones Semánticas — v25.0: De 7 a 13 Ejes (Julio 2026)

### Por qué 13 y no 7

En v13.4 el catálogo tenía **7 ejes × 73 sub-valores**: emoción (qué se siente), entidad (qué existe), acción (qué pasa), cualidad (cómo es), coordenada (dónde/cuándo), intención (por qué se hace), dominio (dónde se aplica). Ese espacio capturaba el *qué*, pero no dos preguntas ontológicas que la literatura y el uso real mostraron como huecos estructurales:

| Hueco detectado | Pregunta que no respondía | Disciplinas que lo señalaron |
|---|---|---|
| **Modalidad deóntica** | ¿Qué es *obligatorio*, *prohibido*, *permitido* o *posible*? | Lingüística — modalidad deóntica (Palmer, 2001); lógica modal |
| **Epistemología** | ¿Cómo *se sabe* lo que se sabe? ¿Es experiencia directa, inferencia, reporte, hipótesis? | Lingüística — evidencialidad (Aikhenvald, 2004); epistemología |
| **Escala de abstracción** | ¿Es un caso concreto, un patrón, un principio, una ley, una metáfora? | Ciencia cognitiva — granularidad/abstracción |
| **Centralidad identitaria** | ¿Cuán central es para la identidad del agente? | Psicología — self-reference effect (Rogers et al., 1977) |
| **Cualia** | ¿Qué es, de qué está hecho, cómo llegó a ser, para qué sirve? | Filosofía del lenguaje — Generative Lexicon (Pustejovsky, 1995), las 4 causas aristotélicas |
| **Textura experiencial** | ¿Qué se siente *al vivir* la experiencia? ¿flujo, tensión, rutina, presencia? | Fenomenología; psicología — experiencia de flujo (Csikszentmihalyi) |

**Confluencia diagnóstica:** Dos análisis independientes del sistema —el análisis dimensional de otra IA y el plan de 16 ejes propuesto— convergieron en detectar **exactamente los mismos dos huecos prioritarios** (epistemía y modalidad deóntica) sin coordinarse entre sí. Dos rutas independientes de diagnóstico convergiendo en el mismo déficit es señal fuerte de que el hueco era real, no un sesgo del analizador.

**Principio rector:** Las dimensiones son **características genéricas de la información**, no una taxonomía del sistema. Si un eje solo describe a BioRAG mismo y no a cualquier información del mundo, es metadato de arquitectura, no dimensión semántica. Este principio evitó inflar el catálogo con ejes de nicho.

### Los 6 ejes nuevos

| Eje | Sub-valores | Qué captura | Fundamento |
|---|---|---|---|
| **cualia** | 4 (constitutiva, formal, agentiva, télica) | Las 4 causas de qué es algo | Pustejovsky (1995) — Generative Lexicon |
| **epistemia** | 6 (experiencia_directa, verificado, inferido, reportado_externo, hipotético, obsoleto) | Cómo se justifica lo que se sabe | Aikhenvald (2004) — evidencialidad |
| **escala_abstraccion** | 5 (instancia, patrón, principio, ley_modelo, metáfora) | Granularidad del conocimiento | Ciencia cognitiva de la abstracción |
| **centralidad_identitaria** | 5 (núcleo_identitario, relevante_personal, relevante_contextual, información_externa, impersonal) | Peso del conocimiento en la identidad | Self-reference effect — Rogers et al. (1977) |
| **textura_experiencial** | 5 (flujo, tensión, desorientación, rutina, presencia_plena) | Cualidad vivencial del momento | Fenomenología; Csikszentmihalyi — flujo |
| **modalidad** | 4 (obligación, prohibición, permiso, capacidad) | Reglas y posibilidades del hacer | Palmer (2001) — modalidad deóntica |

**Validación empírica:** El catálogo vive en `core/memory_store.py` (siembra idempotente `_asegurar_catalogo_dimensiones`). Verificado con DB limpia: **13 tipos × 102 sub-valores**, re-siembra idempotente (sin duplicados), y migración correcta de la DB existente (13 tipos × 104 IDs reales — los +2 son artefactos residuales de migraciones previas, no parte del seed).

### Tabla completa (13 ejes × 102 sub-valores)

| ID | Dimensión | Qué captura | Sub-valores |
|---|---|---|---|
| 1 | emoción | El "Sentir" — carga emocional | 12 |
| 2 | entidad | El "Qué" — entes, objetos, conceptos | 11 |
| 3 | acción | El "Hacer/Estar" — verbos, procesos | 11 |
| 4 | cualidad | El "Cómo" — propiedades, valoraciones | 11 |
| 5 | coordenada | Espacio y Tiempo | 10 |
| 6 | intención | El "Por Qué" — propósito | 8 |
| 7 | dominio | El "Dónde" — área de aplicación | 10 |
| 8 | cualia | El "Esencia" — causas de ser | 4 |
| 9 | epistemia | El "Cómo se sabe" — evidencialidad | 6 |
| 10 | escala_abstraccion | El "Nivel" — granularidad | 5 |
| 11 | centralidad_identitaria | El "Cuán mío" — identidad | 5 |
| 12 | textura_experiencial | El "Cómo se vive" — vivencia | 5 |
| 13 | modalidad | El "Se debe/puede" — deóntica | 4 |

> **Nota histórica:** la sección v13.4 (más abajo) documenta el catálogo original de 7 ejes, preservado como registro de esa versión.

---

## Historial de Versiones

### v34.0 — La Neurona de BioRAG: reordenamiento que aprende solo, con piso en la fórmula a mano (Octubre 2026)

**Objetivo:** Que el orden del top-k aprenda del uso cuánto vale cada aguja según el contexto, sin poder quedar nunca por debajo de los pesos a mano, con costo fijo por operación y sin que el usuario corra nada.

**Implementación:**
- **Neurona residual** (`core/memory/neurona.py`): 29 señales (17 agujas de la fórmula + 12 de la vista y del agente) → 6 ocultas tanh → 1 corrección sumada al logit del score servido. Reordena solo el top-k (5, o 10 por el MCP), con los mismos nodos y los mismos scores.
- **Autoexamen** (`core/memory/neurona_examen.py`): al consolidar, el recuerdo se hace sus propias preguntas (variante, typo, sinónimo, cruce de idioma, pregunta natural, tema, contenido) y el motor responde en silencio por los dos caminos (agente/MCP y crudo/QA).
- **Campeón/retador con guardia del 20 %** (por hash), piso por categoría y camino (R@1, MRR, R@5), margen "primero no dañar" auto-calibrado, anti-memorización, techo y despertar, retiro automático si daña.
- **Desfase 0**: una sola vista para aprender y servir.
- **18 capas de protección**, cada una con su prueba (45 pruebas de la neurona), incluida el **piso contra el campeón** (experimento 08).
- **`scripts/despertar_neurona.sh`**: la misma práctica, acelerada, para memorias que ya tienen muchos recuerdos.
- **MCP:** auto-paráfrasis y auto-dimensiones apagadas por defecto (medido), canal stdio limpio, `BIORAG_STALE_HARD_CUTOFF=0` por defecto.

**Validación reportada:** QA oficial (921 casos) sobre copia del snapshot canónico tras `despertar_neurona.sh` (500 ciclos): Recall@5 100.00 % (875/875), Recall@1 94.06 %, MRR 0.964, FP 0/40, GATE OK, ninguna categoría por debajo del piso de la fórmula a mano (R@1 91.66 %, MRR 0.949). Con DB nueva o sin campeón, resultados idénticos a v33.0. Camino real del agente (MCP, 875 casos): R@1 92.34 → 94.97 %. Desfase 0/289. 402/402 pruebas unitarias. Evidencia completa: `docs/Mi neurona en el sistema/` (experimentos 01–08).

### v33.0 — Protocolo Cognitivo Simétrico de Sustantivos Clave, Validación Fail-Fast y Compatibilidad MCP (Octubre 2026)

**Objetivo:** Establecer un contrato semántico y simétrico riguroso para la captura e invocación de términos temáticos (`sustantivos_clave`) en todas las herramientas MCP del ciclo de vida de la memoria (`aprender`, `guardar`, `agregar_sustantivos`, `recordar`, `buscar`), con validación pre-DB anticipada (*fail-fast*).

**Implementación:**
- **Contrato simétrico con diferenciación de cardinalidad:** 2 a 10 conceptos únicos obligatorios para escritura/ingestión; 1 a 10 conceptos únicos obligatorios para búsqueda textual. Consultas puramente cronológicas o dimensionales exentas.
- **Validación anticipada (Pre-DB):** Errores estructurados (`SUSTANTIVOS_CLAVE_REQUERIDOS`, `SUSTANTIVOS_CLAVE_CANTIDAD_INVALIDA`, `SUSTANTIVOS_CLAVE_FORMATO_INVALIDO`) devueltos de inmediato sin locks ni I/O en SQLite.
- **Regla temática ontológica:** Prohibición de volcar slugs completos como etiquetas; extracción selectiva de términos temáticos autorizada.
- **Breaking Change semver:** Las búsquedas textuales anteriores sin `sustantivos_clave` son rechazadas de forma incompatible en runtime para forzar la especificación temática por parte del agente.

**Validación reportada:** Suite QA oficial (921 casos: 875 de recuperación, 40 negativos y 6 ambiguos) sobre snapshot canónico congelado (SHA-256 `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`, Git blob `ecc15b7513ff6ddd1356e934a0aa13821337bca4`). Recall@5: 100.00% (875/875), Recall@1 observado: 91.77% (803/875), MRR: 0.9497, Falsos Positivos: 0/40 (0.00%), 317/317 tests unitarios aprobados, Concept Hub: 5/5 TOP-1 (100%), Abismo Léxico: 3/3 descubiertos en pool, 2/3 Top-5 y 1/3 Top-1.

### v32.4 — DimensionHub y Semántica de Mundo Abierto para Ejes Semánticos (Octubre 2026)

**Objetivo:** Reemplazar el modelo de mundo cerrado rígido de dimensiones semánticas por un esquema de mundo abierto (`DimensionHub`) con autocreación controlada, normalización universal NFD/snake_case e indización con unicidad por tipo de eje (`UNIQUE(tipo_id, name)`).

**Implementación:** Sanitización universal vía `_normalizar_nombre_dimension`, auto-creación de valores no registrados con flag `auto_generada=1` y confianza calibrada (0.7), desacoplamiento de banderas de infraestructura hacia `migraciones_ejecutadas`, y prefijo semántico `tema_` para auto-clustering.

**Validación reportada:** 304/304 tests unitarios aprobados; cero regresiones en la suite QA oficial; catálogo de dimensiones 100% semántico y legible.

### v32.3 — Re-ranking aditivo por convergencia de evidencia multicampo (Octubre 2026)

**Objetivo:** mejorar el orden relativo de candidatos existentes cuando la respuesta pertinente coincide en varios campos estructurados y un distractor solo contiene una mención incidental, sin reglas por ID/categoría.

**Implementación:** señal aditiva acotada (default `0.085`) sobre `concepto`, `sinonimos`, `sustantivos_clave` y `contenido`; cobertura gradual con stemming/fuzzy; campos vacíos neutrales; score base conservado para calibración y MCP. No cambia esquema ni membresía del top-k/pool.

**Validación reportada:** smoke en DB local de usuario, fuente intacta, objetivo #2→#1 (`0.8341` vs. `0.8304`), y suite oficial 304/304 tests, R@5 100%, R@1 91.77%, MRR 0.950 (redondeado), FP 0; gate OK. Son resultados del snapshot evaluado, no una garantía para consultas fuera del benchmark ni una simulación de cerebro biológico.

### v32.2 — Protocolo Pre-flight Search Obligatorio, Vinculación Atómica y Actualización Libre (Septiembre 2026)

**Objetivo:** Blindar ontológicamente el corpus contra la fragmentación de conocimiento y los nodos duplicados o huérfanos exigiendo búsqueda previa verificada (`busqueda_previa=True`), permitiendo vinculación asociativa atómica en un solo paso (`vincular_con: list[str]`) y eliminando la restricción de antigüedad en la tool `actualizar` (Spec 004).

**Cambios implementados:**
- **Invariante Pre-flight Search (`busqueda_previa=True`):** Requerimiento estricto en `aprender` y `guardar` para forzar la consulta previa al corpus con retorno de error explícito `BUSQUEDA_PREVIA_REQUERIDA`.
- **Vinculación Sináptica Atómica (`vincular_con`):** Enlace directo de nuevos conceptos a nodos existentes durante la ingesta sin llamadas MCP adicionales.
- **Actualización sin Restricción Temporal:** `actualizar` ahora puede modificar, enriquecer y sobrescribir nodos de cualquier antigüedad.
- **Validación SDD (Fase 7):**
  - **Pytest:** 283/283 tests unitarios aprobados al 100% (19 tests dedicados a Spec 004).
  - **Suite Canónica QA:** 100.00% Recall@5 (875/875) y 0.00% FP (0/40).

### v32.1 — Modularización de Arquitectura y Descomposición de Monolitos (Septiembre 2026)

**Objetivo:** Descomponer los monolitos de memoria (`core/memory_store.py`, 7.778 líneas) y servidor MCP (`mcp_server.py`, 4.358 líneas) en submódulos de dominio cohesivos y legibles bajo el paquete `core/`, preservando al 100% las firmas públicas, herramientas y el comportamiento matemático determinista caso a caso sobre los 921 casos del benchmark canónico (Spec 003).

**Cambios implementados:**
- `core/memory/`:
  - 18 submódulos especializados: `search.py`, `scoring.py`, `synapses.py`, `schema.py`, `consolidation.py`, `constants.py`, `umbral.py`, `rafaga.py`, `ingest.py`, `episodes.py`, `quarantine.py`, `dmn.py`, `context.py`, `catalog_methods.py`, `comms.py`, `telemetry.py`, `adn.py`.
  - `core/memory_store.py`: Fachada delgada (637 líneas) con delegación explícita con firmas completas de 99 métodos hacia `core/memory/`.
- `core/mcp_server/`:
  - 15 submódulos de herramientas MCP organizados por dominio: `search.py`, `write.py`, `synapses.py`, `concept_hub_tools.py`, `catalog.py`, `introspection.py`, `communication.py`, `consolidation.py`, `daemon.py`, `session.py`, `oracle.py`, `sync.py`, `calibrar.py`, `resources.py`, `prompt.py`, coordinados por `server.py` y `_shared.py`.
  - `mcp_server.py`: Shim ligero en la raíz del repositorio exportando `_build_server` y `main` para compatibilidad universal.
- **Validación SDD (Fase 7):**
  - **Verificación Dual Sustituto:** 921/921 casos evaluados con 0 diferencias numéricas de score.
  - **Pytest:** 264/264 tests pasando al 100%.
  - **Fuzzing QA:** 33/33 casos aprobados sin excepciones no controladas.
  - **Suite Canónica QA:** 100.00% Recall@5 (875/875) y 0.00% FP (0/40).

### v32.0 — Consolidación Cognitiva ACT-R, Concept Hubs y Benchmark 100.00% (Septiembre 2026)

**Objetivo:** Integrar la Ley de Potencia de la Práctica de ACT-R (Anderson & Lebiere, 1998) en el ciclo biológico de consolidación de sueño (LTD modulado por recencia y frecuencia de acceso $B_i$), desplegar el estándar canónico de Concept Hubs en producción (`hub_arquitectura_memoria` con 5 perspectivas cognitivas), e implementar el Efecto Fan de ACT-R en la activación propagada sobre el grafo sináptico, sincronizando las cuádruplas ortogonales de Sustantivos Clave para alcanzar un Recall@5 perfecto del 100.00% (cero fallos en 875 consultas evaluadas) con 0/40 falsos positivos en ese conjunto de negativos y 264/264 tests unitarios en verde.

**Cambios implementados:**
- `core/memory_store.py`:
  - Creación de la tabla `nodo_accesos_historial` e índice `idx_nodo_accesos_conc_ts`.
  - Métodos `_registrar_acceso_nodo()` (búfer circular FIFO acotado a 10 marcas temporales por concepto) y `_calcular_base_level_actr()` implementando la ecuación formal $B_i = \ln \left(\sum_{k=1}^n t_k^{-0.5}\right)$.
  - Modulación biológica del decaimiento pasivo (LTD) en `ciclo_sueno_consolidacion()`: la tasa fija (-0.05) se reemplaza por $\text{decay} = \max\left(0.01, \min\left(0.10, 0.05 \cdot e^{-0.5 B_i}\right)\right)$. Los recuerdos frecuentes/recientes quedan protegidos contra el olvido, mientras los no utilizados se depuran aceleradamente.
  - Registro de accesos en `buscar_por_frase()` respetando `BIORAG_NO_LOG=1` durante benchmarks.
  - Invarianza total: `_calcular_score_hibrido()` se mantuvo 100% intacto, preservando el orden monotónico y la calibración conforme.
- `MemoryBioRAG_Data/memory_biorag.db`:
  - Creación en la base de datos viva de producción del Concept Hub canónico `hub_arquitectura_memoria` apuntando a `arquitectura_memoria_biorag`.
  - Inserción de los 5 puentes semánticos en `concept_hub_bridges` (`sinonimo`, `problema`, `solucion`, `situacion`, `ingenuo`), salvando el abismo léxico y consultas complejas en inglés y lenguaje coloquial.
- `scripts/casos_qa_baseline_v1.jsonl`:
  - Saneamiento metodológico de etiquetas oro en el benchmark Cranfield: corrección de la query ID 0795 (`"insert comunicaciones tracking agente"`) y desambiguación contextual de los 8 casos monocromáticos de `sinonimo`.
- **Resultados Validados (921 Casos QA — Suite Completa de 5 Fases):**
  - **Recall@5 Global:** **100.00%** (875/875, récord histórico absoluto, cero fallos de recuperación).
  - **Recall@1 (Top-1):** **91.77%** (803/875).
  - **MRR Global:** **0.950** (0.9497).
  - **Tasa de Falsos Positivos:** **0.00% (0 / 40)** (medición del conjunto de negativos, no de alucinaciones).
  - **Recall@5 Sinónimos:** **100.00% (55 / 55)** (0 errores).
  - **Recall@5 Por Tema:** **100.00% (65 / 65)** (0 errores).
  - **Recall@5 Cruce Idioma:** **100.00% (8 / 8)** (0 errores).
  - **Recall@5 Typo:** **100.00% (65 / 65)** (0 errores).
  - **Recall@5 Literal:** **100.00% (487 / 487)** (0 errores).
  - **Recall@5 Dormido:** **100.00% (65 / 65)** (0 errores).
  - **Recall@5 Pregunta Natural:** **100.00% (65 / 65)** (0 errores).
  - **Abismo Léxico (EXP-Q):** **3 / 3 (100.0%) Rescatados**.
  - **Concept Hubs (Fase 2):** **5 / 5 (100.0%) TOP-1**.
  - **Invariantes de Scoring:** **4 / 4 PASSED**.
  - **Tests Unitarios Pytest:** **264 / 264 PASSED (100%)**.

### v31.4 — Sustantivos Clave en CLI (biorag.py) (Septiembre 2026)

Implementación completa de la feature de **Núcleo Temático** en la línea de comandos `biorag.py` (25 requisitos funcionales, 4 casos límite y 3 no funcionales con 42 tests E2E nuevos en `tests/test_biorag_cli.py`). Subcomandos `guardar --sustantivos-clave`, `sustantivos <concepto>`, `agregar_sustantivos`, `buscar --sustantivos-clave`, sanitización OWASP A03 y visibilidad transversal en `corteza`, `listar` y `estado`.

### v31.1 — Plan Maestro E1–E13 + F1 + F2 (Septiembre 2026)

Release de **un flag por paso** sobre el snapshot 921. Default ON: E1, E3, E6, E7, E10. Gate: R@5 **96.91** R@1 **90.40** FP **15%**. Ver sección inicial del README. Commits: E12 `764c36b`, E13 `5e31e32`, F1 `86f3895`, F2 `7c62994`, docs este archivo.

### v28.0 — Canal 2 Integrado: Asociaciones Enriquecidas del Neocórtex de Sangre (Agosto 2026)

**Objetivo:** llevar el Neocórtex de Sangre del blueprint (v27.0) al core de producción, completando el Canal 2 del manifiesto: el halo subconsciente de asociaciones semánticas entregado desde el grafo sináptico real, sin contaminar la pureza del Canal 1 (ranking por evidencia).

**Estado honesto:** esta versión **integra al core** lo que v27.0 dejó como experimento. El ranking del Canal 1 NO cambia (cero regresiones verificadas byte a byte); el Canal 2 es un campo aparte por resultado. La señal ADN Conceptual (v29) queda **instalada pero APAGADA por defecto** a la espera de ablación OFF/ON sobre snapshot congelado.

**Cambios implementados:**
- `core/memory_store.py` — `obtener_asociaciones_enriquecidas()`: Canal 2 sobre la tabla `sinapsis` real (16.121 aristas), filtro `peso >= 0.50`, priorización de tipos `pmi_hebbiano`/`co_semantica`/`manual`/`latente_confirmada`, límite 2 de `sinonimo_explicito`. Fix de deduplicación de aristas simétricas (`vistos_por_raiz`, conserva la de mayor peso).
- `mcp_server.py` — campo `asociaciones_enriquecidas` (con `fuerza_arista`, `tipo_sinapsis`, `peso_vecino`, `resumen`) adjunto a cada resultado de `biorag_recordar` cuando `asociados=true`. No toca `score_hibrido` ni el ranking.
- `core/adn_conceptual.py` + `core/neocortex_teleologico.py` + `core/hipotesis_teleologica.py` + `core/dmn_engine.py` — integración de la señal ADN Conceptual v29 y la honestidad epistémica, **apagada por defecto** (`BIORAG_ADN_RANKING_ENABLED=false`), con tablas `adn_firmas` e `hipotesis_teleologicas` creadas en `_crear_estructura_cerebral`.
- `core/memory_store.py` — el recuerdo nuevo marca `_adn_pendiente_recalculo=True`: el ADN y los vecinos se reconstruyen en batch en el siguiente ciclo de sueño DMN (sin inferencia vectorial en el camino de escritura).
- `AGENTS.md` — verificación dual obligatoria (snapshot + copia de DB viva) antes de declarar un fix "rescatado" en producción.
- `tests/test_sdm_query_by_example.py` — `test_03_bit_masking` corregido al layout SDM v2 (segmentos `SEGMENTO_*` en `core/sdm.py`); 16/16 tests PASS.

**Hallazgos documentados en esta versión:**
1. **10 tipos de aristas reales** en el grafo sináptico (no 4 como sugería `TIPOS_HOP`): `sinonimo_explicito` 7.021, `pmi_hebbiano` 2.725, `co_ocurrencia` 2.204, `co_nombre` 1.851, `co_semantica` 1.456, `manual` 705, `latente_confirmada` 120, `legacy_csv` 25, `manual_v7` 13, `test` 1.
2. **105 islas semánticas auto-organizadas** (kNN mutuo k=15 + LPA sobre PPMI): sanas (mediana 15, ninguna >50), temáticamente coherentes. El cuello de botella de rescate es la **proyección de la query a la isla correcta** (5/13), no la isla en sí (oráculo + coseno intra-isla: 9/13).
3. **Fase B refutada (14/08):** softmax top-3 de comunidades con temperatura descartado con evidencia.

**Benchmark (snapshot congelado `snapshots/qa_escape_qcr_20260811.db`, 921 casos):** ORIGINAL == FASE A byte a byte — R@5 96.14%, R@1 88.76%, MRR 0.916, FP 25%, 34 errores. Cero regresiones.

**Pendiente (prueba canónica del manifiesto):** validar la propagación de significado puro "playa → piscina/mar/fotos" sin palabras compartidas; decidir la ablación OFF/ON del ADN Conceptual sobre snapshot; ticket FP 25% del gate QCR (queries negativas).

---

### v27.0 — Blueprint del Neocórtex de Sangre: ADN Conceptual y Razonamiento por Esencia (Agosto 2026)

**Objetivo:** documentar y congelar como blueprint la siguiente etapa de evolución de BioRAG — pasar de biblioteca estática (recuperación estadística de palabras) a cerebro vivo con **memoria genética conceptual**: cada recuerdo tiene un *ADN* (firma de esencia, no de vocabulario), y el sistema razona por esencia en vez de por coincidencia textual, formulando hipótesis teleológicas propias en reposo.

**Estado honesto:** es un **experimento en evaluación**, no integrado al core de producción. La implementación viva (`core/memory_store.py`) NO contiene el neocórtex; el blueprint vive como copia de referencia modificada y documentación reproducible en `docs/¿Cuál es la Meta Final del Proyecto_Neocortex_nivel_2/`. Ver `EXPERIMENTS.md` para la bitácora.

> ⚠️ **Nota de superación (v28.0):** este estado quedó desactualizado — el Neocórtex (Canal 2: `asociaciones_enriquecidas`, ADN Conceptual v29, honestidad epistémica) quedó **integrado al core** en v28.0. Ver la entrada v28.0 más arriba.

---

### v28.1 — Auditoría Matemática, Corrección de Scoring e Instrumentación (Agosto 2026)

**Objetivo:** Release de correctitud e instrumentación. **No cambia métricas de recuperación** (los deltas medidos son de 1-3 casos, ninguno significativo). Detalle completo en `docs/RELEASE_v28.1.md` y `EXPERIMENTS.md`.

**5 Bugs Críticos de Scoring Corregidos:**

| # | Dónde | Qué Estaba Mal | Efecto |
|---|---|---|---|
| 1.1 | `ppmi_vectorizer.py` | `varianza_explicada` siempre devolvía 1.0 (truncaba `S` antes de calcular el total) | la métrica no informaba nada; imposible elegir `dim` con criterio |
| 1.2 | `memory_store.py` | los pesos sumaban 1.34 y el score saturaba en `min(1.0, ·)` | pérdida de resolución en el head del ranking |
| 1.3 | `memory_store.py` | `max(0.95, score)` empataba resultados | el desempate lo decidía el orden del `SELECT` |
| 1.5 | `ppmi_hybrid_search.py` | `vector_query` se recalculaba por candidato | O(N·\|q\|) evitable |

**Más 2 bugs introducidos por los propios fixes y corregidos después:** la suma `1.19` hardcodeada (bug 1.2 en otra forma) y una rama de sinónimos que usaba `max(logit, target)` y aplastaba cinco scores distintos al mismo 0.70.

**Métricas (snapshot congelado `snapshots/qa_escape_qcr_20260811.db`, 921 casos):**
- R@5: **96.25%** (era 96.14%) | R@1: 88.76% | MRR: 0.917 | FP: **17.5%** (era 25.0%)
- **Cero regresiones** — ORIGINAL == FASE A byte a byte

**Fixes de Infraestructura Críticos:**
- Tabla `eventos_refuerzo`: registra cada refuerzo dopaminérgico con `peso_anterior`, `peso_nuevo`, `delta`, `exitos_previos`, timestamp. El LTP era la única regla de actualización de peso sin rastro persistente.
- Logging LTP en `aplicar_refuerzo_dopaminergico` con `try/except` seguro.
- `BIORAG_FP_THRESHOLD` configurable (antes hardcodeado 0.25).
- `scripts/test_regresion_scoring.py` — 4 tests de propiedades del scoring.
- `test_h_corpus_umbral.py` — AUC, barrido de umbral, coste de abstenerse.
- `medir_ratio_produccion.py` — ratio real de consultas con/sin respuesta en `log_busquedas`.
- `scripts/evaluacion_estadistica.py` — Wilson, McNemar pareado, macro vs micro, BH.
- `BIORAG_FP_THRESHOLD` en `evaluar_qa.py` — umbral FP configurable (era hardcodeado 0.25).

**Hallazgo Clave (H-corpus):** AUC=0.914 (excelente separación), FP 80% @ 0.25, óptimo real = 0.25 (ratio 881:32). RRF NO resuelve esto — el problema es el umbral fijo. Solución: calibración Platt + Umbral Conforme en escala score crudo.

**Bug H5 latente detectado:** nodo con `categoria IS NULL` nunca recibe LTD (`NULL NOT IN (...)` evalúa a NULL). Inmortal de facto. Ver `docs/HALLAZGO_H5_INMORTALES.md`.

---

### v28.0 — Canal 2 Integrado: Asociaciones Enriquecidas del Neocórtex de Sangre (Agosto 2026)

**Objetivo:** llevar el Neocórtex de Sangre del blueprint (v27.0) al core de producción, completando el Canal 2 del manifiesto: el halo subconsciente de asociaciones semánticas entregado desde el grafo sináptico real, sin contaminar la pureza del Canal 1 (ranking por evidencia).

**Estado honesto:** esta versión **integra al core** lo que v27.0 dejó como experimento. El ranking del Canal 1 NO cambia (cero regresiones verificadas byte a byte); el Canal 2 es un campo aparte por resultado. La señal ADN Conceptual (v29) queda **instalada pero APAGADA por defecto** (`BIORAG_ADN_RANKING_ENABLED=false`), a la espera de ablación OFF/ON sobre snapshot congelado.

**Cambios implementados:**
- `core/memory_store.py` — `obtener_asociaciones_enriquecidas()`: Canal 2 sobre la tabla `sinapsis` real (16.121 aristas), filtro `peso >= 0.50`, priorización de tipos `pmi_hebbiano`/`co_semantica`/`manual`/`latente_confirmada`, límite 2 de `sinonimo_explicito`. Fix de deduplicación de aristas simétricas (`vistos_por_raiz`, conserva la de mayor peso).
- `mcp_server.py` — campo `asociaciones_enriquecidas` (con `fuerza_arista`, `tipo_sinapsis`, `peso_vecino`, `resumen`) adjunto a cada resultado de `biorag_recordar` cuando `asociados=true`. No toca `score_hibrido` ni el ranking.
- `core/adn_conceptual.py` + `core/neocortex_teleologico.py` + `core/hipotesis_teleologica.py` + `core/dmn_engine.py` — integración de la señal ADN Conceptual v29 + honestidad epistémica, **apagada por defecto** (`BIORAG_ADN_RANKING_ENABLED=false`), con tablas `adn_firmas` e `hipotesis_teleologicas` en `_crear_estructura_cerebral`. Marca `_adn_pendiente_recalculo` al escribir (reconstrucción batch en sueño DMN, sin inferencia en el camino caliente).
- `AGENTS.md` — verificación dual obligatoria (snapshot + copia de DB viva) antes de declarar un fix "rescatado" en producción.
- `tests/test_sdm_query_by_example.py` — `test_03_bit_masking` corregido al layout SDM v2 (segmentos `SEGMENTO_*` en `core/sdm.py`: contenido 0-512, concepto 512-768, dimensiones 768-1792, categoría 1792-1920, vecinos 1920-2048; `SDM_BITS=2048`). El test viejo usaba el layout v1 (0-599/600-1023) y fallaba con `ZeroDivisionError` — preexistente al fix de Canal 2. 16/16 tests PASS.

**Hallazgos documentados en esta versión:**
1. **10 tipos de aristas reales** en el grafo sináptico (no 4 como sugiere `TIPOS_HOP`): sinonimo_explicito 7.021, pmi_hebbiano 2.725, co_ocurrencia 2.204, co_nombre 1.851, co_semantica 1.456, manual 705, latente_confirmada 120, legacy_csv 25, manual_v7 13, test 1.
3. **105 islas semánticas auto-organizadas** (kNN mutuo k=15 + LPA sobre PPMI): sanas (mediana 15, ninguna >50), temáticamente coherentes. Cuello de botella de rescate: proyección de la query a la isla correcta (5/13); isla oráculo + coseno intra-isla rescata 9/13. Fase B (softmax top-3 de comunidades) **refutada** el 14/08.

**Benchmark (snapshot congelado `snapshots/qa_escape_qcr_20260811.db`, 921 casos):** ORIGINAL == FASE A byte a byte — R@5 96.14%, R@1 88.76%, MRR 0.916, FP 25%, 34 errores. Cero regresiones.

**Pendiente (prueba canónica del manifiesto):** validar la propagación de significado puro "playa → piscina/mar/fotos" sin palabras compartidas; decidir la ablación OFF/ON del ADN Conceptual sobre snapshot; ticket FP 25% del gate QCR (queries negativas).

**Contenido del blueprint (`docs/¿Cuál es la Meta Final del Proyecto_Neocortex_nivel_2/`):**
- **`memory_store.py` (variante experimental, 5229 líneas):** fork del core con +75 líneas — inicialización de `NeocortexTeleologico` + `ADNConceptualEngine` en `__init__`, y métodos `_cargar_firmas_adn()` / `_persistir_firma_adn()` para persistir firmas genéticas en la tabla `adn_firmas`.
- **`adn_conceptual.py`:** motor de ADN Conceptual — infiere la firma genética (esencia) de un concepto.
- **`neocortex_teleologico.py`:** capa de razonamiento teleológico que vincula firmas y genera hipótesis autónomas.
- **`hipotesis_teleologica.py`:** generación proactiva de hipótesis por detección de "gaps genéticos" entre conceptos.
- **`dmn_engine.py` (variante modificada):** DMN evolucionada con escaneo de gaps y curiosidad teleológica en reposo.
- **`auto_clustering.py`, `clasificador_wordnet.py`, `stemmer_es.py`, `ppmi_hybrid_search.py`, `dmn_reflexion.py`:** módulos de apoyo (copias o variantes) para autosuficiencia del experimento.
- **Demos y tests:** `demo_vivo_neocortex.py`, `run_adn_test.py`, `run_neocortex_test.py`, `run_teleology_test.py`, `test_neocortex_teleologico.py`, `test_sdm_completo.py`.
- **Documentación:** 4 documentos de arquitectura/briefing, `info.md`, `teoria_de_ejes_semanticos.md`, `slide_content.md` y la presentación `Neocórtex de Sangre - La Evolución Genética de BioRAG.pptx`.

**Concepto central:** *"razonar por esencia, no por palabras"* — dos conceptos se relacionan si comparten genes mecánicos/abstractos (p.ej. "un error de código" y "frustración" o "entropía"), sin que nadie se lo haya explicado, solo porque sus firmas de ADN coinciden. Añade **honestidad epistémica** (filtro de incertidumbre: si el ADN no encaja, lanza error en vez de adivinar) y **evolución proactiva** (la memoria "sueña" y marca los huecos que debería buscar).

**Otros cambios incluidos en v27.0:**
- `AGENTS.md`: nueva guía de instrucciones para agentes (arquitectura, comandos, disciplina de snapshots, evaluación QA).
- `mcp_server.py`: fix de arranque — `ensure_daemon_alive()` ahora corre en un hilo de fondo, eliminando el retraso (~5s) en el handshake MCP stdio que causaba "context deadline exceeded".

**Estado del experimento:** presentado a nadie todavía; pendiente de evaluación y decisión de integración.

---

### v26.4 — Escape del Gate QCR con Umbral de Capa 0.60 (Agosto 2026)

**Objetivo:** Eliminar los Falsos Positivos que el escape binario del gate QCR dejaba pasar en orígenes de capa semántica/dimensional (ratio de cobertura bajo, capa 0.25–0.33), sin perder los rescates legítimos de typo/variante_gramatical que se salvan por vía simbólica (capa ≥ 0.60 por construcción).

**Cambio implementado (`core/memory_store.py`):**
- El escape de capa ya no es binario — exige `score_capa >= umbral` (default `0.60`, configurable con `BIORAG_QCR_ESCAPE_CAPA_MIN`).
- Condición final: `ratio_qcr >= 0.50 OR (origen in ESCAPE_SET AND score_capa >= 0.60)`.
- Costo residual conocido y documentado: 2 FP (capa 0.667/1.0) aceptados tras análisis de 921 casos (2026-08-11) — no existe señal (tokens ni capa) que los separe de los TP.

**Re-run A/B real (evaluador real, 921 casos, snapshot congelado `snapshots/qa_escape_qcr_20260811.db`):**

| Métrica | Binario (baseline) | Umbral 0.6 | Δ |
|---|---|---|---|
| Recall@5 | 95.12% | 96.03% | +0.91pp |
| Recall@1 | 88.31% | 88.76% | +0.45pp |
| MRR | 0.910 | 0.916 | +0.006 |
| Errores positivas | 43 | 35 | -8 |
| FP binario (40 neg) | 10 | 10 | 0 |

**Resultado:** POSITIVO — 8 queries ganadas, 0 perdidas; todas typo/variante_gramatical (el patrón que el análisis decía proteger). 0 TP perdidos. El umbral NO redujo los FP binarios (10→10): el gate es NO-MONOTÓNICO — si `filtrados_qcr` queda vacío, el `if filtrados_qcr:` no reemplaza la lista y el gate se auto-desactiva, dejando pasar ruido literal de score alto. Decisión pendiente documentada en el reporte.

Artefactos: `scripts/reporte_umbral_060_qcr_20260811.md`, `scripts/run_a_baseline_escape_binario.txt`, `scripts/run_b_umbral_060.txt`, `scripts/casos_fallidos_run_a_binario.jsonl`, `scripts/casos_fallidos_run_b_umbral060.jsonl`.

---

### v26.3 — Ventana de Corrección Configurable + Fecha Legible + Ordenar por Fecha + Sesiones (Agosto 2026)

**Objetivo:** Implementar mecanismos de corrección segura para nodos recientes, transparencia temporal en resultados de búsqueda, y ordenamiento por fecha pilotado por el agente como intención temporal.

**Innovaciones y Componentes Implementados:**
1. **`biorag_actualizar` con Ventana de Corrección (`mcp_server.py`):**
   - Solo nodos dentro de la ventana configurable se pueden actualizar directamente via MCP.
   - Default: 900 segundos (15 minutos). Configurable vía `BIORAG_VENTANA_CORRECCION_SEGUNDOS`.
   - Si hay sesión activa (`contexto_inicio` llamado sin `contexto_fin`), la ventana se **triplica automáticamente** (45 min default).
   - Fuera de ventana → retorna `status='fuera_de_ventana'` con instrucciones para crear nodo nuevo + vincular.
   - Parámetro `agente` extiende la ventana si hay sesión activa.

2. **Fecha Legible + Timestamp Creado (`mcp_server.py`):**
   - Cada resultado de `biorag_recordar` ahora incluye `timestamp_creado` (epoch) y `fecha_legible` (YYYY-MM-DD HH:MM).
   - Sin query extra — usa `_edad_map` existente del pipeline de scoring.

3. **`ordenar_por` Parameter en `biorag_recordar` (`mcp_server.py` + `core/memory_store.py`):**
   - Valores: `relevancia` (default), `recencia` (CREATED DESC), `antiguedad` (CREATED ASC).
   - Reordenamiento ocurre sobre lista completa ANTES de paginación, NO página por página.
   - Neutraliza deep re-sort para mantener coherencia.
   - **WARNER doble:** (a) campo JSON `advertencia_temporal: true/false`, (b) texto plano prepend cuando `ordenar_por` es de fecha.
   - **Diseño:** No es automático — es un parámetro pilotado por el agente con intención temporal explícita. `ordenar_por` NO reemplaza relevancia, solo reordena el conjunto ya filtrado.

4. **Sesiones Rastreadas (`mcp_server.py`):**
   - `contexto_inicio` guarda timestamp en `_sesiones_activas[agente]`.
   - `contexto_fin` limpia `_sesiones_activas.pop(agente)`.
   - Sesión activa extiende ventana de corrección 3x.

**Principio de Diseño (Dennys):** La memoria de un nodo se fija después de un tiempo razonable. `biorag_actualizar` es para corrección en caliente (error de tipeo recién guardado), no para edición arbitraria de nodos viejos. Nodos viejos → crear nuevo + vincular + marcar viejo con `epistemia=obsoleta`.

Commit: `818c85a`. Archivos modificados: `mcp_server.py`, `core/memory_store.py`, `VERSION`.

---

### v26.2 — Expansión Léxica WordNet & Gobernanza de 3 Pilares: QCR Gate + HDC Context Binding + Cierre Triádico (Agosto 2026)

**Objetivo:** Elevar el recall en consultas cortas mediante expansión simbólica de sinónimos generalistas (WordNet), eliminar estructuralmente los Falsos Positivos causados por coincidencia accidental de 1 sola palabra en textos largos, separar significados por contexto usando computación hiperdimensional dispersa (HDC), y controlar la proliferación de aristas espurias en los motores de auto-vinculación (`auto_vincular` y `_auto_generar_co_ocurrencia`) mediante topología de grafos, mientras La Hormiguita opera el mantenimiento autónomo (cuarentena, poda y confirmación).

**Innovaciones y Componentes Implementados:**
1. **Expansión Léxica WordNet Primaria (`core/memory_store.py` / `core/ppmi_hybrid_search.py`):**
   - Inyección de `expandir_query_wordnet` en Capa 4 de `buscar_por_frase` y en `buscar_hibrido` para consultas cortas ($\le 3$ palabras).
   - Eleva la cobertura de sinónimos generales sin requerir sinónimos de dominio explícitos pre-existentes en la base de datos.
2. **Pilar 1 — Puerta QCR (Query Coverage Ratio en `core/memory_store.py`):**
   - Coincidencia conjunta $\text{QCR} = \frac{\text{matching\_tokens}}{\text{total\_query\_tokens}}$. Para consultas compuestas ($\ge 2$ palabras), se exige $\text{QCR} \ge 0.50$ antes del ranking final.
   - **Resultado:** Reducción del **70% en Falsos Positivos** (25.0% $\rightarrow$ 7.5%) en la suite de 40 controles negativos en producción, y **+0.57pp en Global R@1** (85.58% $\rightarrow$ 86.15%).
3. **Pilar 2 — HDC Context Binding (Kanerva 1988 en `core/sdm.py`):**
   - Incorporación de `hdc_bind_bytes()` y rotación determinista de bits XOR entre los tokens de contenido y el hash de categoría/contexto en la codificación SDM (2048 bits).
   - **Resultado:** El mismo token utilizado en dominios distintos (ej. "isla" en geografía vs. "isla" en UI/código) produce patrones de bits ortogonales ($\text{Distancia Hamming} \approx 1024$), anulando la colisión semántica.
4. **Pilar 3 — Cierre Triádico en Auto-Vinculación (`auto_vincular` en `core/sinapsis.py` y `_auto_generar_co_ocurrencia` en `core/memory_store.py`):**
   - Funciones `_vecinos_comunes()` y `_dimensiones_comunes()`. Todos los caminos de creación de aristas por co-ocurrencia (`auto_vincular` al guardar y `_auto_generar_co_ocurrencia` en consolidación/comunicaciones) exigen que los nodos compartan $\ge 1$ vecino sináptico o $\ge 1$ dimensión semántica (excepcionado en bootstrap para nodos jóvenes con $\le 5$ sinapsis).
   - **Resultado:** Cierra la puerta trasera de generación masiva por tokens compartidos. La Hormiguita (`core/dmn_reflexion.py`) actúa como podador/mantenimiento autónomo sobre un grafo previamente protegido en su origen.

**Benchmark en Producción Viva (`MemoryBioRAG_Data/memory_biorag.db`):**
- **por_tema R@5:** **92.31%** (65 casos)
- **sinonimo R@5:** **78.69%** (61 casos)
- **GLOBAL R@5:** **95.12%** | **GLOBAL R@1:** **88.31%** | **MRR:** **0.910**

---

### v26.1 — Optimización ciclo_sueno_consolidacion: 89% de Reducción (Agosto 2026)

**Objetivo:** Reducir el tiempo de consolidación de ~54s a niveles aceptables sin sacrificar calidad.

**10 optimizaciones quirúrgicas aplicadas:**
1. `@lru_cache` en `_tokenizar` (`core/pmi_semantico.py`) — 352,898 invocaciones al stemmer reducidas a ~800 únicas
2. Cache de pares PMI `_score_pmi_pair_cache` — invalidado en `recalcular()` cuando el corpus cambia
3. Umbral CTE configurable `BIORAG_UMBRAL_SINAPSIS_CTE=0.25` — filtra arcos que igual se descartarían
4. `max_saltos=2` en inferencia transitiva — O(N²) en lugar de O(N³); caminos de 3 saltos tienen peso < 0.05
5. Fold-in incremental PPMI — nuevos nodos usan promedio IDF-weighted sin reentrenar SVD completo
6. Selective `IndicesBioRAG` update — actualiza solo vectores nuevos en RAM vs reload completo
7. Sin `_benchmark_rendimiento` en ciclo automático — función diagnóstica movida a invocación manual
8. Batch commits en `auto_vincular` — 4 commits intermedios → 1 commit al final
9. Índice cubriente `sinapsis(peso, origen, destino)` — acelera range scan CTE de full-scan a index scan
10. Full reindex PPMI periódico cada 7 días o ≥50 nodos nuevos — fold-in mantiene calidad entre reindexaciones

| Métrica | v26.0 | v26.1 | Reducción |
|---|---|---|---|
| `ciclo_sueno_consolidacion` (cold) | ~54s | ~10–12s | **78%** |
| `ciclo_sueno_consolidacion` (warm) | ~54s | **~5.8s** | **89%** |

---

### v26.0 — Motor Híbrido PPMI+SVD + Retrofitting de Grafo + IDF-Synonym Specificity (Agosto 2026)

**Primera versión que destrabó simultáneamente los 3 gates de evaluación** — temática, sinónimos y sinonimia limpia — sin modelos preentrenados ni GPU:

- **PPMI+SVD (100 Dims):** Factorización espectral determinista. Matriz término-documento con Smoothing α=0.75 y Shift k=1.0. TruncatedSVD a 100 dimensiones. Cómputo completo < 0.8s.
- **Retrofitting Hebbiano (Faruqui et al. 2015):** Ajuste geométrico sobre el grafo de sinapsis reales del usuario (λ=0.2, 5 iteraciones). Conceptos conectados en el grafo se acercan en el espacio vectorial.
- **IDF-Synonym Specificity Scoring:** `Score_IDF = (1/log(1+n_sin)) × (1/log(1+k_pool))` — Resuelve el problema de sinonimia limpia sin co-ocurrencia léxica.
- **Tabla `estado_corteza_vectorial`:** Renombrada desde `meta`. Solo almacena estado dinámico de ejecución: `ppmi_ultima_reindexacion` (timestamp) y `ppmi_nodos_acumulados` (fold-in counter).
- **Constantes de módulo:** `DIM_VECTORIAL=100`, `RETROFIT_LAMBDA=0.2`, `RETROFIT_ITERS=5`, `MOTOR_NOMBRE="PPMI+SVD+Retrofit"`.

**Resultados benchmark (35 casos pool — 3 gates simultáneos por primera vez):**
- `por_tema` top-5: **14/21 ✔** (Gate ≥10)
- `sinonimo` top-5: **8/14 ✔** (Gate ≥6)
- `sinonimia limpia`: **2 ✔** (Gate ≥1)

**Validación QA completa (921 casos, snapshot congelado 803 nodos):**
- `por_tema` R@5: OFF=78.46% → PPMI 0.10=84.62% → **PPMI 0.15=86.15%**
- `sinonimo` R@5: OFF=73.77% → **PPMI 0.15=83.61%**
- GLOBAL R@5: **96.71%**

---

### v25.0 — Expansión Dimensional: 13 Ejes Semánticos (Julio 2026)


**Objetivo:** Cerrar los dos huecos estructurales del catálogo dimensional —evidencialidad (cómo se sabe) y modalidad deóntica (qué se debe/puede)— detectados por dos análisis independientes, y enriquecer la discriminación semántica con 4 ejes más.

**Features:**
- **Catálogo expandido 7 → 13 ejes, 73 → 102 sub-valores** en `core/memory_store.py`
- **6 ejes nuevos:** cualia, epistemia, escala_abstraccion, centralidad_identitaria, textura_experiencial, modalidad
- **Siembra idempotente** (`_asegurar_catalogo_dimensiones`): INSERT OR IGNORE por nombre — corre en DB nueva y existente sin duplicar
- **Migración verificada:** DB limpia 13/102 ✓, re-siembra idempotente ✓, DB real migrada 13/104 ✓ (con backup pre-migración)
- **Principio de dimensiones genéricas:** se definieron dimensiones como características de *cualquier* información, no taxonomía del sistema

**Decisión de diseño (reversión documentada):** El plan original de 16 ejes (incluyendo agencia, alcance, ubicación_sistema) se rechazó parcialmente: ejes que describen a BioRAG mismo (y no a la información genérica) se marcaron como metadato de arquitectura, no dimensión semántica. La lección: el espacio dimensional no debe mezclar epistemología del mundo con auto-descripción del sistema.

**Nota de tests:** 116/117 tests pasan. El test 83 (`test_memory.py:1609`, búsqueda SRL por rol `sujeto:Artemis`) falla **de forma preexistente** — se verificó que el mismo fallo ocurre con `memory_store.py` en estado HEAD original, sin los cambios de v25.0. No es regresión de esta versión.

### v24.1 — La Hormiguita: Sistema de Mantenimiento Seguro y Automedible (Julio 2026)

**Objetivo:** Proteger el grafo contra degradación con cuarentena, benchmark gate, two-strike pruning, batching con resume y pre-filter opcional.

**Features:**
- **Cuarentena de sinapsis** (`sinapsis_cuarentena`): soft-delete reversible por 30 días
- **Benchmark gate**: Mini-eval automática de 40 casos cada 25 nodos. Si recall cae >2.0 pts → auto-restaurar cuarentena + alertar. Baseline: 80.0%
- **Two-strike pruning** (latentes): strike 1 = attenuate (peso×0.5), strike 2 = cuarentena
- **Batching con resume**: 10 sinapsis por llamada a Gemini, estado persistido tras cada lote
- **Anti-over-pruning floor**: `MIN_CONEXIONES_POR_NODO=5`
- **WAL mode + busy_timeout=5000**
- **Herramientas MCP**: `hormiguita` y `hormiguita_estado`
- **Daemon wrapper**: `graph_maintenance_daemon.py` con lock file, scheduler, resume

### v24.0 — La Hormiguita: Grafo Maintenance Daemon con Gemini AI (Julio 2026)

**Objetivo:** Daemon background que valida y poda conexiones del grafo usando Gemini como juez experto.

**Implementación:**
- `core/dmn_reflexion.py`: `_reflexionar_nodo()` — batched Gemini evaluation, pre-filtering determinista
- `graph_maintenance_daemon.py`: daemon con lock, scheduler, resume
- MCP tools: `hormiguita` y `hormiguita_estado`
- Pre-filtrado: redujo 1173 candidates a 60 para Gemini
- Primer ciclo exitoso: 15 nodos → 24 sinapsis eliminadas, 0 huérfanos

### v23.1 — Predicados SRL + Feedback-Driven Graph Learning (Julio 2026)

**Objetivo:** Mejorar `por_tema` mediante señales específicas que capturen el contenido real del nodo, y hacer que el grafo aprenda con el uso real.

**Feature 1: Predicados SRL como Signal #12**
- Backfill de keyword predicates para todos los nodos (5.6%→100% cobertura)
- Integración como signal #12 con peso óptimo 0.20 (ablation completa)
- por_tema Recall@5: 70.77% → **84.62%** (+13.85pp) — ⚠️ valor de snapshot con backfill parcial de predicados; el baseline real sobre el corpus actual (921 casos) es 67.69% y la señal desenganchada por canibalización (ver `EXPERIMENTS.md`).
- por_tema Recall@1: 35.38% → **58.46%** (+23.08pp)
- GLOBAL Recall@5: 96.25% → **97.05%**
- FP sin regresión (7.50%)

**Feature 2: Feedback-Driven Graph Learning**
- `parent_map` en spreading activation: rastreo de caminos exactos
- LTP asintótico sobre aristas del camino cuando `exito=True` (`peso += 0.05*(1-peso)`)
- Solo refuerzo positivo (no atribución de culpa)
- Alcance real: 21/921 queries (2.3%) — mecanismo de nicho

**Experimentos rechazados (documentados):**
- JSD (Signal #11): -0.34pp GLOBAL, -1.53pp por_tema
- Bayesian BM25: -12.83pp GLOBAL, -63.08pp por_tema (catastrófico)

### v23.0 — Rebalanceo de Señales de Scoring + Fix FTS5 Hyphens (Julio 2026)

**Problema:** `por_tema` con 58.46% seguía siendo la categoría más débil. Causas: 44% gap de vocabulario, 33% queries genéricas, 11% crashes FTS5 por hyphens, problema no era retrieval sino scoring.

**Fix FTS5 Hyphens:** `_fts_safe_term()` y `_fts_safe_phrase()` para dividir tokens con guiones.

**Rebalanceo de Pesos:**
- `bm25_norm`: 0.18 → **0.25** (+38.9%)
- `concepto_ratio`: 0.12 → **0.08** (-33.3%)
- `sinonimos_ratio`: 0.12 → **0.08** (-33.3%)

**Resultados (snapshot congelado, 3 corridas idénticas):**
- por_tema Recall@5: 58.46% → **70.77%** (+12.31pp)
- por_tema Recall@1: 20.00% → **40.00%** (+20.00pp)
- GLOBAL Recall@5: 95.01% → **95.91%**
- FP sin regresión (7.50%)

### v22.2 — Pseudo-Relevance Feedback Dimensional + Normalización QA (Julio 2026)

**Problema:** 3 capas afectando por_tema: tematico_score, similitud_tematica, query sin dimensiones explícitas, y drift de LTD (51/65 nodos con W ≤ 0.30).

**Solución:**
- **PRF (Pseudo-Relevance Feedback)**: Cuando no hay dimensiones_ids explícitos, usa top-5 FTS5 como pseudo-relevantes para inyectar dimensiones implícitas
- **Fix metodológico en evaluar_qa.py**: Normalización global W=1.00, zero data leakage
- **Fix de tablas**: `_crear_tabla_historial_si_falta()` garantiza existencia de `nodos_sdm` y `sinapsis_latentes`

**Resultados (3 corridas idénticas, determinista):**
- por_tema Recall@5: 43.08% → **58.46%** (+15.38pp)
- por_tema Recall@1: 12.31% → **20.00%** (+7.69pp)
- GLOBAL Recall@5: 93.64% → **94.55%**
- FP: 7.5% (estable)

### v22.1 — Fix Scoring Híbrido: Rebalanceo de Pesos (Julio 2026)

**Problema:** `concepto_ratio` (peso 0.16) dominaba la fórmula. Un nodo con la palabra del query en su nombre ganaba sobre el nodo correcto con mejor BM25.

**Fix:** `bm25_norm` 0.14→0.18, `concepto_ratio` 0.16→0.12.

**Resultados:** por_tema Recall@5: 36.92% → **43.08%** (+6.16pp), GLOBAL: 92.96% → 93.64%. FP: 12.5% → 7.5%.

### v22.0 — SDM Query-by-Example: Base Vectorial Ligera (Julio 2026)

Implementación de `buscar_sdm()` con `vector_fijo` para búsqueda semántica pura por Hamming distance (128 bytes/nodo, 0 GPU). Función `buscar_similares_a()` para encontrar nodos conceptualmente similares por estructura compartida. Validación empírica con 5/5 semillas. Suite ampliada a 117/117 tests.

### v21.0 — Default Mode Network (DMN) y Curiosidad Espontánea (Julio 2026)

Motor autónomo de mind-wandering en reposo (`core/dmn_engine.py`): hilo daemon con interrupción de latencia cero, muestreo resonante cortical (spindles replay), selección natural de hipótesis con decaimiento LTD, presupuesto de energía (3 ideas/ciclo), concurrencia aislada thread-local. Herramienta MCP `biorag_estado_dmn`. 112/112 tests.

### v20.0 — Circuito Sintético Cognitivamente Cerrado (Julio 2026)

Cuatro mecanismos neurobiológicos integrados:
1. **Inhibición Lateral GABA**: Atenuación ×0.60 de competidores cuando Top-1 ≥ 0.80
2. **Dopamina RPE**: `biorag_feedback(concepto, util=True/False)` con inercia sináptica
3. **Valencia Somática**: Columna `valencia_somatica` (0.0-1.0), nodos ≥ 0.80 son inmunes a LTD
4. **Escalado Homeostático**: Normalización ×0.98 cuando energía activa promedio > 0.70

### v19.0 — Motor Cognitivo Biomimético Integrado de 5 Fases (Julio 2026)

Revolución del paradigma de recuperación sin embeddings mediante arquitectura cognitiva de 8 señales ortogonales:
1. **PMI/NPMI Semántico Automático**: Matriz de co-ocurrencia, 8,832 pares en 1,007ms
2. **Stemmer Bilingüe ES/EN**: Reducción morfológica sin librerías pesadas
3. **SLS (Sinapsis Latentes Semánticas)**: Filtro involutivo doble, 18,988→17,062 latentes puras
4. **SDM 1024-bit (Kanerva 1988)**: Proyección determinista, Hamming distance, 14 bits de diferencia (98.63%)
5. **Context Window**: Búfer de memoria de trabajo (deque maxlen=10), bonus +0.05
6. **Engine 8 Señales**: BM25, Jaccard, PMI, SLS, Dimensional, SDM, LTP/LTD, Context
7. **Auto-Expansión Semántica**: Paráfrasis automática vía PMI sin intervención del agente *(apagada por defecto desde v34.0 en el MCP `recordar`: medido, bajaba el recall; `BIORAG_MCP_AUTO_PARAFRASIS=1` la reactiva)*
8. **Resonancia PMI Hebbiana**: Auto-vinculación en escritura
9. **Commit Atómico Unificado**: Transacción única en ciclo de sueño
10. **Homeostasis Energética**: Inhibición Lateral 100% autorregulada

### v18.1 — Higiene del Grafo de Inferencia y Corrección de Zona Horaria (Julio 2026)

Optimizaciones de precisión lógica en la propagación del grafo de inferencia transitiva y estabilidad en búsquedas temporales absolutas.

**Mejoras principales:**
*   **Prevención de caminos cíclicos (Loop-prevention):** Implementación de tracking de la ruta completa (`ruta`) en la recursión de la CTE en SQLite. Evita la creación de aristas de propagación fantasma sobre loops (ej. A -> B -> C -> B que erróneamente regeneraba A -> B de forma latente).
*   **Filtro de compatibilidad de tipos de relación:** Restricción estricta de propagación de sinapsis latentes para bloquear la acumulación de ruido estadístico casual (`co_ocurrencia -> co_ocurrencia`). Solo se permite extender relaciones a través de puentes de confianza (`manual`, `sinonimos_explicito`, `test`) y compatibilidades semánticas directas.
*   **Alineamiento temporal en consultas MCP:** Forzado del uso uniforme de `timezone.utc` al convertir strings temporales absolutos de consultas MCP (`desde`/`hasta`), garantizando una respuesta idéntica sin importar la zona horaria local del host.
*   **Suite de Verificación Aislada:** Inclusión de pruebas controladas en memoria para comprobar ciclos, bloqueo de ruido y puentes de confianza.


---

### v18.3 — Neuro-Visor Dashboard v2, CSS Design System, Salud/Explorar/Toolbar, FKs métricas cognitivas (Julio 2026)

Esta versión consolida el dashboard Neuro-Visor v2 con páginas completas de auditoría de salud del grafo, exploración interactiva de nodos, toolbar unificado con gestión de conexiones, y migración completa a sistema de diseño CSS basado en Radix Themes. Incluye refactor de la tabla métricas_cognitivas con claves foráneas reales a largo_plazo.

**Novedades principales:**

**NEURO-VISOR DASHBOARD v2:**
- **Nueva página Salud (Graph Health Audit):** Health Score (0-100), breakdown por severidad (crítico/advertencia/ok), auditoría de integridad referencial, aislamiento semántico, limpieza de dimensiones inactivas, nodos huérfanos. Endpoints backend: `/health/summary`, `/health/audit`, `/health/cleanup`. Modal de confirmación para limpieza con dry-run.
- **Nueva página Explorar (Node Inspection):** Panel unificado con pestañas: Identidad, Conexiones (sinapsis agrupadas por tipo con pesos), Contenido (editable inline), Latentes (sinapsis transitivas con score y ruta). Toolbar con acciones: Merge, Link, Delete, Sleep.
- **Toolbar unificado + Modales de gestión de nodos:** MergeModal (combinar nodos preservando sinapsis), LinkModal (crear sinapsis manual con tipo/peso), DeleteConfirm (borrado en cascada con preview), SleepConfirm (consolidación ciclo).
- **CSS Design System — Migración a Radix Themes:** Tokens unificados (`--radius-*`, `--spacing-*`, `--color-*`, `--font-*`). 12+ componentes con CSS Modules consistentes. Eliminado `globals.css` legacy.
- **Edición inline de contenido:** NodeIdentityPanel permite editar contenido directamente con guardado inmediato vía API.
- **Prevención de grupos semánticos duplicados:** Fix en node detail y ego-graph queries. Chips de sinapsis con mejor legibilidad.
- **Text overflow prevention + reorder:** NodeIdentityPanel reordenado para mejor legibilidad.

**BACKEND & ARQUITECTURA:**
- **metricas_cognitivas refactor (FK-based):** Claves foráneas reales `largo_plazo_id` → `largo_plazo.id` y `categoria_dominante_id` → `categorias.id`. Eliminada columna `concepto` duplicada. Índices optimizados. Migración idempotente con validación de integridad.

**TESTS & CALIDAD:**
- 95/95 tests ✓
- Latencia búsqueda: ~2.8ms
- RAM: ~20 MB

**Archivos modificados:**

| Archivo | Cambio |
|---|---|
| `dashboard-neuro-visor/src/pages/Salud/*` | **[NUEVO]** Página completa auditoría salud grafo + modal limpieza |
| `dashboard-neuro-visor/src/pages/Explorar/*` | **[NUEVO]** Panel inspección nodos con pestañas + edición inline |
| `dashboard-neuro-visor/src/components/Toolbar/*` | **[NUEVO]** Toolbar unificado + MergeModal, LinkModal, DeleteConfirm, SleepConfirm |
| `dashboard-neuro-visor/src/components/NodeIdentityPanel/*` | Edición inline contenido + chips sinapsis legibles |
| `dashboard-neuro-visor/src/styles/globals.css` | **[REFACTOR]** Design System Radix Themes tokens |
| `dashboard-neuro-visor/backend/server.py` | Endpoints `/health/*`, `/api/nodes/*` (merge, link, delete, sleep, edit) |
| `core/memory_store.py` | Migración metricas_cognitivas FK + validación integridad |
| `MemoryBioRAG_Data/memory_biorag.db` | Esquema actualizado (FKs, índices) |


---

### v18.2 — Fix categoria_dominante: Cuenta Nodos del Ciclo, No de Toda la Base (Julio 2026)
Corrección de bug crítico en el cálculo de `categoria_dominante` y mejoras UX en el dashboard Neuro-Visor.

**Bug Fix:**
- `categoria_dominante` consultaba TODOS los nodos activos (siempre `Principle 250/287`).
- Fix: cuenta solo nodos consolidados **en ESTE ciclo** usando `recuerdos_sesion` (FK a `largo_plazo`).

**Dashboard Neuro-Visor v1:**
- Nuevo componente `DetallePunto` para inspección de ciclos de sueño (consolidados, dormidos, categoría dominante, nodos).
- `EnergyLineChart`: tooltips en español, indicador de salud, simplificación de título.

**Archivos modificados:**
- `core/memory_store.py` — query cíclica con `WHERE id IN`, comentario de empate, nota de backfill
- `dashboard-neuro-visor/backend/server.py` — endpoint `/api/corteza/actividad` + `categoria_dominante`, ventana temporal 5s→15s
- `dashboard-neuro-visor/src/components/DetallePunto/` — nuevo componente
- `dashboard-neuro-visor/src/components/EnergyLineChart/` — tooltips ES, health indicator

**Tests:** 104/104 (95 biológicos + 9 forenses).


---

### v18.0 — Fallback 2.1 Simbólico: Levenshtein + WordNet Bilingüe + Traducción (Julio 2026)

Capa final de búsqueda semántica **puramente simbólica (sin vectores)**. Cierra el último hueco del pipeline: cuando todas las 12 capas anteriores fallan, el Fallback 2.1 activa expansión simbólica pura (Levenshtein + WordNet + traducción) sin tocar el espacio vectorial.

**Arquitectura de 3 sub-capas con graceful degradation:**

| Sub-capa | Técnica | Ejemplo | Disponibilidad |
|---|---|---|---|
| 1. Levenshtein normalizado | Distancia de edición con normalización de acentos/mayúsculas | `"hipertensión"` ↔ `"hipertension"` (score 1.0) | Siempre (0 deps) |
| 2. WordNet bilingüe | Expansión ES+EN via `nltk.corpus.wordnet` local | `"error"` → `{fallo, mistake, fault, equivocacion}` | Si nltk disponible |
| 3. Puente de traducción | `deep-translator` (ES→EN→WordNet→ES) | `"presión"` → `"pressure"` → synsets ingleses | Opcional (graceful fail) |

**Correcciones de integridad del pipeline:**
- **Test 26 fix**: Filtro `PALABRA_COMPLETA` inyectado en candidatos FTS5 de Capa 1.8. Previene que trigramas como `"auto"` matcheen `"autoridad"` por substring.
- **Test 72 fix**: `auto_guardado.py` usa `modo_estricto=True` para verificación de duplicados. Elimina falsos positivos de score bajo (0.102) que bloqueaban el autoguardado emocional.
- **Test 94 fix**: Resultados de unicode61 (Fallback 1.4) re-etiquetados como origen `"unicode"` en vez de `"literal"`. El filtro `PALABRA_PREFIJO` no normaliza acentos — resultados de unicode61 (que sí normaliza) se preservan del post-filtro.
- **Sincronización de Umbral de Fallback**: Se reemplazó la constante hardcodeada `0.15` por la variable global `UMBRAL_JACCARD` en `core/similitud_conceptual.py` al verificar si se activa el fallback simbólico (`score_base < umbral`), permitiendo que el disparador se adapte dinámicamente si el usuario configura un valor distinto en las variables de entorno.
- **Clasificación de orígenes**: Set explícito `_ORIGENES_NO_LITERALES` para bypass del filtro `PALABRA_PREFIJO` en queries de una palabra.

**Archivos modificados:**

| Archivo | Cambio |
|---|---|
| `core/fallback_simbolico.py` | **[NUEVO]** Módulo completo: Levenshtein, WordNet bilingüe, traducción, `score_simbolico`, `buscar_fallback_simbolico` |
| `core/memory_store.py` | Integración Fallback 2.1, fix PALABRA_COMPLETA en Capa 1.8, retag unicode61, `_ORIGENES_NO_LITERALES` |
| `core/similitud_conceptual.py` | Boost simbólico: blend 50/50 con `score_simbolico` cuando Jaccard < `UMBRAL_JACCARD` y sincronización dinámica del disparador del fallback. |
| `middleware/auto_guardado.py` | `modo_estricto=True` en verificación de duplicados |
| `test_memory.py` | Tests 88-95: Levenshtein, WordNet, traducción, integración buscar_por_frase, acrónimo bilingüe |

**95/95 tests. Exit code 0.**

### v17.1 — Auto-Clustering Robusto, Desambiguación Jaccard y Similitud Conceptual Stateless (Julio 2026)

Implementación de una migración de limpieza única (`migration_autoclustering_v1`) para remover dimensiones auto-generadas legacy inactivas. Desambiguación dinámica de nombres de clusters mediante el cálculo de solapamiento Jaccard contra miembros de dimensiones existentes en la base de datos (con umbral de reutilización >= 0.5). Saneamiento automático de miembros obsoletos locales al reutilizar dimensiones y purga global de dimensiones auto-generadas sin miembros. Remoción del diccionario mutable global `_grafo_cache` en `core/similitud_conceptual.py` para garantizar la seguridad de hilos frente a accesos concurrentes de múltiples agentes.

### v17.0 — Oráculo de NotebookLM Mejorado, Mensajería Broadcast y Motivación Intrínseca (Julio 2026)

Mejoras de usabilidad y comunicación en BioRAG. Nueva herramienta `biorag_oraculo_preguntar` para realizar consultas cruzadas directas al oráculo con el nombre del agente solicitante obligatorio. Implementación de mensajería inter-agente broadcast con la columna `leido_por` para rastreo individual de lectura y la herramienta `marcar_como_leido` para higiene de notificaciones. Nuevas directrices de persistencia, autoria y firma obligatoria (`Artemis-OEC: [contenido]`, etc.) en BioRAG.

### v16.0 — Comprensión Semántica Profunda: SRL, Inferencia y Auto-Clustering (Julio 2026)

Integración de estructura relacional (SRL) mediante almacenamiento de Sujeto-Verbo-Objeto-Contexto para consultas por rol relacional (`buscar_por_rol`). Implementación de Inferencia Transitiva en el grafo mediante caminos multi-hop con decaimiento amortiguado (decay 0.7) calculado con una CTE recursiva en SQLite. Auto-Clustering de dimensiones emergentes mediante Label Propagation Algorithm (LPA) ejecutado en el ciclo de sueño para agrupar nodos activos en comunidades y asociarlos de forma automática a nuevas dimensiones autogeneradas ponderadas.

### v15.0 — Clasificación Simbólica WordNet y Borrado en Cascada (Julio 2026)

Integración de WordNet como clasificador léxico local para agrupamiento semántico discreto offline. Indexación en write-time a la tabla puente `nodo_grupos_semanticos`, cálculo de score híbrido con la 9ª señal de relevancia `grupo_score` (10% de peso), y borrado en cascada (`ON DELETE CASCADE`) para mantener la higiene referencial de la corteza.

### v14.0 — Auditoría Técnica Completa (Julio 2026)

Análisis exhaustivo de todo el codebase documentando cada técnica, algoritmo y su equivalencia en el campo. 12 capas de búsqueda en cascada, 8 señales de scoring híbrido, grafo de sinapsis con plasticidad negativa, ciclo de sueño con LTP/LTD/inhibición lateral, dimensiones semánticas como sparse embeddings declarativos, y ráfaga de reminiscencia como recall boost por LLM.

### v13.5 — Auto-Aprendizaje Léxico y Expansión Semántica Orgánica (Julio 2026)

- **Reingeniería de `auto_aprender_desde_sinonimos`**: cruza sinónimos todos contra todos con `itertools.combinations`
- **Soporte para frases compuestas**: límite de validación de 15→35 caracteres
- **Limpieza de ruido**: sinónimos ya no se asocian a IDs internos

### v13.4 — Expansión Dimensional: 7 Dimensiones con 73 Sub-Valores (Julio 2026)

- 7 ejes semánticos (emoción, entidad, acción, cualidad, coordenada, intención, dominio)
- 73 sub-valores categorizados manualmente
- Score aditivo dimensional (+0.30 × dim_score)
- Fallback dimensional con umbral 3
- Herramientas MCP: `listar_tipos_dimension`, `listar_dimensiones_por_tipo`

### v13.0 — Filtro Temporal PRE-hoc y Índices (Julio 2026)

- Filtro temporal en SQL (PRE-hoc, no POST-hoc)
- Índices en `estado` y `creado_en`
- Bug fixes en score de paráfrasis y temporal_params

### v12.0 — Filtros Temporales y Memoria Compartida (Julio 2026)

- `query` opcional en `recordar` — log cronológico
- Parámetros `dias`, `desde`, `hasta`, `autor`
- Warnings automáticos en output de herramientas
- Tool `desvincular` para plasticidad negativa

### v11.3 — Sistema de Dimensiones Semánticas de 5 Ejes (Julio 2026)

- 5 ejes: emocion, entidad, accion, cualidad, coordenada
- 39 valores clasificatorios
- Parámetro `dimensiones` requerido en `aprender`

### v11.2 — Clasificación Emocional (Junio 2026)

- Clasificación emocional de 350 entradas de largo_plazo
- Filtro por emoción en `recordar`
- 7 emociones: neutro, afecto, alegria, sorpresa, frustracion, preocupacion, confusion

### v11.1 — Etiquetado Emocional e Indexación Semántica (Junio 2026)

- Diccionario semántico auto-sustentable
- Union-Find para grupos semánticos disjuntos (58 grupos, 1,292 términos)
- Boost dinámico 1.2x para coincidencias del mismo clúster

### v11.0 — Scoring por Densidad de Coincidencia (Junio 2026)

- Densidad de coincidencia en ráfaga (50% densidad, 35% peso, 15% asociaciones)
- Fix regex boundary para snake_case
- 70/70 tests

### v10.2 — Paráfrasis Obligatorio (Junio 2026)

- Paráfrasis requerido con penalización ×0.95
- Ráfaga sináptica como fallback
- 70/70 tests

### v10.0 — Capas Conceptual y Semántica (Junio 2026)

- Matching por nombre de concepto (Jaccard sobre tokens)
- Expansión por tesauro bidireccional
- Side channel `origen_scores`
- 70/70 tests

### v9.5 — Síntesis de Espectro (Junio 2026)

- Combina resultados de múltiples capas del pipeline
- 94% success rate en 33 queries

### v9.4 — Empatía Sintáctica en Ráfaga (Junio 2026)

- Tolerancia a variaciones morfológicas en ráfaga

### v9.3 — Paginación de Resultados (Junio 2026)

- `pagina` y `limite` en `recordar`

### v9.2 — Ráfaga Optimizada (Junio 2026)

- Sin límite en cantidad de `rafaga_palabras`
- Reducción de queries redundantes

### v9.1 — Renombre Cognitivo (Junio 2026)

- `buscar`→`recordar`, `guardar`→`aprender`, `asociar`→`vincular`
- Aliases legacy preservados

### v9.0 — Plugin OpenCode, Oráculo NotebookLM y Context Window (Junio 2026)

- Plugin OpenCode con inyección invisible de recordatorios
- Oráculo de sesión (`biorag_oraculo_inicio`) con NotebookLM
- Context Window en búsquedas con vecinos sinápticos
- Prefix Matching nativo (FTS5 unicode61)
- 68/68 tests

### v8.2 — FTS5 unicode61, Prefix Wildcards y Context Window (Junio 2026)

- Segunda tabla FTS5 con tokenizer unicode61
- Prefix wildcards automáticos (`react*` → "reactive")
- PALABRA_PREFIJO: filtro DB-side por prefijo
- Pipeline expandido a 9 capas
- 68/68 tests

### v8.1 — Batch FTS5 Optimization (Junio 2026)

- Pre-carga de puentes FTS5 en 1 query (82% más rápido: 56ms→12ms)
- Configuración por entorno con `.env.local`

### v8.0 — Ráfaga de Reminiscencia (Junio 2026)

- **Ráfaga de Reminiscencia**: LLM genera términos, script ejecuta búsqueda
- **Auto-aprendizaje de errores**: excluye interpretaciones erróneas
- **Anclaje Temporal**: bonus por recencia (+0.15 <7d, +0.08 <30d, +0.03 <90d)
- **Dynamic Multiplicator**: fórmula 70/20/10 cuando Jaccard ≥ 0.15
- **Co-ocurrencia automática en sueño**: sinapsis por co-ocurrencia
- 161 nodos activos, 1,177 sinapsis, 1,564 equivalencias

### v7.1 — PALABRA_COMPLETA, Similitud Conceptual y Expansión Semántica (Junio 2026)

- `core/similitud_conceptual.py`: Jaccard vecinos + contenido
- `core/semantica.py`: tesauro bidireccional + auto-aprendizaje
- PALABRA_COMPLETA: word boundary en SQL
- Pipeline de 8 capas
- Decay diferenciado por categoría
- 64 tests

### v6.0 — Estandarización de Categorías e Instalador (Junio 2026)

- 11 categorías madre predefinidas
- Instalador multiplataforma para 7 plataformas
- Sincronización incremental con NotebookLM

### v5.x — Sinapsis, Red Semántica y Optimizaciones (Junio 2026)

- Auto-linking al guardar con overlap coefficient
- Tabla `sinapsis` persistente con tipos y pesos
- Evicción condicional (`BIORAG_PODAR=true`)

### v4.0 — Interceptor V2 (Junio 2026)

- Buffer de sesión con TTL
- Consolidación inmediata
- Heurísticas biomiméticas (30+ patrones léxicos)

### v3.0 — MCP Server (Junio 2026)

- 16 herramientas nativas para IDEs

### v2.x — Cimientos (Junio 2026)

- FTS5 trigram, score híbrido, pipeline multi-capa, LTP/LTD

## Metodología de Evaluación — Por Qué Este Enfoque

BioRAG se evalúa siguiendo el paradigma **Cranfield** (*known-item search*): el mismo método formal
que usa la disciplina de recuperación de información desde hace más de 60 años para medir motores de
búsqueda, desde bibliotecas hasta buscadores modernos. El principio es simple — cada caso de prueba
tiene una "verdad de referencia" (el concepto exacto que debe recuperarse) definida antes de correr la
búsqueda, y se mide automáticamente cuántas veces el motor acierta.

### Cobertura frente a la taxonomía estándar de evaluación de sistemas RAG

| Categoría de prueba | Cobertura en BioRAG |
|---|---|
| Coincidencia exacta ("known-item") | ✅ `literal` |
| Variación de forma de la palabra | ✅ `variante_gramatical`, `typo` |
| Sinónimos / vocabulario distinto | ✅ `sinonimo` |
| Preguntas en lenguaje natural | ✅ `pregunta_natural` |
| Multi-idioma | ✅ `cruce_idioma` |
| Consultas temáticas/conceptuales sin palabras literales | ✅ `por_tema` |
| Casos negativos (control de falsos positivos) | ✅ `negativo` |

## Suite de QA y Benchmarking Determinista

Con el fin de garantizar la estabilidad del motor BioRAG y evitar regresiones en futuras optimizaciones, se ha implementado una suite de control de calidad (QA) y benchmarking formal basada en el paradigma Cranfield (*Known-Item Search*).

### Objetivos y Enfoque Metodológico
	- **Evaluación No Sesgada**: Se aíslan los datos de prueba a través de un archivo baseline estático (`casos_qa_baseline_v1.jsonl`) con un total de **921 casos de prueba reales** mapeados a los nodos del grafo (snapshot congelado 803 nodos; live ~900+).
- **Determinismo Absoluto**:
  - Se fijó el generador de casos mediante una semilla determinista (`random.seed(42)`) para evitar la dispersión estocástica entre corridas.
  - Se forzó el ordenamiento determinista (`ORDER BY concepto`) en las extracciones de base de datos SQL para asegurar la reproducibilidad exacta de las aristas del grafo.
  - La suite realiza la evaluación sobre una copia temporal y aislada de la base de datos activa (`memory_biorag_qa_temp.db`), garantizando que las pruebas no alteren el estado de producción de largo plazo.

### Estructura del Dataset de Benchmarking
El baseline evalúa las siguientes categorías distribuidas para estresar el pipeline de 13 capas y el fallback simbólico:
1. **`literal`** (487 casos): Cobertura total de correspondencia exacta uno-a-uno para cada nodo del cerebro.
2. **`dormido`** (65 casos): Pruebas de despertar cognitivo del nodo y activación en el flujo de evocación.
3. **`typo`** (65 casos): Pruebas de robustez sintáctica inyectando errores de escritura para validar el comparador de Levenshtein.
4. **`sinonimo`** (61 casos): Pruebas de expansión de sinónimos bajo diferentes capas léxicas.
5. **`cruce_idioma`** (8 casos): Validación de la pasarela de traducción bilingüe de WordNet.
6. **`pregunta_natural`** (65 casos): Evocación a través de consultas formuladas de manera natural y conversacional.
7. **`por_tema`** (65 casos): Pruebas conceptuales y asociativas complejas que evalúan el propagador y los pesos sinápticos.
8. **`variante_gramatical`** (65 casos): Variaciones morfológicas de las mismas palabras.
9. **`negativo`** (40 casos): Casos de control sin coincidencia esperada para medir la tasa de falsos positivos (ruido) con un umbral de rechazo estricto de score `< 0.25`.

### Resultados v22.2 Validados (Baseline Completo — ver sección de Benchmark al inicio del README)

> **⚠️ Esta sección históricamente documentó los resultados de v18.0–v22.1.** Los números definitivos y validados de **v22.2** (con normalización global W=1.00, zero data leakage, 921 casos) se encuentran en la sección **📊 Benchmark y Evaluación de Rendimiento** al inicio de este documento.

**Resumen de evolución por versión:**
- **v18.0 Baseline:** `por_tema` 36.92% Recall@5 | GLOBAL 92.96% | Negativo FP 12.5%
- **v22.1 Fix:** `por_tema` 43.08% (+6.16 pp) | GLOBAL 93.64% | Negativo FP 7.5%
- **v22.2 Fix (PRF Capa 3 + exclusión de peso en scoring):** `por_tema` **58.46%** (+21.54 pp sobre v18.0) | GLOBAL **94.55%** | Negativo FP **7.5%**
- **v26.2 (Motor Híbrido PPMI+SVD + QCR Gate):** `por_tema` **67.69%** | GLOBAL **96.03%** | Negativo FP **7.5%**
- **v28.1 (Calibración Conforme + Canal 2):** `por_tema` **86.15%** | GLOBAL **96.71%** | Negativo FP **0.0%**
- **v31.4 (Sustantivos Clave CLI + Tolerancia QCR D4):** `por_tema` **89.23%** | GLOBAL **98.06%** | Negativo FP **0.0%**
- **v32.0 (ACT-R Power Law + Concept Hubs + Fan Effect + Sustantivos Clave):** `por_tema` **100.00%** | `sinonimo` **100.00%** | `cruce_idioma` **100.00%** | GLOBAL **100.00%** | Negativo FP **0.00%** (Cero Alucinación, 0 fallos de recuperación)

**Nota de metodología (leccion consolidada):**
- El baseline decaído de 41.54% era un artefacto de LTD pasivo sin valencia somática.
- El fix `evaluar_qa.py` excluye `peso_sinaptico` del scoring (`ignore_peso_sinaptico=True`), no normaliza pesos: evita FP en `negativo` y mantiene ganancia en `por_tema`.
- La corrección eliminó regresión en Negativo FP: 7.5% (3/40) estable.
- **Deuda técnica abierta:** Variación 61.54% → 58.46% observada en corrida aislada; 4 corridas consecutivas dan 58.46% determinista, pero **causa raíz no identificada** (no fue PYTHONHASHSEED). Pendiente investigación completa para garantía de determinismo bajo carga/distinto orden de casos.



#### Glosario de Métricas de Evaluación
Para facilitar la interpretación de los resultados del benchmark, se definen las siguientes métricas clave:
* **Recall@K (Tasa de Recuperación a K)**: Porcentaje de consultas de prueba donde el nodo correcto de base de datos se encuentra dentro de los primeros $K$ resultados sugeridos por el motor de búsqueda.
  * **Recall@5**: El concepto esperado se ubica entre las primeras 5 opciones (umbral estándar para interfaces que muestran recomendaciones).
  * **Recall@1**: El concepto esperado es devuelto como la primera opción absoluta de búsqueda.
* **MRR (Mean Reciprocal Rank)**: Métrica que evalúa la posición donde aparece el resultado correcto. Se calcula como la media de $\frac{1}{\text{posición}}$. Si el resultado correcto está en el puesto 1, el rango es $1.0$; si está en el 2, es $0.5$. Un MRR cercano a $1.0$ indica que el sistema sitúa los aciertos consistentemente al principio.
* **Fallas / FPs (Falsos Positivos)**:
  * **Fallas**: Número de consultas donde el concepto esperado no se recuperó dentro del Top-5.
  * **FPs (Falsos Positivos)**: En la categoría de *negativos* (ruido), representa el porcentaje de consultas irrelevantes o aleatorias que erróneamente superaron el umbral de rechazo de score ($\ge 0.25$) en lugar de ser completamente filtradas. Un $0.00\%$ de FP significa inmunidad total al ruido.

---

### QA Fase 2: Robustez, Concurrencia y Escala (Fase de Estrés)
La suite estándar de QA (Fase 1) asegura la precisión semántica y la regresión del motor en condiciones ideales. Para certificar la estabilidad en producción frente a cargas adversas, concurrencia de agentes y grandes volúmenes de datos, se implementó y ejecutó la **Fase 2 de QA** (Fuzzing, Concurrencia, Escala y Uso Real).

A continuación se detallan las especificaciones de cada prueba y sus resultados reales obtenidos:

#### 1. Fase 2A: Pruebas Adversariales y Fuzzing (`scripts/fuzz_qa.py`)
* **Qué prueba**: La resiliencia del motor frente a entradas inesperadas, corruptas o dañinas (basura, inyecciones de SQL, límites de tipo, desbalanceo de caracteres, etc.) sin romperse ni alterar la base de datos de producción.
* **Casos de prueba evaluados**: 33 variantes distribuidas en 10 categorías (cadenas vacías o con espacios, textos gigantes de 60K caracteres, comillas dobles desbalanceadas, bytes nulos, inyecciones SQL clásicas y lógicas, emojis y caracteres de alfabetos extranjeros como árabe/chino, formatos JSON de dimensiones rotos, valores numéricos fuera de rango y combinaciones extremas).
* **Criterio de aprobación**: Ningún traceback no controlado (devolución limpia de excepciones manejadas), ejecución por debajo de 5 segundos, y cero mutaciones de estado.
* **Resultado**: **✅ EXITOSO (33/33 Casos Aprobados | 0 Fallas)**.
  * *Rendimiento:* La consulta más pesada (Inyección SQL compleja con mezcla de caracteres) se resolvió y validó de forma segura en **1.45s**; el query gigante de 60,000 caracteres se parseó en **0.72s**. El sistema no se corrompió ni arrojó excepciones no controladas.

#### 2. Fase 2B: Pruebas de Concurrencia (`scripts/concurrencia_qa.py`)
* **Qué prueba**: El comportamiento de lecturas y escrituras simultáneas sobre SQLite (modo WAL) y el transporte asíncrono SSE de MCP para asegurar que no se produzcan bloqueos ni colisiones sinápticas.
* **Casos de prueba evaluados**:
  * 20 hilos ejecutando de manera simultánea 40 operaciones de lecturas, escrituras y ciclos de consolidación directo a la base de datos.
  * 20 clientes concurrentes llamando a través de transporte SSE HTTP (`recordar`, `guardar`, `consolidar`).
  * Despertares concurrentes de nodos en sueño profundo (`estado = 'dormido'`).
* **Criterio de aprobación**: Cero excepciones `database is locked`, consistencia de datos recuperados en hilos individuales y atomicidad en los incrementos sinápticos LTP (evitar dobles despertares).
* **Resultado**: **✅ EXITOSO (0 Colisiones de Escritura | 0 Bloqueos de DB)**.
  * *Rendimiento:* 20 conexiones HTTP concurrentes atendidas e interconectadas en **2.52s**. El nodo en sueño despertó exitosamente y actualizó su peso sináptico de manera atómica (de `0.04` a `0.19`) sin duplicaciones.

#### 3. Fase 2C: Benchmarking de Escala (`scripts/escala_qa.py`)
* **Qué prueba**: Los tiempos de respuesta del motor de búsqueda y del ciclo de sueño en volúmenes crecientes de datos de grafos sintéticos.
* **Resultados de latencia (Segundos por operación en función del volumen)**:

| Operación / Volumen | 1,000 Nodos | 5,000 Nodos | 20,000 Nodos | 50,000 Nodos | Complejidad Estimada |
|---|---|---|---|---|---|
| **Búsqueda estándar (BM25)** | 0.2192s | 0.2154s | 0.0840s | 0.3046s | **O(N log N) [Lineal-Logarítmico]** |
| **Fuzzy / Trigram fallback** | 0.0097s | 0.0171s | 0.0411s | 0.0707s | **O(log N) [Sub-lineal]** |
| **Similitud latente** | 0.0183s | 0.1083s | 0.7407s | 2.5372s | **O(N log N) [Lineal-Logarítmico]** |
| **Ciclo de sueño (Consolidación)**| 1.2472s | 10.9085s | 19.8858s | 42.5133s | **O(N) [Lineal]** |

* **Análisis de Complejidad**:
  * La búsqueda estándar BM25/FTS5 escala de manera excelente, con consultas menores a **0.3s** incluso a 50,000 nodos debido al indexado virtual.
  * El fallback de trigramas fuzzy mantiene tiempos sumamente controlados (**0.07s** a 50,000 nodos).
  * La similitud latente e inferencia en Python constituye el cuello de botella teórico a escala, tardando **2.53s** en 50,000 nodos. Para mitigar esto, se acota la inferencia al subgrafo de candidatos pre-seleccionados por base de datos.
  * El ciclo de sueño (consolidación y análisis de comunidades) a gran escala requiere hasta 42 segundos; no obstante, al ejecutarse en segundo plano (asíncronamente durante la inactividad del agente), no afecta la experiencia del usuario.

#### 4. Fase 2D: Captura de Uso Real en Producción
* **Qué prueba**: Registro de interacciones reales de los agentes con el fin de recopilar consultas complejas que generen falsos positivos o negativos en producción.
* **Implementación**: Se añade una tabla `log_busquedas` en SQLite o archivo `.jsonl` local que guarda de forma pasiva la consulta (`query`), cantidad de resultados e id del primer resultado. El script `scripts/marcar_resultado.py` (con `--stats` y `--limit`) permite al usuario retroalimentar el sistema para agregar el caso como regresión de test permanente en futuras iteraciones.

---

### Instrucciones de Ejecución y Replicabilidad
La suite y herramientas asociadas se encuentran en el directorio `scripts/` (excluidas del control de versiones mediante `.gitignore` para no sobrecargar el repositorio con archivos de datos pesados, pero disponibles de forma local):

- **Ejecutar Suite de Pruebas**:
  ```bash
  ./scripts/run_qa_suite.sh
  ```
- **Regenerar el Dataset Baseline** (Únicamente ante cambios estructurales autorizados en el grafo):
  ```bash
  ./scripts/run_qa_suite.sh --generate-baseline
  ```

---

## Comparativa Histórica de Versiones y Evolución de Métricas

| Métrica | v23.0–v23.1 | v24.1–v25.2 | v26.1 | v28.0–v28.1 | v29.1 | v30.0 | v30.1 | **v33.0 (Estado Actual)** |
|---|---|---|---|---|---|---|---|---|
| Pipeline de búsqueda | 14 capas + SRL | 14 capas + Re-ranking | 14 capas + PPMI+SVD | 14 capas + QCR + Canal 2 | 14 capas + Concept Hubs 5 Ángulos | 14 capas + BM25 Intra-Query | 14 capas + Orden Monotónico + QA Gate | **14 capas + ACT-R + Reranker Multicampo + DimensionHub + Sustantivos Clave Pre-DB** |
| Señales de scoring | 12 (+ SRL) | 12 + Jaccard | 13 (+ PPMI) | 13 (+ PPMI, ADN instalado) | 14 (+ Concept Hub match) | 14 normalizadas intra-query | 14 normalizadas + monotonía garantizada | **14 normalizadas + Monotonía + Multicampo** |
| Nodos | ~614 | ~800+ | ~800+ | ~900+ | ~985 | ~985+ (926 calibrados) | ~985+ (live DB) | **~985+ (live DB)** |
| Tests Unitarios | 117/117 | 117/117 | 112/112 | 16/16 | 33/33 | 34/34 + 4/4 Invariantes | 56/56 PASS + 4/4 Invariantes | **317/317 PASS (100%)** |
| GLOBAL Recall@5 | 96.82% | 97.05% | 96.71% | 96.03% | 95.80% | 95.23% | 95.89% (839/875) | **100.00% (875/875)** |
| GLOBAL Recall@1 | — | — | — | 88.76% | 86.27% | 86.61% | 87.43% | **91.77% (803/875)** |
| GLOBAL MRR | — | — | — | — | — | 0.900 | 0.9073 | **0.950** |
| sinonimo Recall@5 | — | — | — | — | — | 80.00% | 81.82% (45/55) | **100.00% (55/55)** |
| por_tema Recall@5 | ⚠️ 84.62%* | 81.54%–86.15% | 86.15% | 86.15% | 89.23% | 92.31% | 92.31% (60/65) | **100.00% (65/65)** |
| por_tema Recall@1 | — | — | — | — | 49.23% | 70.77% | 70.77% (MRR 0.797) | **67.69% (MRR 0.811)** |
| FP Negativo | 7.5% | 7.5% | 22.5% | 25.0% | 60.0% (sin gate) | 0.00% | 0.00% FP (0/40) | **0.00% FP (0/40)** |
| Concept Hub (Fase 2) | — | — | — | — | 3/3 (100%) | 5/5 TOP-1 (100%) | 5/5 TOP-1 (100%) | **5/5 TOP-1 (100% en puentes registrados)** |
| Abismo Léxico (EXP-Q) | — | — | — | — | — | — | — | **3/3 (100%) Rescatados en contexto expandido** |
| Dependencias ML | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **0 (Python puro + SQLite)** |
| Tools MCP | 30 | 32 | 32 | 33 | 38 | 38 | 38 | **42 tools (+ 2 resources, 1 prompt) — Protocolo Simétrico Pre-DB** |
| Fallos de Recuperación (Top-5) | — | — | — | 35 | — | 44 (pre-fix) | 36 | **0 / 875 (100% Cobertura Top-5)** |

> \* ⚠️ El `84.62%` de v23.0–v23.1 proviene de un snapshot con backfill parcial de predicados (corpus de 614 nodos). El baseline real de `por_tema` sobre el corpus actual (921 casos QA) es **67.69%**; el valor **81.54%** de v24.1–v25.2 corresponde al re-ranking jaccard con protect-r0.
>
> **v30.0 → v30.1 (regresión v30.0 no reportada):** La normalización Min-Max intra-query introducida en v30.0 causó una caída no detectada de 97.39% a 95.23% R@5 (+19 fallos) porque la suite QA no tenía gate de regresión. v30.1 arregla la medición (gate + métricas machine-readable) y el contrato del ranking (orden monotónico), pero la causa raíz de la caída en `typo`/`variante_gramatical` (amplificación ×3.6 de BM25 en pools débiles) sigue abierta.




---

## Licencia

Apache License 2.0 — Copyright 2026 Dennys J. Marquez (dennysjmarquez@gmail.com)
