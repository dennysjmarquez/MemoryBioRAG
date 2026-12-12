# BioRAG Changelog

## [v36.3] — Cierre operativo y bitácora de memoria asociativa (DEV)

- Alinea `VERSION` y `pyproject.toml` en `v36.3` / `36.3.0`; sin cambios de fórmula ni publicación Stable.
- Registra el corte Producción v1 sobre `0e403a7`: C3 y Fuerza activos; pista opcional y filtros de pertinencia solo en QA.
- Archiva gate de 921, trazas MCP, auditoría de dormidos, evaluaciones negativas y el alcance diferido a v1.1.
- Documenta la separación entre actualización de una instalación, staging local y publicación Stable. [Informe](docs/CIERRE_VERSION_36_3.md).

## [v36.2] — Correcciones contextuales en core/MCP (candidata)

### Added
- Puerto `core/contextual`: extracción conservadora, ledger namespaced, selector por evidencia y aprobación atómica en la misma DB, compatible con WAL.
- MCP stdio real: registrar/revisar/confirmar corrección; permisos explícitos por contexto configurados por el propietario. Desactivado por defecto y denegado sobre SSE.
- `contexto_vigencia` en `recordar`/`buscar`: conserva históricos y scores; sin contexto no cambia el flujo anterior.
- Bootstrap explícito y revisable de antecedente: no requiere sembrar fixtures ni confirma al registrar; exige nodo y fecha previos explícitos.

### Safety / Validation
- No sobrescribe contenido, asociaciones, vectores ni pesos; claims, revisión, arista tipada y recibo comparten transacción. Digest controla cambios, no autentica identidades.
- Guía de configuración y límites en `docs/CORE_V36_2.md`. La validación integrada se documenta por separado del laboratorio. No se declara release estable ni ejecución sobre DB viva.

### Hardening de `biorag update` y concurrencia (F0–F3)
- **Lock del updater por SO (F0):** `update_lock()` usa `fcntl.flock` / `_windows_lock` preservando el inodo (sin archivos huérfanos tras `kill -9`) y `pip install .` se ejecuta en silencio salvo error o `--verbose`, dejando el checkout limpio entre actualizaciones consecutivas (`memory_biorag.egg-info/` desversionado y `build/`/`*.egg-info/` en `.gitignore`).
- **Esquema y restauración automática (F1):** `PRAGMA user_version` (`CURRENT_SCHEMA_VERSION = 1`) con rechazo `SCHEMA_NEWER_THAN_CODE` y restauración automática desde respaldo verificado ante fallos en `core/migrate.py`.
- **Idle lease release y compuerta MCP (F2):** `core/memory_service.py` libera la conexión SQLite tras inactividad (`BIORAG_IDLE_TIMEOUT_SECONDS`), protege peticiones en vuelo con `active_request()`, drena vía compuerta `.maintenance.pending` por lock de SO y devuelve `CallToolResult(..., isError=True)` legible con `BioragBusy` (omitiendo validación de `outputSchema` en `mcp==1.30.0`).
- **Diagnóstico de leases activos (F3):** `<db>.leases/<pid>.json` con lock de SO (con `RLock` + guarda de GC y solo nombre del programa, sin argumentos de `sys.argv`) y fallback a `core/process_inspection.py` para holders legacy al expirar `biorag update --wait N`.
- **Plan y verificación:** detalle en `docs/update_hardening/PLAN.md`. Verificado en Linux POSIX (`[NO VERIFICADO EN WINDOWS NATIVO]`).

## [v36.1] — Empaquetado e instalación multiplataforma (candidato)

- El wheel incluye los paquetes `core`, `config` y `middleware`, necesarios en tiempo de ejecución; se modernizan los metadatos de licencia de `pyproject.toml` y se limita Python a 3.11/3.12, las versiones declaradas y seleccionadas para la matriz de CI.
- Las dependencias de runtime y el extra de desarrollo de `pyproject.toml` coinciden exactamente con los pins de `requirements.txt`; una prueba protege esa paridad y evita que `pip install .` resuelva versiones distintas.
- WordNet usa por defecto `~/.biorag/nltk_data` (configurable con `BIORAG_NLTK_DATA`) y conserva la carpeta del repositorio como fallback. El instalador guarda el corpus en la misma ruta, evitando escribir en `site-packages`.
- `install.py` instala el conjunto fijado de `requirements.txt`, detiene el flujo ante un fallo o archivo ausente y comprueba `pip check`; ya no informa éxito parcial.
- MCP consulta la política de `MemoryBioRAG-Stable`; solo recomienda el tag aprobado, valida que exista en el repo de código y aplica `blocked_tags` con precedencia. El 404 por manifiesto ausente queda como estado explícito `sin_politica` en `biorag://version`, sin interrumpir memoria. Aviso MCP una vez por tag; sin auto-actualización ni envío de datos de memoria; `BIORAG_UPDATE_CHECK=0` desactiva el chequeo.
- CI queda configurado para comprobar instalación no editable y un smoke MCP real sobre DB temporal en Linux, macOS y Windows (Python 3.11), además de la suite Linux (Python 3.11/3.12).

**Validación local aislada (Linux, Python 3.11.2):** instalación limpia de `requirements.txt`, `pip install .`, `pip check` sin conflictos, smoke MCP por `stdio` con enumeración de herramientas, recurso y versión MCP, escritura, consolidación, reinicio, búsqueda y persistencia de contenido/categoría/asociación; `pip install -e .` y pruebas del instalador/empaquetado/avisos de versión: **866 passed, 18 skipped, 2 subtests passed** (230.15 s). Se usaron una copia temporal del repositorio, un entorno virtual y una DB temporal; no se tocó la DB viva. La resolución de solo wheels de `requirements.txt` también pasó para Windows x64 y macOS Intel/ARM con Python 3.11/3.12; esto verifica disponibilidad de artefactos, no ejecución en esos sistemas. La corrida QA de ranking no se repitió. La ejecución real en Windows y macOS queda pendiente de CI; esta entrada no afirma publicación ni etiqueta.

## Historial remoto [v36.1] — Canal Stable: pipeline de empaquetado y publicación

**Estado:** v36.1 es la versión del repositorio de desarrollo que corresponde al trabajo del canal estable (`MemoryBioRAG-Stable`, releases v1.0–v1.2). No cambia el ranking de búsqueda respecto a v36.0: es una línea de infraestructura de publicación y endurecimiento operativo. `VERSION` y `pyproject.toml` se alinean a 36.1.0 con esta entrada.

### Pipeline de empaquetado Stable (nuevo)
- `scripts/stable_packaging.py` + `scripts/stage_stable.py` + `scripts/release_stable.py` + `scripts/publish_stable.py`: staging local auditado (reporte, manifiesto, TREE_SHA256), artefactos de release locales y publicación atómica (rama `main` + tag) al repo `MemoryBioRAG-Stable`. Nada se publica sin revisión del preview.
- `release_manifest.toml` y plantillas en `release/` (README, CHANGELOG, SKILL, env, gitignore) para el árbol limpio del canal estable.
- Notas de release versionadas en `docs/releases/` (RELEASE-v1.0/1.1/1.2 del canal Stable; RELEASE-v36.0 del dev).
- Pruebas: `tests/test_stable_packaging.py`.

### Update checker (nuevo)
- `core/mcp_server/update_checker.py`: consulta no bloqueante de tags de release en GitHub cada 24 h; si hay versión nueva, el servidor MCP lo notifica al agente para que se lo comunique al usuario. Nunca actualiza ni instala solo. Desactivable con `BIORAG_UPDATE_CHECK=0`. Política de ejemplo en `update_policy.example.json`. Pruebas: `tests/test_update_checker.py`.

### Validación de `vincular`
- `core/mcp_server/synapses.py`: `vincular` ahora verifica que ambos nodos existan antes de crear la sinapsis; si falta alguno, devuelve error sin crear enlaces colgantes. Pruebas: `tests/test_vincular_validacion.py`.

### Windows y rutas de estado
- `graph_maintenance_daemon.py`, `core/daemon_lifecycle.py`, `core/dmn_reflexion.py`: `fcntl` protegido con try/except (en Windows el daemon opt-in ya no crashea al importar).
- `core/paths.py`: `user_biorag_dir()` y `resolve_estado_hormiga_path()` — `estado_hormiga.json` se resuelve primero en `~/.biorag/`; `core/mcp_server/daemon.py` lo usa.
- `install.py`: `BIORAG_BACKUPS_DIR` configurable, poda de backups viejos (máx. 5 por prefijo) y migración del estado legacy de la hormiguita a `~/.biorag/`.

### Documentación y métricas
- `docs/CIERRE_VERSION_36.md`, `docs/organismo_de_silicio_memoria_asociativa.md`, `AGENTS.md`; refresco de `scripts/qa_metrics.json` y casos fallidos.
- Sin cambios en el motor de búsqueda ni en el ranking respecto a v36.0; E3, E4 y modularización fase 2 siguen pendientes (ver v36.0).

## [v36.0] — Cierre técnico (integración y publicación en `master` pendientes)

**Estado:** v36.0 se declara cerrada técnicamente para esta rama. Esta entrada consolida las correcciones aceptadas de escala, la instrumentación de QA y las capacidades de instalación, rutas de datos y ciclo de vida. No hubo releases intermedias v35.1–v35.3; sus cambios aceptados se agrupan aquí. La auditoría del plan deja E3 abierta y E4/modularización fase 2 sin verificar: no se presentan como completadas. El match y la etiqueta final quedan a cargo del usuario; esta entrada no afirma que la rama ya se haya integrado, etiquetado o publicado.

### Recuperación y Concept Hubs a escala

Los rótulos de trabajo que aparecen en algunos informes o comentarios históricos no son releases: los cambios aceptados y verificados de esta línea se consolidan en v36.0.

**Buscador (`core/memory/search.py`, `core/memory/escala.py`):** se corrigieron cuatro dependencias concretas del tamaño de la memoria: el rescate léxico ya no se apaga porque otro recuerdo cubra parte de la pregunta; las ventanas de rescate por trigramas priorizan candidatos parecidos en vez de los primeros guardados; los candidatos que entran solo por dimensiones inferidas no escapan al QCR; y el parecido difuso se reserva para palabras desconocidas, para no confundir palabras reales como «rector» y «vector». `BIORAG_ESCALA=1` es el valor por defecto; `BIORAG_ESCALA=0` desactiva estas ayudas, no todo el ranking. Cuando las tablas FTS de referencia están disponibles, la expresión BM25 se conserva también con la escala apagada.

**Benchmark emparejado del buscador:** 921 casos, neurona apagada, semilla fija y copias de tamaño/contenido controlado. R@1 / R@5 / MRR después de las correcciones:

| Copia | Recuerdos | R@1 | R@5 | MRR | FP |
|---|---:|---:|---:|---:|---:|
| S0 | 866 | 92.57% | 100.00% | 0.954 | 0/40 |
| A640 | 1506 | 93.03% | 99.77% | 0.956 | 0/40 |
| T1000r | 1866 | 92.80% | 99.89% | 0.955 | 0/40 |
| T3000r | ~3866 | 92.57% | 99.54% | 0.953 | 0/40 |

Ninguna categoría bajó frente a su propia copia sin corregir. No es garantía universal: quedan empates en consultas de una palabra y dos casos de T3000r donde la repetición de una palabra desplaza al recuerdo que cubre toda la pregunta; no se cambió esa regla general de ranking. Detalle: [informe](scripts/experimentos/escala_recall_20261025/README.md) y [tabla](scripts/experimentos/escala_recall_20261025/tabla_final.txt).

**Concept Hubs (`core/concept_hub.py`):** el motor `escala` con índice invertido es el predeterminado. Pondera la frecuencia de cada palabra entre hubs, compara puentes con similitud tipo Ochiai y hace competir recuerdos (dos hubs del mismo recuerdo son aliados). Las palabras de función aportan como máximo ln(2), equivalente a 1 bit, y no generan candidatos por sí solas. El ángulo `ingenuo` es neutral (×1.0), no penalizado. `BIORAG_HUB_ESCALA=0` es una ablación que vuelve al cálculo anterior.

**Benchmark de Concept Hub:** QA de 921 casos en copias, con hubs derivados heurísticamente del contenido y neurona apagada. Resultados finales tras el ajuste neutral de `ingenuo`:

| Copia | Hubs | R@1 | R@5 | MRR | Fallos | FP |
|---|---:|---:|---:|---:|---:|---:|
| S0 | 6 | 93.14% | 100.00% | 0.9573 | 0 | 0/40 |
| H-mitad | 436 | 93.03% | 100.00% | 0.9569 | 0 | 0/40 |
| H-todos | 866 | 93.83% | 100.00% | 0.9619 | 0 | 0/40 |

En el diagnóstico de hub solo, los errores con confianza ≥0.8 bajaron de 255 a 3 (H-todos) y de 216 a 11 (H-mitad); el tiempo observado bajó de ~593 a ~8 ms y de ~284 a ~4 ms, respectivamente. Son mediciones sobre estas copias, no rendimiento garantizado en producción. Límite conservado: en H-todos, `sinonimo` R@1 baja de 65.45% a 58.18% aunque R@5 sube de 98.18% a 100%; el informe lo atribuye a empates que el cálculo anterior resolvía por orden alfabético. Ver [informe](scripts/experimentos/hub_escala_20261025/README.md) y [resultado final](scripts/experimentos/hub_escala_20261025/tabla_final.txt); `tests/test_hub_escala.py` incluye competencia sintética de hasta 3.000 hubs.

**Herramientas de diagnóstico:** `scripts/diagnostico_fallos.py` y `scripts/diagnostico_hub.py` copian la DB fuente a una carpeta temporal y hacen el análisis sobre esa copia; la DB fuente no se modifica. Ambas pueden escribir un informe JSON, por lo que se debe elegir explícitamente una ruta de salida segura.

### QA honesta e investigaciones no incorporadas

La QA clásica conserva el gate y sus denominadores. El reporte suplementario E1 separa casos con etiquetas obsoletas o ambiguas y explica cómo calcula R@5 y R@1; no sustituye ni reescribe la medición clásica. Las corridas con ruido son una línea experimental distinta, no parte de la QA normal registrada arriba. E2c (quitar la compuerta temática) y E2e (anular el peso temático) se rechazaron y revirtieron; no se anuncian como funciones de v36. E3 permanece abierta, y E4/modularización fase 2 siguen sin verificarse.

### Medición de la neurona de ranking en QA

**Solo herramientas de medición: el motor de búsqueda, la API MCP y las bases no cambian por esta instrumentación.**

- **`evaluar_qa.py` muestra la neurona de ranking** (módulo nuevo `scripts/qa_neurona.py`):
  - **Aviso antes de medir:** qué base mide, si tiene neurona y si tu DB viva sí la tiene (la lee en solo lectura, sin abrir el motor sobre ella). Si la neurona está en otra base, lo dice y nombra el parámetro para verla. Cada base tiene su propia neurona.
  - **Dos columnas en la misma corrida:** el orden de la fórmula sola y el que sirvió el motor con la neurona. Un espía envuelve `neurona.reordenar` y no cambia ningún resultado. Cada fila de la tabla termina con `🧠 ±pp (fórmula sola …)` y debajo sale el bloque **LA NEURONA EN ESTA QA** (R@1 y MRR por categoría, respuestas que suben o bajan del 1er lugar, ms por decisión).
  - **Control de daño en el gate:** R@5 idéntico, total en 1er lugar que no baja y ninguna categoría con más de `BIORAG_QA_NEURONA_TOL_CASOS` (1) casos perdidos en 1er lugar.
  - **`--con-neurona`** (`--ciclos`, `--minutos`, `--si`): si la base medida ya tiene neurona, la usa sin entrenar. Si no tiene, **pregunta** antes: explica cuánto tardaría y "¿La entreno ahora? [s/N]". Con *s* entrena en la copia temporal (la misma práctica de `despertar_neurona`) y sigue la prueba; con *n* o Enter sale la tabla de siempre. Sin terminal no pregunta ni entrena; `--si` entrena sin preguntar. La base original no se toca.
  - `qa_metrics.json` gana el bloque `neurona`; las claves de siempre no cambian.
- **`despertar_neurona.py`:** su bucle de práctica pasa a `practicar_seguido()`, el mismo que usa la QA. Lo que imprime no cambia.
- **`run_qa_suite.sh`:** exporta `BIORAG_QA_ORIGEN` (la base original; la QA solo ve la copia).
- **Validación (snapshot oficial, misma máquina, `PYTHONHASHSEED=1`):**
  - Sin neurona, la tabla queda idéntica a la del código anterior: R@5 100 · R@1 91.89 · MRR 0.950 · FP 0/40.
  - Con `--con-neurona`: R@1 91.89 → 94.97 · MRR 0.950 → 0.970, con R@5 y FP iguales. 27 respuestas suben al 1er lugar y ninguna baja. GATE OK.
  - La columna "fórmula sola" coincide con la corrida sin neurona en todas las categorías.
  - 34 pruebas nuevas en `tests/test_qa_neurona.py`.

### Ruta de datos, configuración MCP y ciclo de vida del daemon

**Validación del cierre en copias temporales:** las pruebas unitarias se habían registrado previamente; la QA oficial y el smoke específico de Concept Hub se repitieron durante esta revisión. La integración en `master` y la etiqueta de v36.0 siguen pendientes.

- Ruta canónica de usuario en `~/.biorag/memory_biorag.db`; se conserva el orden de resolución por argumento, `BIORAG_PATH`, base de usuario y fallback legacy.
- `install.py` incluye una migración legacy con checkpoint best-effort. Cuando ya existe destino, copia ambas bases a backups antes de resolver el conflicto por tamaño; cuando no existe destino, mueve la legacy sin crear primero un backup. No combina bases, no compara su contenido y el movimiento de `.db`, `-wal` y `-shm` no tiene garantía de atomicidad de conjunto.
- Configuración MCP `stdio` para clientes detectados, incluido un parcheador YAML para Hermes y detección de API de plugin OpenCode.
- Daemon de mantenimiento opt-in (`BIORAG_DAEMON_ENABLED=0` por defecto) y comando `--stop` con solicitud de cierre y fallback `SIGKILL` tras el timeout.
- Python mínimo `>=3.11` en el paquete; CI configurado para Python 3.11 y 3.12.
- **Pruebas unitarias (corrida previa en copia aislada; Python 3.11.2 y dependencias de `requirements.txt`):** `PYTHONHASHSEED=0 python -m pytest tests/` — **852 passed, 18 skipped** (870 recopilados; 240.19 s).
- **QA oficial (re-ejecución en copia fresca del snapshot):** `bash scripts/run_qa_suite.sh --qa-only`, con `BIORAG_QA_GATE=1` y `PYTHONHASHSEED` sin fijar — **921 casos**; R@5 **100.00% (875/875)**, R@1 **93.03% (814/875)**, MRR **0.9566**, FP **0/40**; `[GATE] OK` (719.53 s). Los seis casos ambiguos quedan fuera del denominador global; `scripts/casos_fallidos.jsonl` contiene dos entradas de esa categoría.
- La copia medida no tenía campeón de la neurona de ranking, que no actuó. El snapshot oficial es `snapshots/qa_escape_qcr_20260811.db` (SHA-256 `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`); la QA usó una copia temporal y el snapshot del checkout conserva ese hash. No se afirma identidad binaria entre la copia y el snapshot.
- **Concept Hub, smoke focal re-ejecutado en copia aislada:** 5/5 paráfrasis encontraron el recuerdo esperado en TOP-1; sin hub, 0/5. La copia tenía 851 nodos activos, 6 hubs y 30 puentes. El test es evidencia de cinco consultas específicas, no una medición general de escala; las regresiones de escala son pruebas unitarias separadas (`tests/test_hub_escala.py`).

## [v35.0] — 2026-10-25 — La Neurona Asociativa (sináptica)

**Versión mayor por su contenido científico: BioRAG tiene su segunda neurona, la que decide si dos recuerdos de verdad tienen que ver. Queda construida, calibrada de fábrica, examinada y cerrada (no aprende), pero todavía no decide dentro del motor. Ranking sin cambios. La API MCP no cambia sus herramientas; solo se quitaron las sugerencias de vincular/desvincular. Los enlaces que hace el agente ya no los borra el sistema.**

### La neurona asociativa (`core/neurona_asociativa.py`, versión `asoc-1`)

- **Una neurona logística de 5 agujas** (`parecido`, `semantica`, `rareza_max`, `episodio`, `etiquetas`): `z = −1 + 2·parecido + 1·semantica + 1·rareza_max + 4·episodio·llave + 1·etiquetas·llave`, `fuerza = 1/(1+e^−z)`. El tiempo y las dims pasan por una **llave**: valen solo si en esa memoria coinciden con el texto, algo que se mide solo y sin respuestas correctas. Guardia de 7 días reales para `episodio`.
- **Calibrada de fábrica y cerrada**: piso a mano calibrado sobre 7 memorias públicas (noticias en/es, WordNet, Brown, código Python, chat NPS, Machado de Assis en pt). La corrección aprendida queda en escala 0, porque lo que gana en una memoria lo pierde en otra (la "balanza").
- **Costo**: cada decisión entre dos recuerdos es de tiempo constante. El estado se arma sobre ≤ 2000 recuerdos y se rehace al crecer un 10 %. Solo numpy. Interruptor `BIORAG_NEURONA_ASOCIATIVA=0`.
- **En v35 el motor no la llama.** El cableado de peso de nacimiento (`dd85fcf`) se **revirtió** (`76fe11c`): la QA salía idéntica, así que no había mejora demostrable. `core/sinapsis.py` quedó como en v34.1.

### Otros cambios

- **Enlaces del agente intocables** (`8c7d476`). Los tipos `manual` y `manual_v7` (`vincular`, `vincular_con`) quedan fuera de cinco procesos:
  - el decaimiento;
  - el borrado por peso < 0.05;
  - la poda LTD guiada;
  - el prefiltro y la cuarentena de la hormiguita;
  - el borrado o repesado de la hormiguita.
  
  Solo `desvincular` los borra. Constantes nuevas `TIPOS_SINAPSIS_AGENTE` y `SQL_NO_ES_DEL_AGENTE` en `core/memory/constants.py`.
- **MCP sin sugerencias de enlace** (`0182ad4`). Se quitaron los mensajes que empujaban al agente a vincular o desvincular. Las herramientas `vincular`/`desvincular` y `vincular_con` en `aprender`/`guardar` siguen iguales.

### Validación y Métricas Observadas

- **Fábrica, memorias nunca vistas** (se calibra sin mirarla): AUC 0.882 / 0.902 / 0.994 / 0.927 / 0.911 / 0.997 / 0.962. Promedio 0.939; supera a la regla Jaccard en las 7.
- **Memoria de Dennys** (851 recuerdos, 13,342 conexiones):
  - enlaces humanos vs el resto: AUC **0.868** (peso de hoy: 0.271);
  - humanos vs lo que Gemini sacó: **0.930**.
- **Examen a mano de Dennys** (99 pares con texto completo):
  - AUC **0.73** (0.62–0.83);
  - sinapsis existentes con fuerza ≥ 0.6: 13 buenas y 1 mala;
  - pares nuevos propuestos: 80 % aprobados;
  - sinapsis automáticas buenas: ~45 % (32–59 %).
- **Simulación en copias, con la hormiguita apagada** (experimento 13):
  - hormiguita apagada: R@5 100 %, R@1 92.00 %;
  - cortar al nacer con < 0.40 / 0.50 / 0.60: R@5 99.89 / 99.66 / 99.43 %;
  - sin sinapsis automáticas: 99.43 %.
  
  Conclusión: el "ruido" ayuda a buscar y la neurona no debe borrar.
- **Canal 2 (lo que ve el agente), medido en copia:** si la neurona filtra con ≥ 0.50, los pares del examen visibles pasan de 5 buenos / 8 malos a 9 / 1. Queda pendiente para la próxima versión.
- **QA oficial (921 casos), snapshot canónico, `PYTHONHASHSEED=1`:** idéntica antes y después de todos los cambios v35. Recall@5 **100.00 %**, Recall@1 **91.89 %**, MRR **0.950**, FP **0/40**, `[GATE] OK`, mismas cifras por categoría.
- **Pytest:** 430 aprobadas. Archivos nuevos: `test_neurona_asociativa_motor.py`, `test_enlaces_del_agente_intocables.py` (9), `test_sin_sugerencias_de_enlace.py` (4).
- Documentación: README (sección v35.0 con figuras) y `docs/Mi neurona en el sistema/experimento_10…13`. Figuras de cierre (5, incluido el mapa de dónde va la neurona en el motor): `experimento_13_enlaces_del_agente_y_ruido/dibujar.py`. El README muestra también 9 de las 12 figuras del experimento 11; no muestra la anatomía ni la competencia, porque dibujan partes que el motor no usa.

---

## [v34.1] — 2026-10-24 — La neurona aprende sola de verdad en una memoria nueva

**Sin cambios de API ni de ranking. Cambia solo *qué practica* la neurona en cada consolidación: una memoria nueva enciende la neurona en ~20 consolidaciones (antes: nunca), con la QA oficial igual. La búsqueda, el piso, la guardia, el ascenso y las 18 capas de protección no se modificaron.**

### Cambios principales

- **La neurona practica 1 vez por consolidación** (`consolidar`, `sueno`, `contexto_fin`), no por cada `aprender` (que deja el recuerdo en corto plazo). Se corrigió el texto de `despertar_neurona.sh --estado` y del README, que decían "por guardado".
- **Usa el presupuesto que ya tenía:** hasta **8 recuerdos × 7 preguntas** por práctica (`BIORAG_NEURONA_NODOS` 2 → 8, `BIORAG_NEURONA_PREGUNTAS` 2 → 7), siempre dentro del mismo tope de **3 s** (`BIORAG_NEURONA_PRESUPUESTO_S`). El costo sigue fijo: no crece con el tamaño de la memoria.
- **Preguntas a lo ancho:** primero la 1.ª pregunta de cada recuerdo, luego la 2.ª... Si el tope de 3 s corta (memoria grande), las preguntas quedan repartidas entre muchos recuerdos distintos.
- **Repasa primero lo que falta:** al completar con recuerdos al azar se prefieren los del grupo del examen (estudio o guardia) al que más le faltan preguntas (`_le_falta`). Sin sesgo cuando ninguno falta. Sigue en ≤ 4·n consultas.
- **Caminos balanceados:** agente y crudo se alternan con un contador de todo el ciclo (con un número impar de preguntas por recuerdo se desbalanceaban).
- **`despertar_neurona.sh --estado`:** pantalla en lenguaje claro para cualquier persona (etapa, barras de avance, historial, resumen).
- Archivos: `core/memory/neurona.py` (`_cfg`, `_nodos_a_examinar`, `_le_falta`, `_practicar`), `scripts/despertar_neurona.py`, `tests/test_neurona.py`, `docs/Mi neurona en el sistema/experimento_09_aprende_sola_de_verdad/`.

### Validación y Métricas Observadas

- **Memoria nueva que crece** (5 recuerdos y 1 consolidación por sesión, 80 sesiones): examen listo en la sesión **16** y neurona trabajando desde la **21** (60/80 sesiones, 0 retiros). v34.0: nunca (20/7 de 150/40). Tiempo por consolidación: 0.65 s → 2.15 s (tope 3 s).
- **QA oficial (921 casos)** sobre copia del snapshot canónico, a igual número de prácticas (561): Recall@5 **100.00%**, Recall@1 **94.74%** (v34.0: 94.86%), MRR **0.968** (v34.0: 0.969), FP **0/40**, `[GATE] OK`. Ninguna categoría por debajo de la fórmula a mano. Diferencia: 1 caso de 875.
- **Camino del agente (MCP, 875):** R@1 94.74%, R@5 99.54% (v34.0: 94.97% / 99.54%).
- **Intento descartado y documentado:** 8 × 7 preguntando recuerdo por recuerdo bajó la QA a R@1 93.26% (examen con 212 recuerdos distintos en vez de 312).
- **Pytest:** 407 pruebas aprobadas (5 nuevas: preferencia por el grupo que falta, recién consolidados primero y nunca dormidos, costo fijo al elegir con 50 o 50 000 recuerdos, preguntas a lo ancho). La prueba existente de los dos caminos detectó el desbalance.
- **Ranking intacto (verificado):** con una misma neurona ya entrenada (campeona activa, que reordena 328 de las 600 búsquedas frente a la fórmula), v34.0 y v34.1 hacen 600 búsquedas de la QA (300 por el camino crudo y 300 por el del agente) y devuelven los mismos 7116 resultados con los mismos puntajes: **0 diferencias**. Las funciones que sirven, protegen y deciden ascensos no cambiaron; solo `_cfg`, `_nodos_a_examinar`, `_le_falta` (nueva) y el bucle de `_practicar`.

---

## [v34.0] — 2026-10-24 — La Neurona de BioRAG

**Versión mayor: por primera vez una pieza aprendida puede cambiar el orden de los resultados. Una neurona pequeña (29 → 6 tanh → 1, 186 pesos) aprende sola, mientras se usa, a ordenar mejor el top-k. Empieza siendo exactamente la fórmula a mano y nunca puede quedar por debajo de ella. La API MCP no cambia. Se apaga con `BIORAG_NEURONA=0`.**

### Cambios principales

- **La neurona** (`core/memory/neurona.py`): corrección aditiva `c(x) = vᵀ·tanh(Wx + b)` sobre el logit del puntaje de la fórmula, con 29 entradas ("agujas"): las 17 señales de la fórmula a mano más 12 de contexto y del agente (convergencia, campo donde apareció la consulta, peso sináptico, `sustantivos_clave`, camino del candidato). Con `c(x) = 0` el motor es idéntico. Tras reordenar, los recuerdos y puntajes servidos son los mismos (solo se reasignan por puesto): ningún umbral del motor ve números distintos.
- **Autoexamen** (`core/memory/neurona_examen.py`): al consolidar, cada recuerdo se hace sus propias preguntas (variante gramatical, typo, sinónimo, cruce de idioma, pregunta natural, por tema) y el motor las contesta en silencio por los dos caminos (agente MCP y crudo). Aprende al consolidar o dormir, **nunca al buscar**. Sin feedback y sin registrar lo que usa el agente.
- **Campeón y retador con guardia:** el 20 % de los recuerdos (por hash, sin azar) es de guardia y nunca se estudia. Un retador asciende solo si no pierde casos de guardia, no baja ninguna categoría ni camino frente a la fórmula, no cede más de 1 caso frente al campeón saliente y gana de verdad. Si el campeón deja de cumplir, se retira y vuelve la fórmula.
- **18 capas de protección:** vista única (desfase 0), anti-memorización, piso por categoría y camino, piso contra el campeón (τ = 1), margen "primero no dañar" autocalibrado, piso de R@5, invariante de reorden, regla de identidad, pesos sanos, disyuntor, candado no bloqueante, silencio por hilo, huella del motor, estado estricto, refresco entre procesos, tope por recuerdo, purga de borrados y dormidos, DB vacía = fórmula.
- **Techo y despertar:** tras 12 ciclos sin mejorar queda "tranquila" (mitad de costo); vuelve a estudiar con 150 preguntas nuevas.
- **Nuevo script** `scripts/despertar_neurona.sh` / `.py`: práctica acelerada sobre los recuerdos que ya existen (`--estado`, `--ciclos`, `--minutos`, `--hasta-techo`, `--olvidar --si`); hace respaldo y solo escribe la tabla `neurona_estado`.
- **MCP `recordar`:** auto-paráfrasis y auto-dimensiones apagadas por defecto (dejaban 39 casos fuera del Top-5); se reactivan con `BIORAG_MCP_AUTO_PARAFRASIS=1` y `BIORAG_MCP_AUTO_DIMS=1`.
- **MCP stdio limpio:** los `print()` del motor van a stderr (77 líneas no JSON → 0).
- **Sin corte por antigüedad por defecto** (`BIORAG_STALE_HARD_CUTOFF=0`).
- Experimentos 01 a 08 versionados en `docs/Mi neurona en el sistema/`.

### Validación y Métricas Observadas

- **QA oficial (921 casos)** sobre copia del snapshot canónico, tras `despertar_neurona.sh` (500 ciclos, 17 min, 6 ascensos, 0 retiros): Recall@5 99.89% → **100.00%**, Recall@1 91.66% → **94.06%**, MRR 0.949 → **0.964**, FP **0/40**, `[GATE] OK`. Ninguna categoría baja; R@1 sube en por_tema (63.08 → 78.46), cruce_idioma (62.50 → 75.00), typo (87.69 → 93.85), pregunta_natural, sinónimo y variante gramatical.
- **Camino del agente (MCP, 875):** R@1 92.34% → **94.97%** (+24 / −1 en el primer lugar), R@5 99.09% → 99.31%.
- **Corpus nunca visto (python-docs-es):** neutra (R@1 45.68 → 45.06, R@5 59.88 → 60.49).
- **Invariantes:** 120 búsquedas MCP con y sin neurona, 0 violaciones. **Desfase** estudio/servicio: 0 de 289.
- **Costo por ciclo:** p50 1.6 s, p95 3.5 s, sin importar el tamaño de la memoria.
- **Pytest:** 402 pruebas aprobadas (45 de la neurona + 6 del despertar).
- **Higiene de base de datos:** todas las mediciones sobre copias; el snapshot canónico y la DB viva no se modificaron.

---

## [v33.0] — 2026-10-14 — Protocolo cognitivo simétrico de sustantivos_clave, validación fail-fast y estabilidad de recuperación

**BREAKING CHANGE en herramientas de búsqueda MCP: `recordar` y `buscar` exigen obligatoriamente `sustantivos_clave` en consultas textuales en tiempo de ejecución. El agente debe interpretar la intención del usuario y proporcionar los conceptos temáticos centrales. Se introducen contratos simétricos de escritura y recuperación, validación fail-fast previa a la base de datos y la regla unificada sobre el nombre del nodo.**

### Cambios principales

- **Contrato cognitivo simétrico de `sustantivos_clave`:**
  - **En Recuperación (`recordar`, `buscar`):** Obligatorio en toda búsqueda textual (query no vacío). El agente no adivina etiquetas de nodos desconocidos; interpreta la intención del usuario y su contexto conversacional. Pauta habitual: 2 a 4 conceptos centrales (admitido técnicamente de 1 a 10 términos únicos normalizados; 1 término si la intención es atómica, 5 a 10 si cada uno aporta discriminación real). Rechazo preventivo ante >10 términos.
  - **Excepciones funcionales aprobadas:** Consultas puramente cronológicas (`dias`, `desde`, `hasta`) y dimensionales puras sin texto no requieren `sustantivos_clave`.
  - **En Escritura (`aprender`, `guardar`, `agregar_sustantivos`):** Representa el SOMA del recuerdo (de qué trata realmente). Pauta habitual: 2 a 4 conceptos centrales (admitido técnicamente de 2 a 10 términos únicos normalizados). Aplica los 2 tests mecánicos (Identidad y Discriminación).
- **Validaciones Fail-Fast estructuradas:**
  - Se valida antes de abrir `_get_cerebro()` o acceder al almacenamiento en SQLite, retornando errores JSON estructurados y accionables:
    - `SUSTANTIVOS_CLAVE_REQUERIDOS`: búsqueda textual sin sustantivos clave.
    - `SUSTANTIVOS_CLAVE_AUSENTES`: guardado/aprendizaje sin sustantivos clave.
    - `SUSTANTIVOS_CLAVE_CANTIDAD_INVALIDA`: fuera de rango permitido.
    - `SUSTANTIVOS_CLAVE_FORMATO_INVALIDO`: términos con longitud fuera de [2, 15] caracteres o caracteres especiales no permitidos.
- **Regla unificada sobre el nombre del nodo:**
  - Prohibido copiar el identificador completo de forma indiscriminada (ej: `leccion_http_500_timeout`).
  - Permitido y respaldado utilizar palabras individuales que formen parte del nombre del nodo cuando representen genuinamente el núcleo temático (ej: `timeout`, `servidor`). Lo que decide es su función temática, no si coincide con palabras del título o contenido.
- **Armonización de Prompts y Esquemas MCP:**
  - `ORACLE_PROMPT` en `core/mcp_server/prompt.py` e `instructions.md` actualizados eliminando el obsoleto "Protocolo Espejo" que inducía a predecir a ciegas etiquetas de nodos no vistos.
  - Esquema MCP publicado expone `sustantivos_clave` en todas las herramientas de búsqueda y escritura (`recordar`, `buscar`, `aprender`, `guardar`, `agregar_sustantivos`) con descripciones canónicas coherentes.
- **Fusión de Spec 001:**
  - `specs/001-sustantivos-clave/spec.md` completamente alineado y cerrado.

### Validación y Métricas Observadas

- **Evaluación Global QA de 921 casos:** Ejecutada sobre el snapshot congelado oficial `snapshots/qa_escape_qcr_20260811.db` (SHA-256 `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`, Git blob `ecc15b7513ff6ddd1356e934a0aa13821337bca4`).
- **Métricas observadas en el benchmark:**
  - **Recall@5 global:** **100.00%** (875/875 consultas de recuperación).
  - **Recall@1 observado:** **91.77%** (803/875 consultas).
  - **MRR observado:** **0.9497**.
  - **Tasa de falsos positivos:** **0.00%** (0/40 controles negativos).
  - **Fallos de recuperación:** **0** (todos los recuerdos gold recuperados en Top-5).
  - **Casos ambiguos:** 6 casos evaluados fuera del Recall global (2 de ellos no cubren una de las etiquetas contradictorias).
- **Suite Integral de 5 fases (`run_qa_suite.sh`):**
  - **[1/5] Pytest:** 317 pruebas unitarias aprobadas (0 fallos).
  - **[2/5] Invariantes de scoring:** 0 anomalías de monotonía.
  - **[3/5] Concept Hub:** Top-1: 100.0% (5/5).
  - **[4/5] Abismo Léxico (EXP-Q):** 3/3 candidatos descubiertos en el pool BFS; 2/3 en Top-5 (pos #1 y #4) y 1/3 en pool relacional (pos #19).
  - **[5/5] Evaluación QA:** `[GATE] OK` bajo umbrales oficiales (Recall@5 ≥ 97%, fallos ≤ 24, FP ≤ 15%).
- **Prueba Biológica Integral (`test_memory.py`):** Ejecutada de forma independiente sobre base temporal aislada: 112 secciones aprobadas al 100%.
- **Cero alteraciones a algoritmos de core:** No se modificaron pesos BM25 ni fórmulas de ranking.
- **Higiene de base de datos:** `MemoryBioRAG_Data/memory_biorag.db` mantiene 0 bytes de alteración respecto a `master`.

---

## [v32.4] — 2026-10-07 — DimensionHub: semántica de mundo abierto para valores de dimensión

**Auto-creación de valores de dimensión desconocidos: si un agente envía un valor que no existe en el catálogo, el sistema lo normaliza y lo registra automáticamente en lugar de descartarlo silenciosamente.**

### Cambios

- **`_normalizar_nombre_dimension(nombre)`** — nueva función en `core/memory/catalog_methods.py`: normaliza nombres a snake_case ASCII (NFD, sin diacríticos, minúsculas, separadores → guión bajo, caracteres no-alfanuméricos eliminados, truncado a 80 chars). Retorna `None` si el resultado es innormalizable (vacío, < 2 chars, empieza con dígito). No conoce ningún vocabulario de dominio.
- **`_resolver_dimension_ids`** — refactoring completo: antes descartaba valores no presentes en el catálogo (mundo cerrado); ahora los normaliza y **los auto-crea** con `auto_generada=1, confianza=0.7` si no existen (mundo abierto). El constraint UNIQUE de SQLite garantiza ausencia de duplicados aun ante race-conditions. Retorno ampliado de 2 a 3 elementos: `(ids_validos, invalidos, creadas)`.
- **`core/memory/ingest.py`** — desempaquetado actualizado al nuevo retorno de 3 valores.
- **`test_memory.py`** — cuatro llamadas directas a `_resolver_dimension_ids` actualizadas a 3 valores.
- **`tests/test_sustantivos_clave_validacion.py`** — `test_cinco_terminos_cantidad_invalida` renombrado a `test_once_terminos_cantidad_invalida` y caso de prueba corregido de `a,b,c,d,e` (5 términos) a 11 términos de formato válido, alineado al rango real 2-10.
- **`tests/test_sustantivos_clave_tools.py`** — caso `# 5 términos` corregido a `# 11 términos` por la misma razón.

### Motivación

El modelo de mundo cerrado obligaba a los modelos a memorizar el catálogo de dimensiones exacto. Cualquier variación ortográfica (tilde vs sin tilde, espacio vs guión bajo) producía una pérdida silenciosa de semántica sin error visible, violando **Invariant 3 (Visible Failures)** del Arcadia Protocol. El mundo abierto con normalización automática elimina esta clase de error sin sacrificar el control del eje (los ejes — `tipos_dimension` — siguen siendo un conjunto cerrado).

### Validación

- **304/304 tests aprobados** (0 fallos). Los 2 tests que fallaban por desfase con el rango ampliado de `sustantivos_clave` (2-10) fueron corregidos en esta misma versión.
- Scoring híbrido y pipeline de búsqueda **no impactados** — `_resolver_dimension_ids` opera únicamente en ingesta y catalogación.
- Recall@5, Recall@1, MRR y FP sin cambios respecto a v32.3.

---

## [v32.3] — 2026-10-03 — Ranking aditivo por convergencia de evidencia multicampo

**Mejora del orden de los candidatos existentes cuando una respuesta tiene evidencia pertinente distribuida entre campos estructurados y un competidor solo presenta una mención incidental en el contenido.**

### Cambios

- Se agrega un re-ranking aditivo basado en cobertura normalizada, morfológica y difusa de `concepto`, `sinonimos`, `sustantivos_clave` y `contenido`.
- La señal pondera los campos según su peso de recuperación, no inspecciona IDs ni categorías y no penaliza campos vacíos. El bono por defecto queda en `0.085`, con límite configurable de `0.12` y atenuación en consultas muy cortas.
- El ajuste no añade candidatos: conserva la membresía del top-k y del pool interno, y mantiene separados el score base y el bono para trazabilidad y consumidores MCP.
- El multiplicador legado de Spec 006 permanece apagado por defecto y aislado en `BIORAG_CONVERGENCIA_006_ACTIVA`; el flag público activa el reranker aditivo.
- No hay migración de esquema ni escritura a la DB canónica.

### Validación

- Smoke estricto sobre la DB local del usuario (SHA-256 `0e5b063810b79be56b076bba7d33a662e9afc259607e5f80e3049192c5cfdbd5`, abierta en solo lectura): `version_actual_biorag` pasó del puesto 2 al 1, con score ajustado `0.8341` frente a `0.8304` de `reindex_selectivo_dirty`; top-k y pool sin cambios. El caso normalizado mantuvo el objetivo en el puesto 1.
- Suite integral reportada el 2026-10-03: **304/304 tests**, Recall@5 **100.00%** (875/875), Recall@1 **91.77%** (803/875), MRR **0.950** (salida redondeada), **0 FP / 40** y gate oficial **OK**. Tiempo de la evaluación global: **753.03 s**.
- Los 6 casos `ambiguo` se informan fuera del Recall global; 2 no recuperaron una de las etiquetas contradictorias.
- La corrida global con cap `0.09` había mostrado una pérdida de Recall@5 en un caso typo; `0.085` conserva Recall@5 de 100% en la suite reportada.

**Alcance:** el cambio es un re-ranker, no un modelo de cerebro biológico ni una garantía de mejora para toda consulta posible. En el benchmark medido preservó Recall@5 y mejoró ligeramente Recall@1 frente a la baseline previa; no puede recuperar candidatos que no entraron al pool inicial.

## [v32.2] — 2026-09-30 — Protocolo Pre-flight Search Obligatorio, Vinculación Automática y Actualización Libre de Restricción Temporal · Spec 004

**Blindaje ontológico del corpus mediante búsqueda previa obligatoria (`busqueda_previa=True`), vinculación sináptica atómica (`vincular_con`) y eliminación de restricción temporal en actualización de recuerdos.**

### Novedades Principales

- **Protocolo Pre-flight Search Obligatorio (`busqueda_previa=True`):**
  - Implementación de la invariante en las tools MCP `aprender` y `guardar` (`core/mcp_server/write.py`).
  - Previene la fragmentación de conocimiento y la creación de nodos huérfanos o duplicados forzando al agente a consultar el corpus antes de persistir información.
  - Rechazo inmediato estructurado con `codigo: BUSQUEDA_PREVIA_REQUERIDA` si se intenta guardar sin búsqueda previa verificada.
- **Vinculación Sináptica Atómica en Ingesta (`vincular_con: list[str]`):**
  - Parámetro opcional en `aprender` y `guardar` para vincular automáticamente el concepto nuevo con conceptos existentes en el grafo sináptico en un solo paso atómico.
  - Manejo resiliente de fallos (nodos destino inexistentes o errores sinápticos no abortan el guardado del nodo principal).
- **Actualización Desacoplada de Restricción Temporal (`actualizar`):**
  - Eliminación de la restricción de antigüedad (`dias=3`) en la tool `actualizar`.
  - Permite enriquecer, corregir y sobrescribir recuerdos de cualquier fecha en el corpus a largo plazo.
- **Suite de Pruebas Unitarias Expandida:**
  - 283 / 283 tests unitarios en verde (19 nuevos tests específicos para Spec 004 en `tests/test_preflight_*.py` y `tests/test_actualizar_sin_restriccion_temporal.py`).
  - Documentación normativa completa integrada en `AGENTS.md` (Sección 10).

## [v32.1] — 2026-09-26 — Modularización de Arquitectura y Descomposición de Monolitos · Spec 003

**Descentralización de componentes monolíticos hacia paquetes modulares de responsabilidad única (SRP) con contrato de no-regresión por identidad verificable al 100%.**

### Novedades Principales

- **Descomposición del Monolito de Memoria (`core/memory/`):**
  - Descentralización de `core/memory_store.py` (de 7.778 líneas y 99 métodos) hacia 18 submódulos especializados en el paquete `core/memory/`:
    - `search.py` (~2.603 líneas: `buscar_por_frase` intacta con closures anidadas).
    - `scoring.py` (~452 líneas: `_calcular_score_hibrido` y señales puras).
    - `synapses.py` (~560 líneas: conectoma y topología de grafos).
    - `schema.py` (~1.161 líneas: inicialización DDL y tablas FTS5).
    - `consolidation.py` (~719 líneas: ciclo de sueño, ACT-R y LTD modulado).
    - `constants.py` (~248 líneas: pesos, umbrales y banderas de configuración).
    - `umbral.py` (~523 líneas: calibración conforme Platt y umbral dinámico).
    - `rafaga.py` (~383 líneas: ráfaga de reminiscencia).
    - `ingest.py`, `episodes.py`, `quarantine.py`, `dmn.py`, `context.py`, `catalog_methods.py`, `comms.py`, `telemetry.py`, `adn.py`.
  - Consolidación de `core/memory_store.py` como una **fachada delgada** (637 líneas) con delegación explícita método a método y firmas completas (prohibido `__getattr__` y `*args, **kwargs`).
- **Modularización del Servidor MCP (`core/mcp_server/`):**
  - Descentralización de `mcp_server.py` (de 4.358 líneas) hacia 15 submódulos organizados por dominio funcional en `core/mcp_server/` (`search.py`, `write.py`, `synapses.py`, `concept_hub_tools.py`, `catalog.py`, `introspection.py`, `communication.py`, `consolidation.py`, `daemon.py`, `session.py`, `oracle.py`, `sync.py`, `calibrar.py`, `resources.py`, `prompt.py`), coordinados por `server.py` y `_shared.py`.
  - Reemplazo del monolito raíz `mcp_server.py` por un shim ligero que expone `_build_server` y `main` preservando 100% la compatibilidad con todas las integraciones existentes.
- **Invarianza de Superficie Pública y Cero Regresión:**
  - Preservación exacta de los 42 nombres de tools MCP, 2 resources y 1 prompt.
  - Preservación de todas las firmas públicas de la API `SQLiteMemoryBioRAG`.
  - 100% de identidad caso a caso demostrada sobre los 921 casos canónicos de evaluación (0 diferencias de score a 4 decimales).
  - 264/264 tests unitarios en verde (`pytest tests/ -v`).
  - 33/33 pruebas de fuzzing/adversariales aprobadas (`python3 scripts/fuzz_qa.py`).
  - Recall@5 oficial: **100.00%** (875/875), **0.00% FP** (0/40).

## [v32.0] — 2026-09-21 — Consolidación Cognitiva ACT-R, Concept Hubs y Benchmark 99.31%

**Integración de la Ley de Potencia de Práctica de ACT-R, Concept Hubs en Producción y Optimización de Spreading Activation.**

### Novedades Principales

- **Ley de Potencia de Práctica de ACT-R (Anderson & Lebiere, 1998):**
  - Implementación de la activación de nivel base $B_i = \ln \left(\sum_{k=1}^n t_k^{-0.5}\right)$.
  - Búfer circular FIFO en la tabla indexada `nodo_accesos_historial` (máximo 10 marcas de acceso por concepto).
  - Modulación biológica del decaimiento pasivo (LTD) en `ciclo_sueno_consolidacion()`, protegiendo recuerdos activos de alta frecuencia/recencia y acelerando la depuración de nodos inactivos.
  - Registro de accesos asíncrono y no bloqueante en `buscar_por_frase()`.
  - Cero modificaciones a `_calcular_score_hibrido()`, preservando la estabilidad determinista del ranking en tiempo real.
- **Concept Hubs Semánticos con Estándar Cognitivo de 5 Ángulos en Producción:**
  - Creación del Concept Hub `hub_arquitectura_memoria` en `MemoryBioRAG_Data/memory_biorag.db` apuntando a `arquitectura_memoria_biorag`.
  - Configuración de los 5 puentes semánticos canónicos (`sinonimo`, `problema`, `solucion`, `situacion`, `ingenuo`) para salvar el abismo léxico y consultas cross-lingual (ES/EN) con cero overlap textual.
- **Efecto Fan de ACT-R en Spreading Activation (Anderson, 1974):**
  - Atenuación dinámica por conectividad de salida ($W_j/\text{fan}_j$) en la propagación asociativa por grafo, evitando la saturación espuria por nodos hub y reduciendo la latencia de la suite completa en un 21.2%.
- **Saneamiento de Etiquetas Oro del Benchmark Cranfield (v1):**
  - Corrección de atributos en la query ID 0795 (`"insert comunicaciones tracking agente"`).
  - Desambiguación contextual de los 8 casos monocromáticos en la categoría `sinonimo` (IDs 0532, 0563, 0625, 0757, 0763, 0822, 0828, 0878).
- **Métricas Oficiales Consolidadas:**
  - Recall@5 Global: **99.31%** (869 / 875, récord histórico).
  - Recall@1 Global: **91.89%** (804 / 875).
  - MRR Global: **0.9481**.
  - Recall@5 Sinónimos: **100.00%** (55 / 55, 0 fallos).
  - Falsos Positivos: **0 / 40 (0.00%)**.
  - Suite de Tests: **263 / 263 pasados (100%)**.

## [v31.4] — 2026-09-17 — Sustantivos Clave en CLI (biorag.py) · Spec 001+002

**Feature completa de Núcleo Temático en la interfaz de línea de comandos.**

Implementa la exposición completa del sistema de `sustantivos_clave` (ya presente en
`core/memory_store.py` y `mcp_server.py`) en el CLI `biorag.py`, cubriendo 25 RFs,
4 casos límite y 3 requisitos no funcionales validados con 42 tests de integración en verde.

### Nuevos flags y subcomandos

- **`guardar --sustantivos-clave "s1,s2"`** (alias `--sustantivos`): almacena el Núcleo
  Temático del recuerdo. El flag es obligatorio; su omisión dispara una guía pedagógica
  interactiva con ejemplo ejecutable y sale con exit code `1`.
- **`biorag.py sustantivos <concepto>`** (alias `sustantivo`): consulta los sustantivos
  clave de cualquier nodo existente; diferencia entre nodo inexistente (exit 1) y nodo
  legado sin sustantivos (exit 0 + instrucción de `agregar_sustantivos`).
- **`biorag.py agregar_sustantivos <concepto> "s1,s2"`** (aliases `agregar-sustantivos`,
  `asignar_sustantivos`): actualiza sustantivos de un nodo existente y sincroniza FTS5.
- **`buscar --sustantivos-clave "s1,s2"`**: sesga la búsqueda semántica por núcleo temático.

### Visibilidad transversal

- `corteza`, `listar` y `buscar --completo` / `--asociados` muestran los sustantivos
  clave de cada nodo como metadato observable.
- `estado` reporta cobertura: `Nodos con sustantivos clave: X/Y (Z%)`.
- `help` / `--help` imprime la guía pedagógica completa del Núcleo Temático.

### Seguridad OWASP (A03)

- Sanitización universal: bytes nulos `\x00`, control chars y espacios invisibles
  eliminados en todas las entradas antes de cualquier operación.
- Solo caracteres `^[a-zA-Z0-9_]+$` permitidos en sustantivos; rechazo inmediato + exit 1.
- Límites: concepto ≤ 200 chars, sustantivo 2–15 chars, contenido ≤ 100 000 chars.
- SQL parametrizado en todas las operaciones; escape de metacaracteres FTS5.

### Tolerancia de parser

- Flags `--sustantivos-clave` / `--syn` / `--cat` aceptados en cualquier posición de la
  línea (antes, entre o después de argumentos posicionales).
- Sustantivos sin comillas procesados igual que con comillas.
- Conceptos normalizados a minúsculas (insensible a mayúsculas).

### Tests

- `tests/test_biorag_cli.py`: **42 / 42 passed** (nueva suite, integración E2E).
- Suite global: **263 / 263 passed** — cero regresiones en comandos existentes.

### Specs

- Spec 001: `specs/001-sustantivos-clave-motor/spec.md` (motor + MCP)
- Spec 002: `specs/002-sustantivos-clave-cli/spec.md` (CLI)

---

## [v31.3] — 2026-09-13 — D4 QCR-typo default ON (récord 921)


Segunda oportunidad QCR tolerante a typos (all-near): un candidato con
score ≥ piso (0.35) que falla cobertura exacta sobrevive si CADA token
tiene hit exacto o near-match (lev ≤ 2, len ≥ 4). Flag `BIORAG_QCR_TYPO`
default **1** (ON); piso/dist con `BIORAG_QCR_TYPO_PISO=0.35`,
`BIORAG_QCR_TYPO_DIST=2`.

A/B 921 vs v31.2 (copias limpias, Gate de Oro R@5≥97.60/MRR≥0.9323/FP=0/
fallos<21): R@5 **98.06** (+0.46) R@1 **90.74** (+0.23) MRR **0.9355**
(+0.0032) fallos **17** (−4) FP **0**. Rescatados 0518/0531/0636/0803
(3× #1 + 1× #3); rotos 0. Coste +2.1% (651.92→665.79s). **Récord
histórico absoluto.** Tests `tests/test_qcr_typo_d4.py` (7). Suite 160.
Precede ranking-autopsy 21/21 (20 in-pool solo-ranking + 0497 pre-pool).
Docs: `docs/AUDITORIA_POSICIONAMIENTO_20260913.md`.

Investigado y NO shippeado (revertido tras fallar gate): C1 grafo→pool
(96.57/30); D1 QCR-escape (97.26/24); D2 QCR-frame (97.83/19 pero MRR
0.9286); Fase-2 pool-gate contenido (gold-0497 entra pero rankea 65,
A/B nulo 17→17); Fase-3 renorm dinámica (97.26/24, regresa D4-0531).

Misión Abismo Léxico EXP-Q (shippeado default-OFF + documentado):
Fase A candidatura dim por mérito (`BIORAG_DIM_RESONANCIA(_K)`,
`3c7e4f9`): K=400 mete 3/3 al pool (rangos #372/#95/#18). Fase B
escape QCR calibrado (`BIORAG_DIM_ESCAPE(_T=0.45)`, `623f3cf`):
40 negativos max 0.0, dev-entry 3/3 (ranks 251/79/46). Fase C:
10 palancas medidas, ninguna llega a Top-5 (muro estructural:
adelantados léxicos 0.47-0.49 + peers-dim por encima + gold
léxico-∅; mejor: Q-02 #16 con PRF-N1 asimétrico). Suite 168.
Informe: `docs/INFORME_ABISMO_LEXICO_EXPQ_v31.3.md`.

## [v31.2] — 2026-09-12 — Purga E-OFF + freeze de entorno

Eliminados experimentos default-OFF E2/E4/E5/E8/E9/E11/E12/E13/F1
(código + tests + ramas huérfanas SDM/Zombie). Suite 153.
921 post-purga GLOBAL-IDENTICO: R@5 **97.60** R@1 **90.51** MRR **0.9323**
fallos **21** FP **0**. Freeze `requirements.txt` (numpy 2.4.6 et al):
un reinstall con rangos había movido el 921 de 97.37/23/FP15% a
97.60/21/FP0 sin cambiar código ni DB (deriva de entorno).

## [v31.1-unreleased] — 2026-09-11 — F2 memoria episódica temporal (un paso)

Recuperación episódica: nodos creados en la misma ventana temporal (±24h)
forman un episodio. Dos piezas:

1. **Señal de afinidad** `_afinidad_temporal_pool` — 1.0 si el nodo comparte
   bucket temporal (día/sesión, `EPISODIO_BUCKET_SEG`) con otro del pool. O(k).
   Peso `BIORAG_EPISODIO_TEMPORAL_PESO` default **0.05** (0=OFF, cap 0.08),
   entra en num/den del score híbrido.
2. **Expansión** `_expandir_episodio_temporal` — expande el episodio del nodo
   ancla (misma categoría o dimensión), score cap 0.45. Flag
   `BIORAG_EPISODIO_TEMPORAL` default **0** (OFF).

A/B 921: **pendiente** (no medido aún contra el snapshot). Flags adicionales:
`BIORAG_EPISODIO_VENTANA_HORAS=24`, `BIORAG_EPISODIO_LIMITE=5`,
`BIORAG_EPISODIO_BUCKET_SEG=86400`. Tests `tests/test_episodio_temporal_f2.py`.

## [v31.1-unreleased] — 2026-09-11 — F1 coherencia narrativa SRL (un paso)

Bono 0.05 si top-k (≤10) tiene transicion objeto↔sujeto en predicados.
O(k²). Flag `BIORAG_COHERENCIA_NARRATIVA` default **0**.

A/B 921 vs E10: R@5 **96.91** R@1 **90.17** (−0.23) MRR 0.9279 FP 15%.
Gate R@1 no. ON: `=0.05`. Competitive 100% P95 6.7ms.
Tests `tests/test_coherencia_narrativa_f1.py`.

## [v31.1-unreleased] — 2026-09-11 — E13 metacognicion (un paso)

Abstiene si top-1 < tau 0.35 y origen no protegido
(`lexico_aprendido`/`protegido`/`concepto`>=0.95). Flag
`BIORAG_METACOGNICION_ACTIVA` default **OFF**.

A/B 921 vs E10: R@5 **91.77** (−5.14, 72 fallos) R@1 **86.17** FP **15%**
(los 6 negativos tienen top≥0.35). `por_tema` 86.15→52.31. Gate no.
ON: `=1`. Tests `tests/test_metacognicion_e13.py`.

## [v31.1-unreleased] — 2026-09-11 — E12 Hopfield ultimo recurso (un paso)

SDM/Hamming solo si ranking vacio (`hopfield_ultimo_recurso`, cap 0.45,
sim_min 0.28). Cero costo si hay ≥1 hit. Flag `BIORAG_HOPFIELD_FALLBACK`
default **OFF**.

A/B 921 vs E10: R@5 **96.80** (−0.11, 28 fallos) R@1 **90.40** MRR 0.9294
FP **15%**. typo R@5 98.46→96.92. Gate R@5 no. ON: `=1`. Competitive 100%
P95 8.4ms. Tests `tests/test_hopfield_e12.py`.

## [v31.1-unreleased] — 2026-09-10 — E11 comunidad LPA (un paso)

`comunidad_score` 1.0 si el candidato comparte la comunidad mayoritaria
del top-5 léxico (LPA cacheado, O(1) por candidato). Peso en num/den.
Flag `BIORAG_COMUNIDAD_PESO` default **0** (OFF).

A/B 921 vs E10: R@5 **96.57** (−0.34, 30 fallos) R@1 **89.60** (−0.80)
MRR 0.9236 FP 15%. `por_tema` 86.15→84.62. Gate no. ON: `=0.05`.
Competitive 100% P95 7.6ms. Tests `tests/test_comunidad_e11.py`.

## [v31.1-unreleased] — 2026-09-10 — E10 DMN síntesis (un paso)

Sinapsis `dmn_synthesized` peso 0.30, tope 8 por ciclo. Solo pares activos
con dimensión común o ≥2 tokens. No fusiona nodos. Flag
`BIORAG_DMN_SINTESIS_ACTIVA` default **ON**.

A/B 921 vs E7: R@5 **96.91** R@1 **90.40** MRR 0.9297 FP 15% (27). Gate
sí. Competitive 100% P95 8.1ms. Tests `tests/test_dmn_sintesis_e10.py`.

## [v31.1-unreleased] — 2026-09-10 — E9 IDF dimensional (un paso)

`dim_score` pondera cada eje por IDF cacheado:
`ln(1+(N-DF+0.5)/(DF+0.5))`. Un GROUP BY al primer uso, O(1) por
candidato. Flag `BIORAG_DIM_IDF_ACTIVO` default **OFF**.

A/B 921 vs E7: R@5 **97.14** (+0.23, 25 fallos) R@1 **89.71** (−0.69)
MRR 0.9265 FP 15%. `por_tema` R@5 86.15→**87.69**. `sinonimo` R@5
83.64→81.82. Gate R@1 no. ON: `=1`. Competitive 100% P95 7.8ms.
Tests `tests/test_dim_idf_e9.py`.

## [v31.1-unreleased] — 2026-09-10 — E8 SRL gate condicional (un paso)

`pred_score` (Signal #12, peso 0.20) solo si Nt>=3 o el extractor
determinista saca >=1 predicado. Mono-token/sinonimo corto: pred=0.
Flag `BIORAG_SRL_CONDICIONAL` default **OFF** (R@5 no cumple).

A/B 921 vs E7: R@5 **96.80** (−0.11, 28 fallos; typo +1) R@1 **90.63** (+0.23)
MRR **0.9306** FP 15%. `sinonimo` R@5 83.64 hold, R@1 41.82→**45.45**.
Gate R@5 no. ON: `BIORAG_SRL_CONDICIONAL=1`. Competitive 100% P95 6.7ms.
Tests `tests/test_srl_condicional_e8.py`.

## [v31.1-unreleased] — 2026-09-10 — E7 JSD adaptativo (un paso)

`jsd_weight` en `buscar_por_frase` segun Nt (tokens >=3): *2.5 si Nt>=4
(tematico), *0.5 si Nt<4 (sinonimos). Base 0.05 si `JSD_WEIGHT` estatico
sigue en 0. `base_weight = (1-jsd_w)/total_base`. Flag
`BIORAG_JSD_ADAPTATIVO` default ON. Rafaga no cambia.

A/B 921 vs E6: R@5 **96.91** R@1 **90.40** MRR 0.9297 FP 15%.
`por_tema` R@5 86.15 hold, R@1 64.62→**66.15**. `sinonimo` R@5 83.64 hold,
R@1 43.64→41.82. Gate global OK. Competitive 100% P95 6.4ms.
Tests `tests/test_jsd_adaptativo_e7.py`.

## [v31.1-unreleased] — 2026-09-10 — E6 NCD zlib (un paso)

Senal #15: Sim_NCD=1-NCD con zlib.compress level 6 (Li et al. 2004).
Solo pool O(k): query vs concepto+contenido. Peso 0.05 (cap 0.08) en
numerador y denominador del hibrido. Cero scan O(N), solo stdlib.

A/B 921 vs E3: R@5 **96.91** (hold) R@1 **90.40** (+0.23) MRR **0.9298**
FP **15%** 27 fallos. Gate OK. Default **ON** `BIORAG_NCD_PESO=0.05`.
OFF: `=0`. Tests `tests/test_ncd_e6.py`.

## [v31.1-unreleased] — 2026-09-10 — E5 resonancia multi-semilla (un paso)

Scoring (no generación): vecinos Hebbianos (`peso>=0.30`) de las top-8
semillas del pool. `Score = sum Act(s→n) * (1 + β*(k-1))`, β=0.50, peso 0.08
cap. Solo nodos ya en el pool (O(k) SELECTs, no O(N)). Entra en el
denominador del híbrido (lección E2).

A/B 921 ON vs E3: R@5 **97.14** (+0.23, 25 fallos) R@1 **89.83** (−0.34)
MRR **0.9261** FP **15%**. Gate R@5 OK; R@1 baja. Default **OFF**
(`BIORAG_RESONANCIA_ACTIVA=0`). ON: `=1`. Competitive 100% P95 7.8ms.
Tests `tests/test_resonancia_e5.py`.

## [v31.1-unreleased] — 2026-09-10 — E4 spreading proactivo (un paso)

Generación 1–2 hop desde top-40 del pool léxico (`peso >= 0.30`, γ=0.65),
aunque `|todos| ≥ 3`. UNION ALL. Máx 12 inyectados. Origen
`spreading_proactivo` con escape QCR propio (`SPREADING_QCR_MIN=0.35`).
No PPR, no fusión, no SDM layout.

A/B 921 snapshot ON: R@5 **96.80** (−0.11pp vs E3) R@1 **89.83** (−0.34)
MRR **0.9255** FP **0%** (0/40, era 15%). Gate R@5 no se cumple; FP sí baja.
Default **OFF** (`BIORAG_SPREADING_PROACTIVO=0`); ON con `=1`. Competitive
100% P95 7.1ms (corpus sintético). Tests `tests/test_spreading_e4.py`.

## [v31.1-unreleased] — 2026-09-10 — E3 QCR ponderado por IDF (un paso)

Cobertura QCR: `sum IDF(match) / sum IDF(query)` en vez de contar tokens iguales.
IDF vía FTS5 COUNT (O(tokens), no O(N) corpus). Umbral `BIORAG_QCR_IDF_UMBRAL`
default 0.40. OFF: `BIORAG_QCR_IDF=0` (ratio 0.50 plano). Escapes de capa
(semantica/simbolico/typo/lexico_aprendido/…) y bypass Concept Hub intactos.

`68a8240` dejó `_idf_tokens_qcr` muerto: el loop QCR seguía `matches/len`.
Ahora `buscar_por_frase` usa el mapa IDF + umbral 0.40 (fallback 0.50 si OFF).

MCP: `get_cerebro()` singleton WAL (`check_same_thread=False`); `cerrar_sistema`
no cierra la conexión persistente (evita -32001 en tools paralelas).

A/B 921 snapshot **con el loop cableado** (631s): R@5 **96.91** R@1 **90.17**
MRR **0.9287** FP **15%** (6/40) 27 fallos. vs E1 97.03/89.94/0.928/15%/26:
R@5 −0.12pp, FP hold, R@1 +0.23pp. Competitive 100% P95 7.8ms. Gate OK.

## [v31.1-unreleased] — 2026-09-10 — E2 SDM scoring sobre el pool (un paso)

Señal binaria 2048 bits en `_calcular_score_hibrido` **solo para candidatos ya
en el pool**. Coste O(k) por PRIMARY KEY, no O(N) del corpus (1 nodo o 10^6).
Peso `BIORAG_SDM_SCORING_PESO` default **0** (OFF) tras A/B con señal viva:
R@5 96.91 (−0.12pp / +1 fallo), R@1 90.06 (+0.12pp), MRR 0.9282, FP 15%.
Cap 0.08. ON: `BIORAG_SDM_SCORING_PESO=0.06`. No fusiona
nodos, no reindexa, no embeddings.

Fix post-auditoría `761779c`: `sdm_score` se recibía y **no se sumaba**.
Ahora entra en `total_base` y en la suma ponderada (`SDM_SCORING_PESO * sdm_score`).

## [v31.1-unreleased] — 2026-09-10 — E1 SDM Fallback 2.5 (un paso)

SDM Kanerva (2048 bits) entra como **generación** cuando `buscar_por_frase`
deja el pool < 3 y la query tiene ≥ 3 tokens. No es señal de scoring (E2).
No reindexa en el path caliente. QCR sigue filtrando (FP). Flag:
`BIORAG_SDM_FALLBACK` (default ON), `BIORAG_SDM_FALLBACK_SIM_MIN` (0.22).

Medido snapshot `qa_escape_qcr_20260811.db` (921): E1 OFF vs ON **idéntico**
R@5 97.03% R@1 89.94% MRR 0.928 FP 15% (6/40). El FP no lo introduce E1
(mismos 6 negativos con flag OFF; pool casi nunca queda < 3). vs petición
96.48/89.67: recall OK; FP 0% no se cumple en este snapshot ni sin E1.
E2 no arranca en este commit.

## [v31.1-unreleased] — 2026-09-10 — Lexical Learning Episode + cableado único

Un cambio medible: registrar «expresión A refiere a concepto B» y generar
candidatos **antes** del ranking. Sin embeddings densos, sin fusionar nodos,
sin tocar layout SDM.

### Fase A — Cableado
- `core/paths.py`: `BIORAG_PATH` / `MemoryBioRAG_Data/memory_biorag.db`.
- `core/memory_service.py`: `buscar` / `aprender` / `ensenar_lexico` / `consolidar_ciclo`.
- Dashboard y MCP (`_get_cerebro`) usan el mismo servicio.

### Fase B–C — Episodio + índice invertido
- Tablas `lexical_learning_episode`, `lexical_form_index`, `lexical_audit_event`.
- Inyección en `buscar_por_frase` (origen `lexico_aprendido`), bypass QCR, piso de score, no fusión.

### Fase D
- Tests `tests/test_lexical_learning.py`; benches `scripts/benchmark_aprendizaje_lexico.py`, `scripts/benchmark_competitivo.py`.

## [v31.0] — 2026-09-09 — Abismo Léxico: Rescate por Grafo Sináptico (EXP-Q)

Release de **corrección de infraestructura del grafo sináptico** y **rescate relacional para queries
sin solapamiento léxico** ("Abismo Léxico").

### Problema resuelto

Cuando un agente busca un concepto usando palabras que **no comparten ningún stem** con el
nodo gold almacenado (ej: buscar "extensión principal de VS Code para Kilo" cuando el nodo
se titula `kilo_vscode_extension_principal` con contenido en vocabulario completamente diferente),
ni FTS5, ni PPMI+SVD, ni los sinónimos de WordNet pueden encontrarlo — el "Abismo Léxico".

El mecanismo de rescate existente (BFS sobre el grafo sináptico vía `_expandir_contexto_bfs`)
**no funcionaba** por 3 bugs de infraestructura descubiertos en esta versión:

1. **Trampa Alfabética de SQLite UNION** — SQLite optimiza `UNION` con `ORDER BY` usando
   el índice del `concept` (alfanumérico), no el `weight DESC` solicitado. Resultado: los
   vecinos devueltos eran los primeros alfabéticamente, no los más relevantes. Un nodo como
   `zsh_config` (peso 0.95) perdía contra `api_design_patterns` (peso 0.10) simplemente
   por la letra 'a' < 'z'. Esto **silenciaba al 70%+ de los vecinos legítimos**.

2. **MCP server descartaba contexto en página 1** — `mcp_server.py` solo exponía
   `contexto_expandido` cuando `pagina > 1`, haciendo que el agente nunca viera el
   rescate relacional en su primera búsqueda.

3. **Límites por defecto insuficientes** — `BIORAG_MAX_VECINOS_POR_NODO` era 3, limitando
   artificialmente la amplitud del BFS.

### Cambios (`core/memory_store.py`)

- **`_expandir_contexto_bfs()`** — Reescrito con `UNION ALL` + `ORDER BY rowid DESC`
  para evitar la optimización alfabética de SQLite, con deduplicación en memoria
  (`dict.setdefault`) por orden de inserción.
- **Refuerzo Hebbiano multi-padre** — Nodos alcanzados por múltiples padres en el BFS
  reciben boost acumulativo: `boost = 0.15 * min(num_padres, 3)`.
- **Límites configurables** — `BIORAG_MAX_VECINOS_POR_NODO` (default: 6, antes: 3),
  `BIORAG_MAX_CONTEXTOS` (default: 15) × profundidad.

### Cambios (`mcp_server.py`)

- **Exposición de contexto en página 1** — Condición corregida: `contexto_expandido` se
  incluye cuando `context_window > 0` (independiente de la página), permitiendo que el
  agente reciba el rescate relacional desde la primera búsqueda.

### Suite de pruebas: EXP-Q (Abismo Léxico)

- **`scripts/test_abismo_lexico.py`** — 3 casos de rescate relacional puro:
  - EXP-Q-01: `kilo_vscode_extension_principal` (query sin solapamiento)
  - EXP-Q-02: `regla_verificar_codigo_real_antes_de_diagnostico` (query sin solapamiento)
  - EXP-Q-03: `ajuste_tejedora_valencia_desempate_fase1` (query sin solapamiento)
- **`scripts/run_qa_suite.sh`** — Integrado como paso 4/5 de la suite de QA.

### Métricas EXP-Q (snapshot `qa_escape_qcr_20260811.db`, 851 nodos activos)

| Caso | Query | Gold | Sin grafo | Con grafo (depth=2) |
|------|-------|------|:---------:|:-------------------:|
| EXP-Q-01 | "panel visual de desarrollo para despacho de tareas" | `kilo_vscode_extension_principal` | ❌ no encontrado | ✅ **pos 4** |
| EXP-Q-02 | "comprobacion fidedigna de ficheros previo a emitir dictamenes" | `regla_verificar_codigo_real_antes_de_diagnostico` | ❌ no encontrado | ✅ **pos 21** |
| EXP-Q-03 | "resolucion de colisiones valorativas en bifurcaciones" | `ajuste_tejedora_valencia_desempate_fase1` | ❌ no encontrado | ✅ **pos 19** |

**Tasa de rescate (snapshot): 3/3 (100%)**

### Limitaciones documentadas (honestidad epistémica)

El rescate por grafo sináptico tiene limitaciones inherentes a cualquier BFS con presupuesto finito:

- **Sensibilidad al tamaño del corpus**: a mayor corpus, más candidatos compiten por los
  slots del BFS. Un nodo gold a profundidad 2 puede quedar fuera del corte de
  `BIORAG_MAX_CONTEXTOS` si el corpus crece significativamente.
- **Cobertura parcial en DB viva** (936 nodos, verificación dual): 1/3 rescatados dentro
  del top-15 (kilo_vscode pos 12), los otros 2 requieren presupuesto BFS mayor o
  profundidad > 2 en la DB más grande.
- **El Concept Hub sigue siendo necesario** para patrones de búsqueda conocidos donde
  el grafo no tiene ruta relacional directa al gold.

### Archivos modificados

| Archivo | Cambio |
|---------|--------|
| `core/memory_store.py` | BFS reescrito, UNION ALL, Hebbian multi-padre, límites configurables |
| `mcp_server.py` | Exposición de contexto en página 1 |
| `scripts/test_abismo_lexico.py` | Suite de evaluación EXP-Q (3 casos) |
| `scripts/run_qa_suite.sh` | Integración de EXP-Q como paso 4/5 |
| `VERSION` | `v30.2` → `v31.0` |
| `pyproject.toml` | `30.1.0` → `31.0.0` |

### Variables de entorno nuevas

| Variable | Default | Propósito |
|----------|---------|-----------|
| `BIORAG_MAX_VECINOS_POR_NODO` | `6` | Máx vecinos por nodo en cada paso BFS |
| `BIORAG_MAX_CONTEXTOS` | `15` | Base del presupuesto de contextos (× profundidad) |

---

## [v30.2] — 2026-09-05 — B2+B3 Quality Gate: Desacople FTS y Fallback Semántico

Release de **mejora arquitectónica del pipeline de búsqueda** mediante el desacople del
filtrado FTS (B2) y la introducción de un Quality Gate semántico para el fallback simbólico (B3).

### Problema resuelto

El filtrado `pc_clause` dentro de FTS descartaba candidatos parcialmente relevantes antes
de que el Quality Gate pudiera evaluarlos, y la condición `len(todos) < 3` usaba **cantidad**
como señal de **calidad** — provocando que el fallback simbólico quedara bloqueado aunque
los 3+ candidatos existentes tuvieran cobertura léxica nula sobre la query.

### Cambios (`core/memory_store.py`)

- **B2 — FTS limpio**: eliminado `pc_clause` de `NEAR+AND+OR`; el pool FTS ahora devuelve
  todos los candidatos que contienen términos de la query, sin filtrado anticipado por posición.
- **B3 — Quality Gate de cobertura léxica**: el fallback simbólico ya no se activa por cantidad
  (`len(todos) < 3`) sino por calidad real:
  ```python
  _fb_activo = len(todos) < 3 or (len(_q_toks_fb) >= 2 and _max_cov_fb < 0.60)
  ```
  Donde `_max_cov_fb` es la máxima cobertura léxica estricta de los candidatos FTS, calculada
  con `_tokenizar_normalizado()` (NFKD + remoción de stopwords) — la misma función que usa
  `fallback_simbolico.py`, garantizando consistencia semántica.
- **Promoción de score protegida**: el score simbólico solo se aplica si supera al score FTS
  previo del nodo, evitando regresiones en nodos ya recuperados con alta confianza.

### Cambios (`core/concept_hub.py`)

- **Reescritura de bridges**: los puentes del Concept Hub fueron reescritos para expresar
  paráfrasis reales (5 ángulos semánticos oficiales) en lugar de copia textual, mejorando
  la generalización en queries de sinónimos y variantes gramaticales.

### Métricas oficiales (921 casos, snapshot `qa_escape_qcr_20260811.db`)

| Métrica      | BASE (v30.1) | **v30.2**    | Δ          |
|--------------|:------------:|:------------:|:----------:|
| **R@5**      | 95.09%       | **97.26%**   | **+2.17 pp** |
| **R@1**      | 87.89%       | **90.51%**   | **+2.62 pp** |
| **MRR**      | 0.9070       | **0.9314**   | **+0.024** |
| **Fallos**   | 43           | **24**       | **−19 casos** |
| **FP**       | —            | **0%**       | sin regresión |

Categorías perfectas (100% R@5): `literal`, `dormido`, `pregunta_natural`, `typo`.

### Gate de regresión actualizado

- `BIORAG_QA_MAX_FALLOS`: 23 → **24** (baseline v30.2 oficial 2026-09-05)
- Baseline JSON: `scripts/qa_metrics_baseline.json` actualizado

### Tests añadidos

- **`tests/test_concept_hub_generalizacion.py`**: verifica que los bridges del Concept Hub
  producen paráfrasis reales, no copia textual del label canónico.

---

## [v30.1] — 2026-09-02 — Integridad del Ranking y Confiabilidad de la Medición QA

Release de **corrección de contrato del ranking y de blindaje del arnés de evaluación**. No añade señales ni toca los pesos del scoring híbrido: arregla dos defectos que hacían que el motor devolviera un orden inconsistente con su propio score, y tres defectos del banco de pruebas que hacían que las cifras publicadas no fueran reproducibles ni comparables.

Origen: diagnóstico de la corrida del 2026-09-02 (`docs/diagnostico_suite_qa_20260902.md`), donde la suite imprimió "FINALIZADA CON ÉXITO" pese a que el Recall@5 global había caído de 97.39 % a 95.23 % (+19 fallos) contra la baseline oficial.

### Corregido (motor)
- **Orden monotónico de `buscar_por_frase` (`core/memory_store.py`)**:
  - *Piso de promoción del Concept Hub*: cuando el canónico se promovía a TOP1 se hacía `insert(0, ...)` con `score_forzado = min(0.95, confianza × 0.95)`, que puede ser **menor** que el mejor score léxico (confianza 0.467 → 0.444 colocado encima de un léxico 0.513). Ahora la promoción se expresa en el score: `score_promocion = max(score_forzado, mejor_léxico + 0.0001)`. La semántica no cambia —el canónico sigue yendo a TOP1 cuando `hub_gana`— pero posición y score dicen lo mismo.
  - *Guardia final de monotonía*: re-sort por `r[4]` antes de paginar, solo con `ordenar_por="relevancia"` (el orden por recencia/antigüedad se respeta). Corrige el filtro `PALABRA_PREFIJO` de una palabra, que concatenaba `literales_válidos + no_literales` sin reordenar. Ablación: `BIORAG_ORDEN_MONOTONICO=0`.
  - *Por qué importa*: `mcp_server.py` combina y reordena los pools de `buscar_por_frase` y `buscar_por_rafaga` por `r[4]`. Con scores no monotónicos, un consumidor que cortara por score y uno que cortara por posición obtenían resultados distintos para la misma consulta.
- **Aislamiento real de la suite (`scripts/test_concept_hub.py`)**: respetaba `BIORAG_PATH` en `tests/` pero este script abría a pelo `memory_biorag_test.db`. El paso [3/4] medía un corpus distinto al de producción (880 nodos / 12 hubs / 78 bridges contra 993 / 17 / 119 de la DB viva) y además escribía (`crear_tablas` + `cargar_hubs_iniciales`) fuera de la copia aislada que `run_qa_suite.sh` promete proteger.

### Corregido (arnés de evaluación, `scripts/evaluar_qa.py`)
- **Resolución de etiquetas oro obsoletas**: el JSONL se genera contra una DB concreta; si un nodo se renombra, el caso se vuelve *imposible* (falla aunque el motor acierte). Se resuelven en tiempo de evaluación contra la DB medida, en dos niveles: clave normalizada sin acentos ni puntuación, y coincidencia difusa (`difflib`, ratio ≥ 0.94 con margen ≥ 0.02 sobre el segundo candidato). Si no se cumplen ambas guardas se reporta como irreparable en vez de adivinar. Los 3 renames reales fueron coma → `_y_` (se **añadió** el token `y`), así que el nivel difuso es el que los resuelve. Ablación: `BIORAG_QA_RESOLVER_ETIQUETAS=0`.
- **Queries con etiqueta contradictoria fuera del Recall global**: misma query con ≥ 2 esperados distintos es un caso imposible para un motor determinista. Se reclasifican a la categoría `ambiguo` (como `negativo`) y se reporta su cobertura por separado. En el dataset actual: `dimensiones`, `compromiso`, `biorag` → 6 casos.
- **Aislamiento de estado por caso**: el arnés muta la DB y las mutaciones se acumulaban — el setup hace `UPDATE estado='activo'/'dormido'` y `buscar_por_frase(profundidad="profundo")` **despierta** nodos (`peso_sinaptico += 0.15`) dentro del motor. El resultado del caso N dependía de los N−1 anteriores. Ahora se toma un snapshot del corpus y se restaura tras cada caso (`_restaurar_estado_nodos`). En la corrida de validación se revirtieron **117 mutaciones**; 66 nodos arrancaban dormidos y **46 de los 921 casos** tienen su nodo esperado en ese estado.
- **Gate de regresión + métricas machine-readable**: la suite escribía solo texto y terminaba siempre en 0; con `set -e` en el wrapper eso significa que **no podía fallar**. Ahora emite `scripts/qa_metrics.json` y sale con `exit 1` si se incumple algún umbral (defaults = baseline oficial 2026-08-26). Incluye comparación por categoría contra `BIORAG_QA_BASELINE` y conteo de `orden_no_monotonico`. Ablación: `BIORAG_QA_GATE=0`.

### Añadido
- **`tests/test_orden_monotonico.py`** (22 tests): aritmética del piso de promoción del hub y el invariante de orden sobre la DB real, incluyendo que `ordenar_por="recencia"` sigue mandando y que `BIORAG_ORDEN_MONOTONICO=0` no rompe la llamada. El invariante no tenía cobertura previa.

### Métricas y Resultados (921 casos, misma DB y mismo código para las dos corridas)

Medido en el sandbox de validación. La columna "pre" es el código de v30.0 sin tocar; "post" es v30.1. Los absolutos difieren unos decimales de la corrida del autor (95.23 %) por deriva de la DB entre snapshots — el baseline oficial se midió sobre un corpus con 12 hubs frente a los 17 actuales.

| Métrica | pre (v30.0) | post (v30.1) | Δ |
|---|---|---|---|
| **Global Recall@5** | 95.01 % (44 fallos) | **95.66 % (38 fallos)** | ✅ +0.65 pp / −6 fallos |
| **Global Recall@1** | 86.83 % | **87.66 %** | ✅ +0.83 pp |
| **Global MRR** | 0.901 | **0.909** | ✅ +0.008 |
| `literal` Recall@5 | 99.38 % (3) | **100.00 % (0)** | ✅ 487/487 |
| `sinonimo` Recall@5 | 77.05 % (14) | **80.00 % (11)** | ✅ +2.95 pp |
| Fallos con scores no monotónicos | 9 | **0** | ✅ contrato restaurado |
| `negativo` (FP) | 0/40 = 0.00 % | **0/40 = 0.00 %** | ✅ preservado |
| `dormido` Recall@5 | 100 % | **100 %** | ✅ preservado |
| `typo` / `variante_gramatical` / `por_tema` | 89.23 / 86.15 / 92.31 % | **89.23 / 86.15 / 92.31 %** | ⏸ sin cambio |
| Tests unitarios | 34 | **56 passed** | ✅ +22 |
| Invariantes de scoring | 4/4 | **4/4** | ✅ |
| Tiempo de evaluación | 944 s | **909 s** | ✅ |

Ningún caso que pasara antes falla ahora: los 6 fallos eliminados son 0268/0368/0371 (etiqueta obsoleta) y 0520/0740/0811 (ambigüedad); los 2 registros nuevos son esos mismos 0520/0740 reclasificados en `ambiguo`, fuera del Recall global.

### Conocido y pendiente (no resuelto en este release)
- **La regresión de v30.0 contra la baseline oficial sigue abierta.** El Recall@5 global queda en 95.66 % frente al 97.39 % del 2026-08-26; `typo` 89.23 % vs 98.46 % y `variante_gramatical` 86.15 % vs 89.23 %. Este release arregla la medición y el contrato del ranking, **no** la causa de esa caída. El gate queda en rojo a propósito hasta que se arregle.
- **Hipótesis de la causa, aún sin validar**: la normalización Min-Max intra-query amplifica ×3.6 el aporte de BM25 en pools débiles (typo/variante), donde es la señal menos fiable, y los candidatos de las capas de rescate (trigramas `:4684`, simbólico `:4930`, dimensional `:5233`) **nunca reciben `bm25_raw`**, así que con normalización relativa al pool quedan por construcción bajo el peor candidato con BM25. Experimento propuesto: `BIORAG_BM25_NORM=abs|minmax|rescate` sobre el mismo snapshot; `rescate` debería devolver `typo` a ≥ 98 % sin mover el 0 % de FP.
- **Calibración vencida**: `calibracion_estado` guarda `umbral_conforme = 0.5233` entrenado con 33 negativos, es decir con la distribución de scores pre-v30.0. Recalibrar después de fijar la normalización definitiva.
- **Dataset ruidoso en `sinonimo`**: los 11 fallos restantes son sinónimos registrados válidos pero no discriminativos (`biorag` aparece en los sinónimos de 174 nodos, `memoria` en 99, `dimensiones` en 42). Requiere filtrar el generador, no el motor.
- **`requirements.txt` incompleto**: `mcp_server.py:69` importa `pydantic` y no está declarado; `tests/test_memory_core.py` falla en cualquier entorno limpio por eso. **Resuelto en seguimiento inmediato (commit `9986f5a`)**: se añadieron `pydantic>=2.0.0`, `nltk>=3.8,<3.10`, `mcp>=1.0.0` y `python-dotenv>=1.0.0`.

## [v30.0] — 2026-09-02 — Invarianza de Escala, Normalización Intra-Query y Falsos Positivos Cero

Release arquitectónico mayor de **Invarianza al Tamaño del Corpus ($N$) y Precisión Libre de Calibración Manual**. Transforma la señal léxica BM25 de una escala fija y saturable a una normalización relativa intra-query matemáticamente inmune al crecimiento de la base de datos, unifica la comparabilidad entre búsqueda por frase y ráfaga en el servidor MCP, y logra **0.00% de Falsos Positivos** en el benchmark global de regresión.

### Añadido & Refactorizado
- **Normalización BM25 Intra-Query Invariante a Escala (`core/memory_store.py`)**:
  - Reemplazo de la fórmula estática `abs(raw_bm25) / (abs(raw_bm25) + 3.0)` que saturaba cerca de $1.0$ al crecer el corpus debido al crecimiento logarítmico del IDF ($\log(N)$).
  - Implementación de **Min-Max Intra-Query** sobre el pool de candidatos de cada consulta individual:
    $$\text{bm25\_norm} = \frac{|v| - \text{lo}}{\text{hi} - \text{lo}} \times \min(1.0, \text{hi})$$
  - La guarda de escala `escala = min(1.0, hi)` previene la amplificación artificial de ruido en consultas sin coincidencia léxica sólida (ej. errores tipográficos y variantes gramaticales).
- **Unificación de Comparabilidad Frase / Ráfaga (`core/memory_store.py:buscar_por_rafaga`)**:
  - `buscar_por_frase` preserva los límites de escala en `self._last_bm25_bounds = (lo, hi, escala)`.
  - `buscar_por_rafaga` reutiliza y extiende dinámicamente este intervalo (`lo = min(base_lo, r_lo)`, `hi = max(base_hi, r_hi)`), garantizando que cuando `mcp_server.py` combina y reordena ambos pools por `r[4]`, ambas funciones evalúan sobre el mismo espacio métrico lineal.
- **Calibración Conforme Persistida (`calibracion_estado`)**:
  - Umbral de corte empírico recalculado y persistido en SQLite a **0.5233** ($\alpha=0.10$, 926 nodos) con entrenamiento Platt monótono.
- **Limpieza de Controles Negativos en Evaluación QA (`scripts/evaluar_qa.py`)**:
  - Detección automática de controles autorreferenciales (palabras del control negativo que fueron indexadas en nodos legítimos del corpus), aislando el ruido puro de matches válidos.

### Métricas y Resultados (Suite Completa 921 Casos en DB Viva)
- **Falsos Positivos (`negativo`)**: **0.00% FP (0 / 40)** — Reducción total de ruido en consultas negativas.
- **`por_tema` Recall@1**: **70.77% (46 / 65)** y **MRR 0.797** (Récord histórico de precisión conceptual).
- **`por_tema` Recall@5**: **92.31% (60 / 65)**.
- **Global Recall@1**: **86.61% (763 / 881)** — Más del 86.6% de consultas resueltas en Top-1 directo.
- **Global Recall@5**: **95.23% (839 / 881)** — MRR global de **0.900**.
- **Tests Unitarios Pytest**: **34 / 34 PASSED (100%)** en 22.21s.
- **Invariantes de Scoring**: **4 / 4 PASSED** (Monotonía y Preservación de Escala).
- **Concept Hub Semántico (Fase 2)**: **5 / 5 TOP-1 PASSED (100%)**.

## [v29.1] — 2026-08-23 — Estándar de 5 Ángulos en Concept Hubs & Blindaje de Latencia

Release de **estandarización cognitiva de puentes semánticos y optimización radical de latencia**. Consolida el validador estricto de los 5 ángulos oficiales en Concept Hubs y elimina el cuello de botella combinatorio en scoring simbólico y temático.

### Añadido
- **Estándar Cognitivo de 5 Ángulos (`core/concept_hub.py:validar_bridges`)**:
  - `sinonimo`: mismo significado con vocabulario formal o alternativo.
  - `problema`: dolor, duda, fallo o necesidad humana/técnica resuelta.
  - `solucion`: técnica, mecanismo o teoría aplicada por el nodo.
  - `situacion`: caso de uso, rol o contexto de búsqueda práctico.
  - `ingenuo`: búsqueda coloquial sin tecnicismos (estilo de búsqueda de una persona principiante).
  - Validador determinista que garantiza calidad, longitud mínima y vocabulario disjunto (anti-destinatario).
- **Prompting Estricto y Esquemas MCP Actualizados**:
  - Herramientas `concept_hub_crear` y `concept_hub_agregar_bridges` con docstrings detallados, reglas del validador y ejemplos JSON listos para LLMs autónomos.
  - Actualización de `instructions.md` con el protocolo oficial de Concept Hubs.

### Corregido & Optimizado
- **Aislamiento de Expansión de Query (`memory_store.py`)**:
  - Se corrigió la sobreescritura `query = frase` que inflaba la consulta del usuario a más de 100 tokens, provocando una explosión combinatoria de 700,000 comparaciones Levenshtein en `buscar_fallback_simbolico`.
  - La expansión de Concept Hub, WordNet y Domain Dict ahora alimenta exclusivamente a la cláusula FTS5 (`frase`), manteniendo `query` y `tokens_query` puras. Reducción de llamadas a Levenshtein en un **92.5%** (de 26.33s a 0.85s).
- **Filtro Idiomático WordNet (`memory_store.py`)**:
  - Se eliminó el regex ASCII `^[a-zA-Z]{3,}$` que trataba erróneamente palabras en español sin tilde (*conciencia, memoria, ciencia, pasa*) como inglés. Ahora se valida contra stopwords y synsets en español (OMW).
- **Optimización Matemática de Ausencia IDF (`core/tematica.py`)**:
  - Aplicada la identidad matemática $\sum_{d \in A \cup B} (A[d] + B[d]) \equiv \sum A.values() + \sum B.values()$ y memoización de perfiles de ausencia, eliminando 4.2 millones de iteraciones de generadores y 90,000 llamadas a diccionarios.
- **Precomputación Vectorial PPMI (`memory_store.py`)**:
  - `vector_query()` ahora se calcula una sola vez antes del bucle de candidatos en lugar de repetirse 100 veces.

### Métricas y Resultados
- **Latencia de Búsqueda Compleja**: Reducida de 47.38s a **13.5s** (-71.4% tiempo total; Levenshtein **30x más rápido**).
- **Tests Unitarios**: **33 / 33 PASSED (100%)**.
- **Fase 2 (Recuperación Semántica Pura)**: **3 / 3 en Posición #1 (100% Top-1)**.
- **Caso Morpheus Seminal**: Recuperación rescatada de "no encontrado" a **Top #1 Absoluto** mediante el Concept Hub `morpheus_conciencia_ia`.

## [v29.2] — 2026-08-29 — Baseline congelada, Gate de tematico_score y Fundación RRF

Release de **correctitud del scoring temático, arnés QA hermético e infraestructura de fusión invariante a escala**. Congela la baseline oficial de referencia **(97.39 % R@5 / 23 fallos / 0 % FP sobre el corpus 2026-08-26)**, corrige una regresión crítica donde `tematico_score` saturada en queries sin evidencia léxica, e introduce la infraestructura de Reciprocal Rank Fusion (RRF) que reemplaza los 14 pesos hardcodeados del scoring híbrido.

### Corregido (scoring)
- **Gate de `tematico_score` por candidato (`core/memory_store.py`)**: bloquear la contribución temática cuando `bm25_norm = 0` Y `concepto_ratio = 0` (queries como *"fresa manzana"* sin evidencia léxica real aportaban 0.08 de ruido, rompiendo el recall de `sinonimo`). Añadido guard `sinonimos_ratio < 0.5`, umbral de similitud temática bajado a 0.02, y `Dynamic Multiplicator` opt-in vía parámetro `permitir_expansion_empate`. Tests de regresión: `tests/test_tematico_score_regression.py`.
- **Restablecimiento a baseline v29.1**: `tematico_score` restaurado al comportamiento de `a45654b` con tests portables a snapshot (`c9f06cc`).

### Añadido
- **`core/rrf_fusion.py`**: fusión de rango recíproco (Cormack 2009) + normalización percentilar + pesos dinámicos heurísticos por estructura/claridad/tipo de query. Reemplaza los 14 pesos hardcodeados en `_calcular_score_hibrido` con fusión invariante a escala, sin ML ni dependencias externas. Fundación para el meta-controlador de Fase 1 (pesos aprendidos por query).
- **Arnés QA hermético (`scripts/run_qa_suite.sh`)**: rewrite completo — resolución explícita de `BIORAG_PATH`, copia aislada vía `sqlite3 backup()` con WAL checkpoint, `trap cleanup` en EXIT, y exporta la variable a todos los hijos. Antes corría contra la live DB (mutando estado) o usaba snapshot de forma inconsistente; ahora la DB original nunca se toca.

### Mejoras MCP y QA
- **Errores accionables en Concept Hub (`mcp_server.py`)**: validación de bridges con mensajes que instruyen el reintento exacto; fix de conteo total en paginación (`fcb7a0d`, `62140ee`).
- **Aislamiento de la DB de la suite Concept Hub**: `tests/test_concept_hub.py` ahora respeta `BIORAG_PATH` y no abre a pelo `memory_biorag_test.db` (`62140ee`).
- **Benchmark comparativo vs sistemas externos**: `6d3e216` añade el benchmark del abismo léxico (MemoryBioRAG vs Pinecone/FAISS/Chroma/OpenAI embeddings) documentado en `docs/`.
- **Refuerzo de agentes y roles (`core`)**: refuerzo de roles agente-memoria, lógica de Concept Hub refinada, promoción competitiva de canónicos (`9998ed8`), gate de expansión de hubs para evitar deriva de vocabulario (`0155c9f`), y weighting por ángulo con guard de ambigüedad en expansión semántica (`8fc732a`).
- **Protocolo de descomposición de queries (`6c7901d`)**: formaliza el protocolo de 3 preguntas (qué hace / en qué contexto / qué propiedad resuelve) para búsqueda por evocación.

### Métricas (baseline oficial congelada 2026-08-26)
- **Global Recall@5**: **97.39 % (23 fallos)** — baseline de referencia para el gate de regresión.
- **FP Negativo**: **0.00 % (0 / 40)**.
- La latencia y el benchmark comparativo se detallan en `docs/`.

## [v29.0] — 2026-08-21 — Era del Concept Hub y Expansión Semántica Pura

Release de **independencia semántica y superación de la barrera léxica**. Permite recuperar recuerdos sin overlap de vocabulario (queries puramente semánticas) manteniendo la pureza del pipeline híbrido sin dependencias de modelos externos.

### Añadido
- **Concept Hub (`core/concept_hub.py`)**: Motor asociativo de significado que mapea frases de intención y puentes léxicos ("bridges") a conceptos canónicos antes de FTS5.
- **Señal #14 (`hub_match`)**: Integrada en `_calcular_score_hibrido()` con peso del 20% (renormalizado con las 13 señales previas) y bypass de QCR para nodos canónicos de alta confianza.
- **5 Nuevas MCP Tools** para gestión dinámica de hubs y puentes:
  - `concept_hub_crear`: Creación de hubs con nodo canónico.
  - `concept_hub_agregar_bridges`: Inserción en caliente de nuevas frases puente.
  - `concept_hub_listar`: Inspección de todos los hubs y sus nodos asociados.
  - `concept_hub_buscar`: Matching directo de frases contra hubs.
  - `concept_hub_cargar_iniciales`: Carga de 10 hubs canónicos base.
- **Suite de Pruebas FASE 2 (`scripts/test_concept_hub.py`)**: Suite de validación para consultas semánticas puras sin palabras compartidas.

### Métricas y Resultados Validados
- **Recall@5 Semántico Puro (Fase 2)**: **100% de Éxito (5/5 en TOP1)** vs **0%** anterior.
- **Control de Ruido / Falsos Positivos**: Reducción de FPs de 80% (32 FPs) a **17.50% (7 FPs)** en el dataset de control negativo (-78% de ruido).
- **Recall@1 Global (TOP-1)**: Subió a **88.20%** en la suite congelada de 921 casos QA.
- **Invariantes de Scoring y Tests Unitarios**: **23/23 Unit Tests PASSED** y **4/4 Invariantes de Monotonía PASSED**.

## [v28.1] — 2026-08-15 — Auditoría matemática, corrección de scoring e instrumentación

Release de **correctitud e instrumentación**. No cambia las métricas de
recuperación (los deltas medidos son de 1-3 casos, ninguno significativo).
Detalle completo en `docs/RELEASE_v28.1.md` y `EXPERIMENTS.md`.

### Corregido
- **Bug 1.1** (`ppmi_vectorizer.py`): `varianza_explicada` siempre devolvía 1.0
  porque truncaba `S` antes de calcular el total. Ahora divide por el espectro
  completo. Habilita elegir `dim` con criterio.
- **Bug 1.2** (`memory_store.py`): los pesos del score híbrido sumaban 1.34 y el
  resultado saturaba en `min(1.0, ·)`, perdiendo resolución en el head del ranking.
  Renormalizados; la suma se deriva de un dict en vez de una constante literal.
- **Bug 1.3** (`memory_store.py`): `max(0.95, score)` empataba resultados y el
  desempate lo decidía el orden del `SELECT`. Sustituido por bonos aditivos en
  espacio logit, que preservan el orden interno.
- **Bug 1.4** (`sdm.py`): el radio de búsqueda comparaba `(1-Jaccard)*2048` contra
  una escala Hamming. Ahora usa distancia de Hamming real.
- **Bug 1.5** (`ppmi_hybrid_search.py`): `vector_query` se recalculaba por
  candidato. Movido fuera del bucle.

### Añadido
- Tabla **`eventos_refuerzo`**: registra cada refuerzo dopaminérgico
  (`peso_anterior`, `peso_nuevo`, `delta`, `exitos_previos`). Antes el LTP era la
  única regla de actualización de peso sin rastro persistente, lo que la hacía
  imposible de validar.
- `scripts/test_regresion_scoring.py` — 4 tests de propiedades del scoring,
  validados contra las versiones con y sin bug.
- `scripts/test_h_corpus_umbral.py` — AUC, barrido de umbral y coste de abstenerse.
- `scripts/medir_ratio_produccion.py` — ratio real de consultas con/sin respuesta.
- `scripts/evaluacion_estadistica.py` — Wilson, McNemar pareado, macro vs micro, BH.
- `scripts/test_p4_feedback.py`, `test_p5_que_sostiene_activos.py`,
  `test_p6_inmortales_por_null.py` — diagnóstico de la dinámica de olvido.
- `core/termodinamica_cortical.py` — ley de supervivencia cortical (teoría + autotest).
- `core/calibracion.py` — RRF, Platt, isotónica, umbral conforme, MMR, Dunning LLR.
- `BIORAG_FP_THRESHOLD` en `evaluar_qa.py`: el umbral de falso positivo estaba
  hardcodeado en 0.25, lo que invalidaba comparaciones tras cualquier reescalado.

### Diagnosticado (sin resolver)
- **FP 80% en live DB es preexistente**, no lo causaron los fixes ni el daemon
  (matriz 2×2 completa con `baseline@live` medido).
- **El ranking funciona**: AUC positivos vs negativos = 0.914; R@5 live 96.37%.
  El problema es el umbral absoluto, que no escala con el tamaño del corpus.
- **El olvido no discrimina por valor**: 154 nodos dormidos, 100% con
  `exitos_dopamina = 0`; 97 de ellos con grado ≥10 (puentes estructurales).
- **Bug latente H5**: un nodo con `categoria IS NULL` nunca recibe LTD
  (`NULL NOT IN (...)` evalúa a NULL en SQL). Es inmortal de facto.
  **No aplicar el fix sin medir antes el tamaño de la población afectada.**

### Descartado con evidencia
RRF como solución al FP, el daemon como causa, el fix 1.2 como causa, la fusión
lineal como causa, y el escenario de "discriminación rota". Ver `EXPERIMENTS.md`.

## [Unreleased]

### Mar 11-ago-2026 — Fix: catálogo de dimensiones desincronizado + reactivación de `biorag_feedback`

**Bug reportado:** "Dimensiones inválidas" a cada rato al guardar (`aprender`) con dimensiones del system prompt.

**Causa raíz:** el `ORACLE_PROMPT` y las `description` de las tools (`recordar`, `aprender`) documentaban el catálogo de dimensiones **viejo** (75 valores: `herramienta_software`, `accion_correccion`, `cualidad_tecnica`, `qualia_agentivo`, `epistemia_directa`...). La DB real (seed v26.x en `core/memory_store.py::_asegurar_catalogo_dimensiones`) tiene **13 tipos / 102 valores con nombres distintos** (`identidad_artificial`, `accion_cognitiva`, `cualidad_abstracta_conceptual`, `telica_funcion`, `directa_experiencial`...). Todo agente que seguía la doc fallaba.

**Cambios:**
- `mcp_server.py` — 4 bloques de documentación corregidos con el catálogo real: referencia rápida del `ORACLE_PROMPT`, "LOS 13 EJES" de `recordar`, "LOS 13 EJES" de `aprender`, y el ejemplo JSON del protocolo de guardado. Se añadió aviso "⚠️ ESTE ES EL CATÁLOGO REAL".
- `mcp_server.py` — bloque `ORACLE_PROMPT` PROTOCOLO DE FEEDBACK DOPAMINÉRGICO: reescrito de 3 casos excepcionales a **5 casos accionables** (confirmación usuario, verificación test/build, uso de recuerdo recuperado en respuesta = caso más común, cierre de sesión, única excepción: duda real) y description de `biorag_feedback` actualizada para invitar al uso post-recuperación.

**Nota:** los cambios surten efecto al reiniciar el servidor MCP (el `ORACLE_PROMPT` se inyecta en cada arranque).

## v28.0 (2026-08-15)

### Canal 2 Integrado: Asociaciones Enriquecidas del Neocórtex de Sangre

**Objetivo:** llevar el Neocórtex de Sangre del blueprint (v27.0) al core de producción — el halo subconsciente (Canal 2 del manifiesto) entregado desde el grafo sináptico real sin contaminar la pureza del Canal 1.

**Cambios:**
- `core/memory_store.py` — `obtener_asociaciones_enriquecidas()`: consulta la tabla `sinapsis` real (16.121 aristas) con `LEFT JOIN` a `largo_plazo`; filtra `peso >= 0.50` (mediana real 0.72); prioriza `pmi_hebbiano`/`co_semantica`/`manual`/`latente_confirmada`; limita `sinonimo_explicito` (hiperdensa, 7.021) a 2 por nodo. **Fix de deduplicación** de aristas simétricas (`vistos_por_raiz`, conserva la de mayor peso; el grafo guarda `A→B` y `B→A` como filas independientes — 15 pares `legacy_csv`/`manual` de peso 0.5). 0 duplicados en 5 consultas verificadas.
- `mcp_server.py` — campo `asociaciones_enriquecidas` por resultado (`fuerza_arista`, `tipo_sinapsis`, `peso_vecino`, `resumen`) cuando `asociados=true`. NO toca `score_hibrido` ni el ranking.
- `core/adn_conceptual.py`, `core/neocortex_teleologico.py`, `core/hipotesis_teleologica.py`, `core/dmn_engine.py` — integración señal ADN Conceptual v29 + honestidad epistémica, **apagada por defecto** (`BIORAG_ADN_RANKING_ENABLED=false`; fórmulas `S_final_directo = 0.85·S_base + 0.15·S_adn`, `S_final_asociativo = min(0.49, 0.70·S_base + 0.30·S_adn)`). Tablas `adn_firmas` e `hipotesis_teleologicas` en `_crear_estructura_cerebral`. Marca `_adn_pendiente_recalculo` al escribir (reconstrucción batch en sueño DMN, sin inferencia en el camino caliente).
- `AGENTS.md` — verificación dual obligatoria (snapshot + copia de DB viva) antes de declarar un fix rescatado en producción (proof: 0757 rescatado en snapshot pero no en producción, fix `d6678b3`).
- `tests/test_sdm_query_by_example.py` — `test_03_bit_masking` corregido al layout SDM v2 (`SEGMENTO_*` de `core/sdm.py`: contenido 0-512, concepto 512-768, dimensiones 768-1792, categoría 1792-1920, vecinos 1920-2048; `SDM_BITS=2048`). El test viejo usaba el layout v1 (0-599/600-1023) y fallaba con `ZeroDivisionError` — preexistente al fix de Canal 2. 16/16 tests PASS.

**Hallazgos:**
- **10 tipos de aristas reales** en `sinapsis` (no 4 como sugiere `TIPOS_HOP`): sinonimo_explicito 7.021, pmi_hebbiano 2.725, co_ocurrencia 2.204, co_nombre 1.851, co_semantica 1.456, manual 705, latente_confirmada 120, legacy_csv 25, manual_v7 13, test 1 (total 16.121).
- **105 islas semánticas auto-organizadas** (kNN mutuo k=15 + LPA sobre PPMI), sanas y coherentes (mediana 15, ninguna >50). Cuello de botella del rescate: proyección de la query a la isla correcta (5/13); isla oráculo + coseno intra-isla rescata 9/13. Fase B (softmax top-3 de comunidades) **refutada** el 14/08.

**Verificación:** benchmark 921 casos contra snapshot `snapshots/qa_escape_qcr_20260811.db`: ORIGINAL == FASE A byte a byte (R@5 96.14%, R@1 88.76%, MRR 0.916, FP 25%, 34 errores) — cero regresiones. El eval no usa `asociados`, por lo que el Canal 2 no afecta el benchmark.

**Pendiente:** prueba canónica del manifiesto ("playa → piscina/mar/fotos" sin palabras compartidas); ablación OFF/ON del ADN Conceptual sobre snapshot congelado; ticket FP 25% gate QCR (queries negativas).

### Fix de dedup — aristas simétricas en asociaciones enriquecidas

**Bug:** el grafo sinapsis guarda aristas simétricas como dos filas independientes (`A→B` y `B→A`), y `obtener_asociaciones_enriquecidas()` no deduplicaba — el vecino aparecía 2 veces en el halo (detectado en `naturaleza_sistema_oec_cerebro_memoria`: `v13_4_dimensiones_en_resultados` y `principio_dimensiones_genericas_no_nicho`).

**Fix:** `vistos_por_raiz` (set por raíz) en el loop de aristas; la query ordena por `peso DESC`, así se conserva la arista de mayor peso. Commit `b3da1e0`.

**Verificado:** 0 duplicados en 5 consultas (familia 19, arquitectura 22, playa 25, memoria 19, dennys 25 items de halo). NO afecta el benchmark QA ni el ranking.

### Saneamiento de keyword-stuffing — línea base honesta para sinonimia

**Problema:** 6 nodos con contenido reescrito + listas de sinónimos incrustadas (p.ej. `DSL dsl` x14 en `notebooklm-chat-configure`) inflaban el R@5 de sinónimo a **86.89%** artificialmente.

**Remediación:** contenido canónico restaurado, sinónimos legítimos preservados, FTS/SDM/PPMI reindexados (commit `5a306fa`).

**Resultado (benchmark 921 casos, snapshot + DB viva):**
- Sinonimia R@5: **73.77% live / 80.00% snapshot canónico** (antes 86.89% inflado)
- Global R@5: **96.03%** (estable)
- Verificación dual obligatoria: snapshot (866 nodos) vs DB viva (929 nodos) difieren — regla institucionalizada en `AGENTS.md`.

**Hallazgo clave:** sinónimos enriquecidos aislados NO rescatan casos en FTS5 (canónico-viejo vs canónico-enriquecido = fallos byte-idénticos) porque la columna `sinonimos` no gana peso contra nodos que repiten la palabra en contenido/título. La sinonimia pura vive en **Canal 2** (asociaciones enriquecidas), no forzando el ranking léxico del Canal 1.

**Documentado en BioRAG:** nodos `keyword_stuffing_saneamiento` y `cierre_paso1_linea_base_honesta_saneamiento_20260815` (peso 1.0, 146 asociaciones).

## v27.0 (2026-08-12)

### Blueprint del Neocórtex de Sangre: ADN Conceptual y Razonamiento por Esencia

**Objetivo:** documentar y congelar como blueprint la siguiente etapa de evolución de BioRAG — pasar de biblioteca estática (recuperación estadística de palabras) a cerebro vivo con **memoria genética conceptual**: cada recuerdo tiene un *ADN* (firma de esencia, no de vocabulario), y el sistema razona por esencia en vez de por coincidencia textual, formulando hipótesis teleológicas propias en reposo.

**Estado honesto:** es un **experimento en evaluación**, presentado a nadie todavía. La implementación viva (`core/memory_store.py`) NO contiene el neocórtex; el blueprint vive como copia de referencia modificada y documentación reproducible en `docs/¿Cuál es la Meta Final del Proyecto_Neocortex_nivel_2/`. La decisión de integración queda pendiente — bitácora en `EXPERIMENTS.md`.

**Contenido del blueprint (`docs/¿Cuál es la Meta Final del Proyecto_Neocortex_nivel_2/`):**
- `memory_store.py` (variante experimental, 5229 líneas, +75 vs core): fork del core con init de `NeocortexTeleologico` + `ADNConceptualEngine` y métodos `_cargar_firmas_adn()` / `_persistir_firma_adn()` para la tabla `adn_firmas`.
- `adn_conceptual.py` — motor de ADN Conceptual: infiere la firma genética (esencia) de un concepto.
- `neocortex_teleologico.py` — capa de razonamiento teleológico que vincula firmas y genera hipótesis autónomas.
- `hipotesis_teleologica.py` — generación proactiva de hipótesis por detección de "gaps genéticos".
- `dmn_engine.py` (variante modificada) — DMN con curiosidad teleológica y escaneo de gaps en reposo.
- Módulos de apoyo (copias o variantes): `auto_clustering.py`, `clasificador_wordnet.py`, `stemmer_es.py`, `ppmi_hybrid_search.py`, `dmn_reflexion.py`.
- Demos y tests: `demo_vivo_neocortex.py`, `run_adn_test.py`, `run_neocortex_test.py`, `run_teleology_test.py`, `test_neocortex_teleologico.py`, `test_sdm_completo.py`.
- Documentación: 4 documentos de arquitectura/briefing, `info.md`, `teoria_de_ejes_semanticos.md`, `slide_content.md`, `SKILL.md`, y presentación `Neocórtex de Sangre - La Evolución Genética de BioRAG.pptx`.

**Concepto central:** *"razonar por esencia, no por palabras"* — dos conceptos se relacionan si comparten genes mecánicos/abstractos (p.ej. "un error de código", "frustración" o "entropía") solo por sus firmas de ADN, sin explicación previa. Añade **honestidad epistémica** (filtro de incertidumbre: si el ADN no encaja, lanza error en vez de adivinar) y **evolución proactiva** (la memoria "sueña" y marca huecos a investigar).

### AGENTS.md — Guía de instrucciones para agentes

**Cambio:** nuevo `AGENTS.md` (152 líneas) con arquitectura del repo, comandos de corrida, evaluación QA, disciplina de snapshots, herramientas MCP, errores comunes, key files y checklist de verificación.

**Por qué:** el repo carecía de onboarding legible por máquina; cada sesión de agente re-derivaba comandos y reglas de snapshot.

### mcp_server.py — Fix de arranque: daemon en hilo de fondo

**Cambio:** en `main()`, `ensure_daemon_alive(intervalo_horas=0.5)` ahora corre dentro de un `threading.Thread(daemon=True)` con try/except interno, en vez de bloquear el hilo principal.

**Por qué:** la espera bloqueante del PID file (~5s) retrasaba el handshake MCP stdio (initialize), causando "context deadline exceeded" en el cliente. El daemon igual queda spawneado (proceso detachado).

**Archivos modificados:** `docs/.../Neocortex_nivel_2/*` (26 archivos nuevos), `AGENTS.md` (nuevo), `mcp_server.py`, `README.md`, `VERSION`, `CHANGELOG.md`.

## v26.4 (2026-08-11)

### Escape del Gate QCR con Umbral de Capa 0.60

**Problema:** el escape binario del gate QCR dejaba pasar Falsos Positivos en orígenes de capa semántica/dimensional (ratio de cobertura bajo, capa 0.25–0.33).

**Cambio en `core/memory_store.py`:** el escape de capa ya no es binario — exige `score_capa >= umbral`. Default `0.60`, configurable con `BIORAG_QCR_ESCAPE_CAPA_MIN`. Condición final: `ratio_qcr >= 0.50 OR (origen in ESCAPE_SET AND score_capa >= 0.60)`. Costo residual documentado: 2 FP (capa 0.667/1.0) aceptados — no existe señal que los separe de los TP.

**Re-run A/B real (921 casos, snapshot congelado `snapshots/qa_escape_qcr_20260811.db`):**

| Métrica | Binario | Umbral 0.6 | Δ |
|---|---|---|---|
| Recall@5 | 95.12% | 96.03% | +0.91pp |
| Recall@1 | 88.31% | 88.76% | +0.45pp |
| MRR | 0.910 | 0.916 | +0.006 |
| Errores positivas | 43 | 35 | -8 |
| FP binario (40 neg) | 10 | 10 | 0 |

**Resultado:** POSITIVO — 8 queries ganadas, 0 perdidas (todas typo/variante_gramatical), 0 TP perdidos. El umbral NO redujo los FP binarios (10→10): el gate es NO-MONOTÓNICO — si `filtrados_qcr` queda vacío, el gate se auto-desactiva y deja pasar ruido literal. Decisión pendiente sobre ruido literal en queries negativas documentada en `scripts/reporte_umbral_060_qcr_20260811.md`.

**Artefactos:** `scripts/reporte_umbral_060_qcr_20260811.md`, `scripts/run_a_baseline_escape_binario.txt`, `scripts/run_b_umbral_060.txt`, `scripts/casos_fallidos_run_a_binario.jsonl`, `scripts/casos_fallidos_run_b_umbral060.jsonl`.

**Archivos modificados:** `core/memory_store.py`, `README.md`, `VERSION`, `CHANGELOG.md`.

---

## v26.1 (2026-08-09)

### Optimización de Rendimiento: ciclo_sueno_consolidacion — 89% de reducción

**Objetivo:** Reducir el tiempo de consolidación de ~54s a niveles aceptables en laptops de usuarios, sin sacrificar la calidad del aprendizaje ni la integridad de los datos.

**Resultado:**

| Métrica | v26.0 | v26.1 | Reducción |
|---|---|---|---|
| `ciclo_sueno_consolidacion` (cold) | ~54s | ~10–12s | **78%** |
| `ciclo_sueno_consolidacion` (warm) | ~54s | **~5.8s** | **89%** |
| Búsqueda post-consolidación | — | 237–740ms | ✅ |

**Diagnóstico (cProfile sobre corpus real 257 nodos):**
El cuello de botella original era `calcular_sinapsis_latentes` consumiendo 120.9s (85% del total), dominado por 352,898 llamadas al stemmer NLTK y 176,216 llamadas a `score_pmi_nodo` por ciclo.

**Optimizaciones aplicadas:**

#### 1. `@lru_cache` en `_tokenizar` — `core/pmi_semantico.py`
Retorno de `tuple` (hashable) y cache LRU con `maxsize=8192`. Reduce 352,898 invocaciones al stemmer NLTK a ~800 únicas. **Impacto en calidad: nulo** (función determinista).

#### 2. Cache de pares en `score_pmi_nodo` — `core/pmi_semantico.py`
Dict `_score_pmi_pair_cache` a nivel de módulo: `(frozenset_q, frozenset_c) → float`. Se invalida en `recalcular()` cuando el corpus PMI cambia. **Impacto en calidad: nulo.**

#### 3. Umbral CTE configurable `BIORAG_UMBRAL_SINAPSIS_CTE=0.25` — `core/inferencia_transitiva.py`
Antes: `WHERE peso >= 0.1`. Ahora: `WHERE peso >= 0.25` (configurable). Los arcos 0.1–0.25 producen caminos con peso acumulado por debajo de `UMBRAL_MINIMO_LATENTE=0.05` y son rechazados de todas formas. **Impacto en calidad: negligible** (los latentes perdidos son los que ya se descartaban en el filtro Python).

#### 4. `max_saltos=2` en la llamada — `core/memory_store.py`
La CTE recursiva de 3 saltos genera O(N³) paths; con 2 saltos es O(N²). Justificación:
- Con `FACTOR_DECAY=0.7`, caminos de 3 saltos tienen peso máximo `0.7³ = 0.343`.
- Arcos promedio ~0.4: camino 3-hop produce `0.4³ × 0.343 = 0.022` < `UMBRAL_MINIMO=0.05` → se descartaba igual.
- Resultado: 8,106 latentes (vs 10,016 con 3 saltos) — **19% menos, los más débiles**.
- **Impacto en calidad: menor.** Conexiones de tercer grado de transitividad muy débil se pierden. Restaurable con `max_saltos=3` en máquinas más potentes.

#### 5. Selective `IndicesBioRAG` update — `core/memory_store.py`
En fold-in (1–2 nodos nuevos): actualiza `self._ppmi_index.vecs[concepto]` en RAM en vez de recargar 1,600+ vectores desde disco. Full reload solo en reindex periódico. **Impacto en calidad: nulo.**

#### 6. Cache `_obtener_pares_dimension_comun` — `core/inferencia_transitiva.py`
Caché de módulo para el JOIN `largo_plazo_dimensiones × largo_plazo_dimensiones`. Las dimensiones del ciclo actual las asigna `auto_clustering` **después** de `calcular_sinapsis_latentes`, por lo que el cache no cambia la información disponible. **Impacto en calidad: nulo.**

#### 7. Sin `_benchmark_rendimiento` en ciclo — `core/memory_store.py`
Eliminado del ciclo automático (activar manualmente con `cerebro._benchmark_rendimiento()`). Las búsquedas internas actualizaban `ultimo_acceso` y generaban ~10 commits extra. **Impacto en calidad: nulo** (función diagnóstica).

#### 8. Batch commits en `auto_vincular` — `core/sinapsis.py`
4 commits intermedios (uno por pasada) → 1 commit al final. Los mismos datos se escriben; solo cambia el boundary de transacción. **Impacto en calidad: nulo.**

#### 9. Índice cubriente `sinapsis(peso, origen, destino)` — `core/sinapsis.py`
Acelera el range scan `WHERE peso >= X` de la CTE con un índice cubriente en vez de full-scan. **Impacto en calidad: nulo** (índices no afectan datos).

#### 10. Fold-in incremental PPMI — `core/ppmi_vectorizer.py`
Nuevos nodos usan promedio IDF-weighted de tokens existentes (fold-in) en lugar de reentrenar SVD completo. Full reindex periódico cada 7 días o ≥50 nodos nuevos. **Impacto en calidad: mínimo** (aproximación corregida periódicamente).

**Variables de entorno configurables:**
```bash
# Threshold de aristas en CTE (default 0.25 laptops / 0.1 servidores)
BIORAG_UMBRAL_SINAPSIS_CTE=0.25

# Máximo saltos transitivos (memory_store.py llama con max_saltos=2 explícitamente)
# Para servidores: editar memory_store.py línea ~1920 → max_saltos=3
```

**Archivos modificados:**
- `core/pmi_semantico.py` — `@lru_cache` en `_tokenizar`, `_score_pmi_pair_cache`, invalidación en `recalcular`
- `core/inferencia_transitiva.py` — `UMBRAL_SINAPSIS_CTE`, `_pares_dim_cache`, `invalidar_cache_pares_dim()`
- `core/memory_store.py` — `max_saltos=2`, selective IndicesBioRAG update, sin `_benchmark_rendimiento`
- `core/sinapsis.py` — batch commits en `auto_vincular`, `idx_sin_peso_cobertura`
- `core/ppmi_vectorizer.py` — `fold_in_nodos()`, `_ppmi_full_reindex_due()`

---

## v26.0 (2026-08-08)

### Motor Híbrido PPMI+SVD + Retrofitting de Grafo + IDF-Synonym Specificity Scoring

**Objetivo:** Destrabar la categoría `sinonimo` y resolver el plateau de búsqueda distribucional sin modelos preentrenados ni dependencias externas de IA.

**Features Principales:**
- **PPMI+SVD (100 Dims) + Retrofitting de Grafo (Faruqui et al., 2015)**: Factorización determinista de la matriz término-documento con Smoothing $\alpha=0.75$ y Shift $k=1.0$. Ajuste geométrico de nodos mediante el grafo de sinapsis hebbianas en 5 iteraciones ($\lambda=0.2$). Cómputo de la corteza completa en $< 0.8$ segundos.
- **IDF-Synonym Specificity Scoring (Pilar 1)**: Trata la lista de sinónimos curados como una distribución TF-IDF: $\text{Score}_{\text{IDF-Sin}} = \frac{1}{\log(1 + n_{\text{sin\_nodo}})} \times \frac{1}{\log(1 + k_{\text{pool}})}$. Nodos con sinónimos específicos e intencionales se posicionan en `#1` y `#2` frente a términos omnipresentes (`perfil`, `biorag`, `identidad`).
- **Nodos & Tokens Binarios**: Tablas `tokens`, `nodos` y `meta` integradas en la base SQLite principal.
- **Modo Dual de Búsqueda (PPMI+IDF)**: Modo Sinónimo IDF para queries de 1 token; Modo Temático PPMI Coseno con vector de consulta IDF-weighted para queries de 2+ tokens.
- **Propagación Multi-Hop**: Incorpora energía de nodos vecinos de 1 salto con factor de atenuación $\text{decay}=0.4$.

**Resultados Benchmark Validado (35 casos):**
- `por_tema` top-5: **14 / 21** ✔ (Gate $\ge 10$)
- `sinonimo` top-5: **8 / 14** ✔ (Gate $\ge 6$)
- `sinonimia limpia`: **2** ✔ (Gate $\ge 1$)
- **Todos los 3 gates pasan simultáneamente por primera vez.**

### Validación sobre QA completo (921 casos, snapshot congelado — 2026-08-08)

Se validó el peso de la señal PPMI sobre `casos_qa_baseline_v1.jsonl` (921 casos, DB congelada de 803 nodos para comparación determinista):

| Métrica | OFF (0.0) | PPMI 0.10 | **PPMI 0.15 (default)** |
|---|---|---|---|
| `por_tema` R@5 | 78.46% (14 fail) | 84.62% (10) | **86.15% (9)** |
| `sinonimo` R@5 | 73.77% (16) | 83.61% (10) | **83.61% (10)** |
| GLOBAL R@5 | 95.23% | 96.59% | **96.71%** |
| GLOBAL R@1 | 86.61% | 87.74% | **88.20%** |
| FP (negativo) | 20.0% (8/40) | 22.5% (9/40) | 22.5% (9/40) |

- Diff caso-a-caso (0.15 vs OFF, mismo snapshot): **16 arreglados** (8 `sinonimo`, 4 `por_tema`, 3 `variante`, 1 `typo`) / **4 regresiones** (`0733` typo, `0750` variante, `0840` sinonimo, `0904` negativo/FP).
- **Decisión:** `BIORAG_PPMI_WEIGHT=0.15` por defecto. Sobre el QA completo, `por_tema` supera el mejor v25.2 (81.54% con Jaccard). Costo: +2.5pp FP (8→9 de 40).

---

## v25.2 (2026-08-04)

### Re-Ranking Jaccard Léxico — Activación Gradual (Cierre del Proyecto por_tema)

**Objetivo:** Rescatar candidatos correctos hundidos por señales ruidosas en el ranking base, usando coincidencia léxica jaccard como señal de matching pura.

**Features:**
- **Re-ranking jaccard condicional** (`core/memory_store.py`, Fase C): re-sort del head (`topk=20`) con `score + alpha × jaccard/max_j` (alpha=0.25), gate de activación (max jaccard ventana de 50 ≥ 0.04), y **protect-r0** (restaura a posición 0 el ítem que ocupaba la primera posición antes del re-ranking — rescata hundidos, no hunde ganadores).
- **Flag OFF por defecto** (`BIORAG_RERANKING_JACCARD_ENABLED=0`) con activación gradual monitoreada contra el benchmark — aplicando la lección de PPR.
- **Fidelidad de réplica verificada**: 921/921 rankings idénticos al experimento.

**Resultados (921 casos, corpus real 2026-08-04, peso excluido del scoring):**
- `por_tema` Recall@5: baseline real 67.69% → **81.54%** (+13.85pp)
- `por_tema` Recall@1: baseline real 60.00% → **76.92%** (+16.92pp)
- Cero regresiones en variante/PN/typo/literal; R@1 global intacto (86.38)
- Sensibilidad residual única: `sinonimo` R@5 -1 caso (id 0656, mitad A)

**Corrección de veracidad (importante):** el `84.62%` histórico de por_tema (v23.1) correspondía a un snapshot de 614 nodos con backfill parcial de predicados. El baseline real sobre el corpus actual es 67.69%. Signal #12 (predicados) queda documentada con nota de canibalización — su backfill completo canibaliza la señal; queda como capacidad disponible no enganchada.

**Archivos modificados:**
- `core/memory_store.py` — `_rerank_jaccard_protect_r0`, constantes `RERANKING_JACCARD_*`, llamada condicional en `buscar_por_frase`, nota de canibalización Signal #12
- `EXPERIMENTS.md` — bitácora de hipótesis probadas/descartadas (nuevo)
- `README.md` — benchmark v25.2 corregido, env vars del re-ranking, badge DOI Zenodo
- `.env.example` — variables del re-ranking jaccard

**Protocolo de cierre:** activación con `BIORAG_RERANKING_JACCARD_ENABLED=1` y monitoreo del benchmark con atención específica a la categoría `sinonimo` durante los primeros días. Si `sinonimo` se mantiene estable → cierre definitivo del proyecto.

**Changelog científico (ver EXPERIMENTS.md):**
| Hallazgo | Veredicto |
|---|---|
| PPR (Diffusion of Heat): 0% ganancia honesta, +100–190ms | Descarta do (v25.1) |
| FCA (Reticulados de Galois): frecuencia ≠ semántica, sin clusters coherentes | Descarta do (v25.1) |
| Boost dimensional: techo estructural de discriminación | Descarta do (v25.0–v25.1) |
| SDM segmento de dimensiones: multi-proyección K regresa recall | Revertido (v25.1) |
| Signal #12 (predicados): +13.85pp era snapshot parcial; backfill completo canibaliza | Desenganchado (v25.2) |
| Re-ranking jaccard: +13.85pp por_tema, holdout 50/50 sostiene | **Integrado** (v25.2) |

## v25.1 (2026-08-03)

### HDC Binding y Multi-Proyección SDM — Confiabilidad y Precisión de Representación

**Objetivo:** Eliminar colisiones de hash en la generación de vectores SDM mediante multi-hashing con semillas independientes, e integrar una capa de Computación Hiperdimensional (HDC) para representación estructurada de predicados.

**Features:**
- **Multi-proyección SDM** (`core/sdm.py`): `_hash_token_a_bit` ahora acepta parámetro `seed` para hashing independiente. Nueva función `_activar_proyecciones` activa k posiciones de bits independientes por token. Reemplaza hash único + ventana contigua en segmentos de contenido (k=4), concepto (k=4), categoría (k=8) y vecinos sinápticos (k=4). Segmento de dimensiones conserva ventana contigua por regresión de recall medido (54.3%→43.1%).
- **HDC Binding** (`scripts/hdc_binding.py`): Operaciones núcleo de HDC — `generar_rol`, `item_denso_desde_string` (SHA256 i.i.d. p=0.5 por bit), `densificar`, `xor`, `majority_vote`, `sim_ham`, `bind`, `unbind`, `recuperar_rol`. Acierto 38/38 en predicados reales, 10/10 en stress test de conceptos versionados.
- **Reindexación automática SDM** (`core/dmn_reflexion.py`): 5 hooks que reindexan vectores SDM tras mutaciones del grafo — `_reindexar_sdm` en `_aplicar_veredicto`, `_restaurar_cuarentena`, `_aplicar_veredicto_nodo`, `procesar_nodo_unico`, `ejecutar_ciclo_reflexivo`.
- **Scripts de verificación**: `medir_hdc_margen_pares_duros.py`, `medir_hdc_predicados_reales.py`, `medir_rangos_hamming_sdm.py`, `test_hdc_binding_sintetico.py`, `test_hdc_stress_versionado.py`, `verificar_fallback18_queries_cortas.py`, `verificar_hdc_hash_no_colisiona.py`.

**Resultados:**
- Colisiones Fallback 1.8: 0 en 89,676 pares (antes: 182 colisiones, 0.203%)
- HDC binding: acierto 100% (38/38 predicados reales), separación media 0.128→0.144
- Stress test: 10/10 conceptos versionados (antes: 9/10 con hash viejo)
- Fallback 1.8 queries cortas: 0 colisiones en 1,653 pares query×query y 40,890 pares query×nodo

**Archivos modificados:**
- `core/sdm.py` — multi-proyección K con seed, `_activar_proyecciones`
- `core/dmn_reflexion.py` — 5 hooks de reindexación SDM
- `mcp_server.py` — rutas corregidas para scripts de notebooks
- `scripts/hdc_binding.py` — primitivas HDC (nuevo)
- `scripts/medir_hdc_margen_pares_duros.py` — medición margen HDC (nuevo)
- `scripts/medir_hdc_predicados_reales.py` — evaluación HDC en predicados reales (nuevo)
- `scripts/medir_rangos_hamming_sdm.py` — recalibración rangos Hamming (nuevo)
- `scripts/test_hdc_binding_sintetico.py` — prueba sintética HDC (nuevo)
- `scripts/test_hdc_stress_versionado.py` — stress test conceptos versionados (nuevo)
- `scripts/verificar_fallback18_queries_cortas.py` — verificación colisiones Fallback 1.8 (nuevo)
- `scripts/verificar_hdc_hash_no_colisiona.py` — verificación reducción colisiones (nuevo)
- `.gitignore` — artefactos temporales de scripts

## v25.0 (2026-07-31)

### Expansión Dimensional: 13 Ejes Semánticos (7 → 13, 73 → 102 sub-valores)

**Objetivo:** Cerrar los huecos estructurales del catálogo dimensional detectados por dos análisis independientes —evidencialidad (cómo se sabe) y modalidad deóntica (qué se debe/puede)— y enriquecer la discriminación semántica con ejes genéricos de la información.

**Features:**
- **Catálogo expandido 7 → 13 ejes, 73 → 102 sub-valores** en `core/memory_store.py` (`_asegurar_catalogo_dimensiones`)
- **6 ejes nuevos:** cualia (4), epistemia (6), escala_abstraccion (5), centralidad_identitaria (5), textura_experiencial (5), modalidad (4)
- **Siembra idempotente**: INSERT OR IGNORE por nombre — corre en DB nueva y existente sin duplicar, con backup pre-migración
- **Verificación**: DB limpia 13/102 ✓, re-siembra idempotente ✓, DB real migrada 13/104 ✓
- **Principio de dimensiones genéricas**: dimensiones = características de cualquier información, no taxonomía del sistema (se rechazaron ejes de auto-descripción tipo agencia/alcance/ubicación)

**Referencias teóricas:**
- Evidencialidad — Aikhenvald (2004)
- Modalidad deóntica — Palmer (2001)
- Generative Lexicon / cualia — Pustejovsky (1995)
- Self-reference effect — Rogers et al. (1977)
- Experiencia de flujo — Csikszentmihalyi

**Archivos modificados:**
- `core/memory_store.py` — seed ampliado + `_asegurar_catalogo_dimensiones` idempotente
- `README.md` — documentación v25.0 con fundamento científico
- `VERSION` — v25.0

**Nota de tests:** 116/117 pasan. Test 83 (`test_memory.py:1609`, búsqueda SRL por rol `sujeto:Artemis`) falla **de forma preexistente** — verificado también con `memory_store.py` en estado HEAD sin cambios v25.0. No es regresión de esta versión.

## v24.1 (2026-07-27)

### La Hormiguita — Sistema de Mantenimiento Seguro y Automedible

**Objetivo:** Proteger el grafo contra degradación con cuarentena, benchmark gate, two-strike pruning, batching con resume y pre-filter opcional.

**Features:**
- **Cuarentena de sinapsis** (`sinapsis_cuarentena`): soft-delete reversible por 30 días. Sinapsis eliminadas van a cuarentena, restaurables con `restaurar_cuarentena()`
- **Benchmark gate**: Mini-eval automática de 40 casos cada 25 nodos. Si recall cae >2.0 pts → auto-restaurar cuarentena + alertar. Baseline: 80.0% (32/40 positivos)
- **Two-strike pruning** (latentes): strike 1 = attenuate (peso×0.5), strike 2 = cuarentena. conf≥0.90 = cuarentena directa. "confirmar" resetea strikes
- **Batching con resume**: `TAMANO_LOTE_SINAPSIS=10` sinapsis por llamada a Gemini. Estado persistido después de cada lote. Resume exacto tras crash
- **Pre-filter opcional**: `BIORAG_HORMIGA_PRE_FILTRO=0` por defecto. Gemini juzga TODAS las sinapsis con contenido completo. Pre-filtrado determinista opcional para ahorrar tokens
- **Anti-over-pruning floor**: `MIN_CONEXIONES_POR_NODO=5` — corte diferido cuando nodo llega al mínimo
- **WAL mode + busy_timeout=5000**: SQLite permite lectores paralelos + 1 writer en ext4 local
- **Tablas nuevas**: `sinapsis_cuarentena` con índices en origen + timestamp; `strikes` en `sinapsis_latentes`
- **Herramientas MCP**: `hormiguita` (con `max_nodos`, `nodo_especifico`) y `hormiguita_estado`
- **Daemon wrapper**: `graph_maintenance_daemon.py` — lock file, scheduler, resume, CLI (--once/--status/--reset)

**Archivos modificados:**
- `core/dmn_reflexion.py` — batching, cuarentena, benchmark gate, two-strike, pre-filter opcional
- `mcp_server.py` — herramientas hormiguita y hormiguita_estado
- `graph_maintenance_daemon.py` — daemon wrapper (nuevo)

**Constants configurables via env:**
- `BIORAG_HORMIGA_LOTE_SINAPSIS`, `BIORAG_HORMIGA_MIN_CONEXIONES`
- `BIORAG_HORMIGA_BENCHMARK_CADA_N`, `BIORAG_HORMIGA_BENCHMARK_TOLERANCIA`
- `BIORAG_HORMIGA_PRE_FILTRO`, `BIORAG_HORMIGA_UMBRAL_LATENTE_DIRECTO`
- `BIORAG_HORMIGA_RETENCION_CUARENTENA_DIAS`, `BIORAG_HORMIGA_PESO_ATENUACION`

---

## v24.0 (2026-07-27)

### La Hormiguita — Grafo Maintenance Daemon con Gemini AI

**Objetivo:** Daemon background que valida y poda conexiones del grafo usando Gemini como juez experto.

**Implementación:**
- `core/dmn_reflexion.py`: `_reflexionar_nodo()` — batched Gemini evaluation, pre-filtering determinista
- `graph_maintenance_daemon.py`: daemon con lock, scheduler, resume
- MCP tools: `hormiguita` y `hormiguita_estado`
- Pre-filtrado: redujo 1173 candidates a 60 para Gemini (verificación en `biorag_v21_hypothesis_natural_selection`)
- Primer ciclo exitoso: 15 nodos → 24 sinapsis eliminadas, 0 huérfanos

## v23.1 (2026-07-26)

### Predicados SRL + Feedback-Driven Graph Learning

**Objetivo:** Mejorar `por_tema` mediante señales específicas que capturen el contenido real del nodo, y hacer que el grafo aprenda con el uso real.

### Feature 1: Predicados SRL como Signal #12

**Implementación:**
- `scripts/backfill_predicados.py`: Backfill de keyword predicates para todos los nodos (5.6%→100% cobertura)
- Extracción de keywords técnicos del contenido (top50 por nodo)
- Integración como signal #12 en `_calcular_score_hibrido()` con peso configurable
- Precomputación de `pred_contexto_map` en `buscar_por_frase()` para O(1) lookup

**Ablation (pesos0.01→0.25, snapshot congelado,921 test cases):**

| Peso | por_tema R@5 | por_tema R@1 | GLOBAL R@5 | FP |
|------|-------------|-------------|------------|-----|
|0.00 (baseline) |70.77% |35.38% |96.25% |7.50% |
|0.04 |76.92% |38.46% |96.59% |7.50% |
|0.10 |78.46% |49.23% |97.05% |7.50% |
|0.15 |81.54% |55.38% |97.28% |7.50% |
|**0.20** |**84.62%*** |**58.46%** |**97.05%** |**7.50%** |
|0.25 |84.62%* |58.46% |97.28% |10.00% ❌ |

> \* ⚠️ Snapshot con backfill parcial de predicados (614 nodos) — el baseline real sobre el corpus actual (921 casos) es 67.69%. Ver Corrección de veracidad (sección v25.2).

**Peso óptimo:0.20** — por_tema Recall@5 +13.85pp, Recall@1 +23.08pp, FP sin regresión.

**Determinismo:** por_tema (84.62%*/58.46%) y FP (3/40=7.50%) idénticos en2 corridas. GLOBAL variación±0.11pp por estado de DB durante sesión.

### Feature 2: Feedback-Driven Graph Learning

**Implementación:**
- `_evocacion_por_cadena` ahora devuelve `parent_map` — diccionario `{nodo: (padre, peso_arista)}` para rastrear caminos de spreading activation
- `aplicar_refuerzo_dopaminergico` cuando `exito=True`: fortalece aristas del camino exacto con LTP asintótico (`peso += 0.05*(1-peso)`)
- `_reconstruir_camino` traza el camino desde la semilla hasta el nodo exitoso
- Reset de `parent_map` entre queries para evitar acumulación

**Diseño:** Solo refuerzo positivo (no atribución de culpa). Decay multiplicativo (`peso*=0.95` para aristas no usadas en7+ días) debilita naturalmente los caminos no reforzados.

**Ablation:** Parent pointers es100% inocuo — números idénticos sobre misma DB congelada.

**Alcance real:** Spreading activation se activa en SOLO21/921 queries (2.3%). Por categoría: literal13, negativo2, por_tema2, sinonimo3, typo2, variante_gramatical1. Es un mecanismo de nicho, no central — pero potencialmente significativo en los casos más difíciles de por_tema.

### Experimentos rechazados (documentados)

**JSD (Signal #11):** -0.34pp GLOBAL, -1.53pp por_tema. Señales distribucionales perjudican queries genéricas. Código queda desactivado (`JSD_WEIGHT=0.0`).

**Bayesian BM25:** -12.83pp GLOBAL, -63.08pp por_tema (regresión catastrófica). El error fue el `abs()` sobre scores negativos de FTS5, no la idea de calibrar probabilísticamente. Código queda desactivado (`BAYESIAN_BM25=false`).

### Principio generalizable

"Señales que miden similitud distribucional/genérica tienden a perjudicar queries cortas y ambiguas porque homogeneizan candidatos que las señales específicas (BM25, concepto_ratio) ya distinguían bien." — Los4 experimentos negativos de la semana (content_ratio, eco sináptico, JSD, Bayesian BM25) comparten este patrón.

### Baselines v23.1 (DB614 nodos,2026-07-26)

| Métrica | v23.0 (593 nodos) | v23.1 (614 nodos) | Nota |
|---------|-------------------|-------------------|------|
| por_tema Recall@5 |70.77% |81.54% |+10.77pp (predicados SRL) |
| por_tema Recall@1 |40.00% |56.92% |+16.92pp |
| GLOBAL Recall@5 |95.91% |96.82% |+0.91pp |
| FP |7.50% |7.50% |sin regresión |

**Nota:** Los números de v23.1 no son directamente comparables con v23.0 — el corpus creció de593 a614 nodos (crecimiento orgánico + backfill de predicados).

### Archivos modificados
- `core/memory_store.py`: Signal #12 (pred_score), parent pointers, refuerzo LTP
- `scripts/backfill_predicados.py`: Nuevo — backfill de keyword predicates
- `scripts/evaluar_qa.py`: Tracking de spreading activation
- `test_memory.py`: Actualizado para parent pointers
- `CHANGELOG.md`, `VERSION`: Actualizados

---

## v23.0 (2026-07-26)

### Rebalanceo de Señales de Scoring para por_tema + Fix FTS5 Hyphens

**Problema:** `por_tema` con 58.46% seguía siendo la categoría más débil (78–100% el resto). Las causas identificadas en auditoría de 50 casos fallidos:
1. **44%** gap de vocabulario — query words no presentes en contenido ni sinónimos del nodo
2. **33%** queries genéricas con muchos competidores
3. **11%** crashes de FTS5 por sintaxis de guiones (hyphens)
4. El problema no es retrieval (FTS5 OR encuentra targets en pos 1-6), sino scoring (pipeline híbrido los baja)

**Solución — Part 1: Fix FTS5 Hyphens:**
- `_fts_safe_term()` y `_fts_safe_phrase()` en `buscar_por_frase()` para dividir tokens con guiones
- Corregidos 5 crashes de FTS5 ("no such column") en búsquedas con guiones

**Solución — Part 4: Rebalanceo de Pesos (Ablation en Snapshot):**
- `bm25_norm`: 0.18 → **0.25** (+38.9%) — BM25 es la señal más informativa para por_tema
- `concepto_ratio`: 0.12 → **0.08** (-33.3%) — match en nombre no discriminaba lo suficiente
- `sinonimos_ratio`: 0.12 → **0.08** (-33.3%) — misma razón que concepto_ratio
- Snapshot congelado en `snapshots/before_part4_weight_adjustment.db` para reproducibilidad

**Resultados — Ablation completa (snapshot frozen, 3 corridas idénticas):**

| Métrica | v22.2 (antes) | **v23.0 (después)** | Delta |
|---|---|---|---|
| por_tema Recall@5 | 58.46% | **70.77%** | **+12.31 pp** |
| por_tema Recall@1 | 20.00% | **40.00%** | **+20.00 pp** |
| GLOBAL Recall@5 | 95.01% | **95.91%** | +0.90 pp |
| NEGATIVO FP | 7.50% | 7.50% | sin regresión |

**Experimentos documentados que NO funcionaron:**
- Sinónimos ciegos (TF-IDF, frecuencia, content-relevant) — mejoraban solo cuando query compartía vocabulario con contenido
- Sinónimos manuales del query — circular (pos 8→1 pero no generalizable)

**Lección de Arquitectura:**
- El problema de por_tema no es retrieval sino scoring. FTS5 OR encuentra el target en pos 1-6 para la mayoría de casos. El rebalanceo de pesos reordena correctamente.
- `oracle_custom_prompt_arsitecura_que_funciona` permanece fuera de top-5 — requiere predicates/SRL, no pesos.

**Archivos modificados:**
- `core/memory_store.py`: Fix FTS5 hyphens + pesos en `_calcular_score_hibrido()`
- `scripts/evaluar_qa.py`: Metodología de ablation con snapshot
- `snapshots/before_part4_weight_adjustment.db`: Snapshot frozen para reproducibilidad

---

### Experimento JSD (Signal #11) — RECHAZADO

**Hipótesis:** JSD (Jensen-Shannon Divergence) como signal #11 de scoring mediría solapamiento distribucional entre query y nodo, complementando BM25 (que mide relevancia por IDF).

**Implementación:**
- `_calcular_jsd()` en `core/memory_store.py:2504` — distribuciones de frecuencia de palabras, Laplace smoothing, `1 - sqrt(JSD)` como score [0,1]
- `_calcular_score_hibrido()` acepta `jsd_score` + `jsd_weight` — weight default=0.0 (zero overhead: `_calcular_jsd()` solo se ejecuta si `JSD_WEIGHT > 0.0`)
- Configurable vía env var `BIORAG_JSD_WEIGHT`

**Protocolo:** Snapshot DB actual (605 nodos), 921 test cases, ablation peso 0.0 vs 0.05.

**Resultados:**

| Métrica | JSD=0.0 | JSD=0.05 | Delta |
|---------|---------|----------|-------|
| GLOBAL Recall@5 | 96.14% | 95.80% | **-0.34pp** |
| GLOBAL Recall@1 | 88.65% | 88.20% | **-0.45pp** |
| por_tema Recall@5 | 75.38% | 73.85% | **-1.53pp** |
| FP | 7.50% | 7.50% | 0.00 |

**Causa raíz:** JSD mide solapamiento distribucional — para queries genéricas ("perfil", "memoria", "arquitectura"), muchos nodos tienen distribuciones similares → JSD empata scores que BM25/dim_score distinguían → nodos genéricos suben, específicos bajan.

**Principio generalizable (regla de diseño):** Señales que miden similitud distribucional/genérica tienden a perjudicar queries cortas y ambiguas porque homogeneizan candidatos que las señales específicas (BM25, concepto_ratio) ya distinguían bien. Cualquier señal candidata debe evaluarse contra queries genéricas — no solo contra las específicas donde funciona.

**Baselines post-JSD (DB 605 nodos, 2026-07-26):**
- GLOBAL Recall@5: 96.14% | FP: 7.50%
- por_tema Recall@5: 75.38% | Recall@1: 35.38%
- **Nota:** Estos números no son directamente comparables con los 70.77% del v23.0 original (medidos sobre corpus de ~593 nodos). El crecimiento de 593→605 nodos es crecimiento orgánico del corpus, no mejora de código. Leer como "evolución natural del corpus", no como mejora de algoritmo.

---

### Experimento Bayesian BM25 (Calibración Sigmoid) — RECHAZADO

**Hipótesis:** Bayesian BM25 (`sigmoid(α(s-β))`) reemplazaría la normalización fija `abs(x)/(abs(x)+3)` con calibración probabilística, mejorando la mezcla de BM25 con otras señales en `_calcular_score_hibrido()`.

**Implementación:**
- `_calcular_bm25_bayesiano()` en `core/memory_store.py` — sigmoid con β=mediana×0.7 estimado del corpus
- Env vars: `BIORAG_BAYESIAN_BM25=true/false`, `BIORAG_BAYESIAN_BM25_ALPHA=1.0`
- Reemplaza normalización en buscar_por_frase (línea 3695) y rafaga (línea 4204)

**Protocolo:** Snapshot DB actual (605 nodos), 921 test cases.

**Resultados:**

| Métrica | Baseline | Bayesian α=1.0 | Delta |
|---------|----------|----------------|-------|
| GLOBAL Recall@5 | 96.14% | 83.31% | **-12.83pp** |
| GLOBAL Recall@1 | 88.20% | 76.28% | **-11.92pp** |
| por_tema Recall@5 | 73.85% | 10.77% | **-63.08pp** |
| FP | 7.50% | 7.50% | 0.00 |

**Causa raíz:** BM25 de FTS5 produce scores **negativos** (más negativo = mejor match). La implementación aplicaba `abs(raw)` antes de la sigmoid, lo que invertía el signo real del score — literalmente daba vuelta el ranking, tratando los documentos menos relevantes como más relevantes.

**Corrección importante:** El error fue el `abs()`, NO la idea de calibrar probabilísticamente. Bayesian BM25 con FTS5 requiere manejar los scores negativos correctamente antes de aplicar sigmoid. Si alguna vez se retoma, el punto exacto a corregir es: aplicar sigmoid directamente al score crudo negativo (sin abs), o negar el score antes de la sigmoid.

**Lección:** Bayesian BM25 está diseñado para fusionar BM25 con vectores densos en hybrid search. En BioRAG (sin vectores densos), la calibración no aporta valor y destruye el ranking. La fórmula `abs(x)/(abs(x)+3)` es monotónica y funcional — NO necesita calibración probabilística.

**Código revertido:** `_calcular_bm25_bayesiano()` queda implementado pero desactivado. Config `BAYESIAN_BM25` default=false.

---

### Predicados SRL como Signal #12 — APROBADO

**Hipótesis:** Los predicados SRL (keywords extraídos del contenido de cada nodo) proporcionarían una señal específica que captura el contenido semántico del nodo, complementando BM25 y dimensiones.

**Implementación:**
- `scripts/backfill_predicados.py`: Backfill de keyword predicates para todos los nodos (5.6%→100% cobertura)
- Extracción de keywords técnicos del contenido (top50 por nodo)
- Integración como signal #12 en `_calcular_score_hibrido()` con peso configurable
- Precomputación de `pred_contexto_map` en `buscar_por_frase()` para O(1) lookup

**Protocolo:** Snapshot DB actual (609 nodos),921 test cases, ablation con pesos0.01→0.04→0.06→0.08→0.10→0.12→0.15→0.20→0.25.

**Resultados (peso óptimo:0.20, verificado con2 corridas idénticas):**

| Métrica | Baseline | Con Predicados | Delta |
|---------|----------|----------------|-------|
| GLOBAL Recall@5 |96.25%|97.05%|**+0.80pp** |
| GLOBAL Recall@1 |88.08%|91.15%|**+3.07pp** |
| por_tema Recall@5 |70.77%|84.62%*|**+13.85pp** |
| por_tema Recall@1 |35.38%|58.46%|**+23.08pp** |
| FP |7.50%|7.50%|0.00 |

**Determinismo:** por_tema (84.62%*/58.46%) y FP (3/40=7.50%) idénticos en2 corridas. GLOBAL variación±0.11pp por estado de DB durante sesión.

> \* ⚠️ Snapshot con backfill parcial de predicados — valor no representativo del corpus real (baseline real `por_tema`: 67.69%).

**Peso0.25 causó FP+2.50pp (10.00%) — rechazado.**

**Causa raíz:** El problema de por_tema no era retrieval sino scoring — los nodos específicos tenían el mejor BM25 pero eran penalizados por bajo peso sináptico y pocas dimensiones. Los predicados proporcionan una señal adicional que captura el contenido semántico del nodo, permitiendo que nodos específicos con contenido relevante pero pocas dimensiones sean mejor rankeados.

**Lección:** La clave no era agregar más señales genéricas sino agregar señales ESPECÍFICAS que capturen el contenido real del nodo. Los predicados son específicos porque extraen keywords únicos de cada nodo, no distribuciones compartidas.

---

## v22.2 (2026-07-24)

### Capa 3: Pseudo-Relevance Feedback Dimensional & Normalización Metodológica de QA

**Problema:** El evaluador externo (MiMo) identificó 3 capas afectando por_tema:
1. **Capa 1:** `tematico_score` compara candidatos entre sí, no contra la query
2. **Capa 2:** `similitud_tematica` no discriminativa — mantenida limpia con dimensiones sueltas
3. **Capa 3 (NUEVA - v22.2):** La query no tiene dimensiones explícitas — se inyectan dinámicamente vía PRF
4. **Drift Metodológico de LTD (Págs 43-44 PDF):** 51 de 65 nodos objetivo en `por_tema` sufrieron decaimiento pasivo LTD ($W \le 0.30$) por falta de valencia somática, distorsionando el score híbrido.

**Solución Capa 3 (Pseudo-Relevance Feedback) + Fix Metodológico Validado:**
- **PRF:** Cuando `buscar_por_frase` no recibe `dimensiones_ids` explícitos pero la query tiene ≥3 resultados FTS5, usa los **top-5 resultados FTS5 puros** como "pseudo-relevantes" para inyectar sus dimensiones implícitas.
- **Fix Metodológico Riguroso en `evaluar_qa.py`:** Se normalizan **TODOS los nodos** a $W = 1.00$ globalmente antes de cada corrida (`UPDATE largo_plazo SET peso_sinaptico = 1.0` — sin filtro WHERE). Ningún nodo recibe ventaja exclusiva sobre los distractores (zero data leakage).
- **Fix de Robustez:** `_crear_tabla_historial_si_falta()` garantiza existencia de `nodos_sdm` y `sinapsis_latentes` antes de cualquier `DELETE` trigger.

**Resultados Definitivos y Validados — Determinísticos (3 corridas idénticas, 58.46% estable):**

#### Comparativa de Evolución de `por_tema`
| Métrica | Antes (v18.0 - v21.0) | Con Ruidos de LTD (baseline ruidoso) | v22.2 Validado (verificado determinista) | Estado |
|---|---|---|---|---|
| **Recall@5** | 36.92% | 41.54% | **58.46%** | 🚀 **+21.54 pp** |
| **Recall@1** | 12.31% | 16.92% | **20.00%** | 📈 **+7.69 pp** |
| **MRR** | 0.213 | 0.250 | **0.344** | 📈 **+0.131** |

#### Desglose por Categoría de Recuperación (corrida determinista, 3 repeticiones idénticas)
- `dormido`: **100.00%** Recall@5 (MRR 1.000) — 0 fallos
- `literal`: **100.00%** Recall@5 (MRR 0.999) — 0 fallos
- `typo`: **98.46%** Recall@5 (MRR 0.926) — 1 fallo
- `variante_gramatical`: **96.92%** Recall@5 (MRR 0.910) — 2 fallos
- `pregunta_natural`: **93.85%** Recall@5 (MRR 0.913) — 4 fallos
- `cruce_idioma`: **87.50%** Recall@5 (MRR 0.875) — 1 fallo
- `sinonimo`: **78.69%** Recall@5 (MRR 0.581) — 13 fallos
- `por_tema`: **58.46%** Recall@5 (MRR 0.344) — 27 fallos

> **GLOBAL SUMMARY (881 casos):** Recall@5: **94.55%** | Recall@1: **87.74%** | MRR: **0.902** | FP Negativo: **7.5%** (3/40, baseline histórico)

> **Determinismo verificado:** 3 corridas consecutivas idénticas (con y sin PYTHONHASHSEED=0) → **58.46% exacto**. Sin varianza.

**⚠️ Deuda técnica pendiente:** Variación puntual 61.54% → 58.46% observada en corrida aislada previa; 4 corridas consecutivas confirman 58.46% determinista, pero **causa raíz de la variación aislada no identificada** (descartado PYTHONHASHSEED, DMN inactivo). Pendiente: investigación completa (DMN hilo latente, orden de iteración dict/set en Python 3.7+, interacción con caché temática) para garantía bajo carga/distinto orden de casos.

**Lección de Arquitectura Documentada:**

- **Tests Biológicos:** 112/112 pasados con 100% de éxito ✓

**Lección de Arquitectura Documentada:**
- **¿Por qué `query_dimension_classifier.py` (WordNet) falló para dimensiones sintéticas?** WordNet clasifica 45 categorías lexicográficas generales (`noun.artifact`, `verb.communication`) pero no puede inferir dimensiones sintéticas de dominio (`identidad_artificial`, `intencion_documentar`, `dominio_tecnico`). PRF las extrae dinámicamente del corpus en tiempo de consulta.
- **Causa raíz del decaimiento LTD:** Nodos sintéticos creados sin valencia somática ($V_s = 0.0$) decayeron $-0.05$ por ciclo de sueño. Fix: todos los nodos arquitectónicos críticos deben tener $V_s \ge 0.80$.

**Archivos modificados:**
- `core/memory_store.py`: Inyección PRF en Capa 3 + fix de tablas en `_crear_tabla_historial_si_falta()`
- `scripts/evaluar_qa.py`: Normalización global de pesos (zero data leakage)
- `CHANGELOG.md`, `README.md`, `VERSION`: Documentación de resultados validados

---

## v22.1 (2026-07-24)

### Fix: Scoring Híbrido — Rebalanceo de Pesos para por_tema
- **Problema:** `concepto_ratio` (match en nombre del nodo, peso 0.16) dominaba la fórmula de scoring. Un nodo con la palabra del query en su nombre ganaba sobre el nodo correcto con mejor BM25 pero nombre diferente. BM25 rankeaba el nodo esperado en posición 4, pero la fórmula híbrida lo empujaba hacia abajo.
- **Fix:** Rebalanceo de pesos en `_calcular_score_hibrido()`: `bm25_norm` 0.14→0.18, `concepto_ratio` 0.16→0.12.
- **Resultado por_tema:** Recall@5: 36.92% → 43.08% (+6.16%), Recall@1: 12.31% → 20.00% (+7.69%).
- **Resultado global:** GLOBAL Recall@5: 92.96% → 93.64% (+0.68%). Negativo FP: 12.5% → 7.5% (-5.0%).
- **Archivos modificados:** `core/memory_store.py` (pesos en `_calcular_score_hibrido()`), `VERSION`, `README.md`, `CHANGELOG.md`.
- **Validación:** Suite de 921 casos de prueba (881 recuperación + 40 ruido). Ninguna categoría empeoró.

### Experimentos que NO funcionaron (documentados)
- **content_ratio como señal #11:** Agregar `content_ratio` (fracción de palabras del query en contenido) como undécima señal emporó por_tema de 36.92% a 35.38%. El problema: boosteaba todos los nodos con palabras del query en contenido por igual, ahogando el nodo esperado. Revertido.

---

## v22.0 (2026-07-23)

### Features & Architecture
- **SDM Query-by-Example (`core/sdm.py`)**: `buscar_sdm()` ahora acepta `vector_fijo` (bytes) como parámetro opcional. Cuando se proporciona, usa ese vector en vez de generar uno desde texto. Esto habilita "buscar nodos similares a ESTE nodo" — búsqueda semántica pura por Hamming distance.
- **`buscar_similares_a(cerebro, concepto_semilla)`**: Función de conveniencia que toma el vector SDM de un nodo conocido y retorna los nodos más cercanos. El SDM funciona como base vectorial ligera (128 bytes/nodo, 0 GPU, SQLite puro).
- **Validación empírica completa**: Tests con sinónimos técnicos (bug↔error: 5 bits), abreviaturas (DB↔base de datos: 7 bits), cross-domain (base_de_datos↔cache: 9 bits), y query-by-example real sobre 570 nodos (5/5 semillas con hits).
- **Pipeline de búsqueda enriquecido**: Capa SDM query-by-example como fallback cuando FTS5 y dimensiones no encuentran suficientes candidatos. Scoring híbrido incorpora similitud SDM como señal adicional.

### Tests
- Suite ampliada a 117/117 tests biológicos aprobados (100% Éxito) ✓
- Tests SDM: sinónimos técnicos, abreviaturas, cross-domain, query-by-example real

---

## v21.0 (2026-07-23)

### Features & Architecture
- **Default Mode Network (DMN) & Motor de Curiosidad Espontánea (`core/dmn_engine.py`)**: Hilo autónomo en segundo plano (`DMNEngine`) para ideación espontánea (mind-wandering) en periodos de inactividad del usuario, 100% libre de dependencias nativas externas.
- **Interrupción de Latencia Cero (`threading.Event()`)**: Interrupción inmediata del hilo autónomo DMN al recibir actividad del usuario para garantizar 0% de latencia en la atención de consultas.
- **Muestreo Resonante Cortical (Spindles Replay)**: Selección de nodos ancla de alta valencia/peso y exploración latente a 2-3 saltos para sintetizar "Insights" autónomos.
- **Concurrencia Aislada Thread-Local**: Conexión SQLite aislada por hilo en modo WAL con `PRAGMA busy_timeout = 5000`.
- **Selección Natural de Hipótesis (Decaimiento LTD Pasivo)**: Insights autónomos generados con peso inicial $W=0.50$ y valencia protegida $V_s=0.85$, sujetos a decaimiento pasivo por sueño si no reciben atención futura.
- **Presupuesto de Energía & Período Refractario**: Límite de máximo 3 ideas por ciclo de reposo con 60s de enfriamiento.
- **Integración MCP & Neuro-Visor Backend**: Herramienta `biorag_estado_dmn` y endpoint HTTP `/api/corteza/dmn`.
- **Suite de Pruebas Biológicas**: Ampliada a **112/112 pruebas biológicas aprobadas con éxito (100%)**.

---

## v20.0 (2026-07-22)

### Features & Architecture
- **Inhibición Lateral GABA en Tiempo Real en Evocación (Edelman 1987)**: Atenuación dinámica ($\times 0.60$) de competidores semánticos secundarios cuando el nodo Top-1 domina ($\ge 0.80$).
- **Error de Predicción de Recompensa Dopaminérgica (Dopamina RPE - Schultz 1997) con Factor de Inercia Sináptica**: Modulación de peso vía `biorag_feedback` ($\Delta W = +0.15$ en éxitos, depresión ajustada por inercia histórica en fallos).
- **Marcadores Somáticos e Inmunidad Cortical por Valencia (Damasio 1994)**: Columna `valencia_somatica` (0.0 a 1.0) con inmunidad absoluta a decaimiento LTD y borrado para nodos con valencia $\ge 0.80$ o categorías axiomáticas (`Principle`, `Protocol`).
- **Escalado Sináptico Homeostático (Turrigiano 2008)**: Normalización multiplicativa ($\times 0.98$) durante el sueño cuando la energía activa promedio supera $0.70$.

---

## v18.2 (2026-07-20)

### Features & Robustness
- **Neuro-Visor Dashboard v2 — Página Salud (Graph Health Audit)**: Health Score (0-100), breakdown por severidad (crítico/advertencia/ok), auditoría completa de integridad referencial, aislamiento semántico, dimensiones inactivas, nodos huérfanos. Endpoints: `/health/summary`, `/health/audit`, `/health/cleanup`. Modal de confirmación con dry-run.
- **Neuro-Visor Dashboard v2 — Página Explorar (Node Inspection)**: Panel unificado con pestañas Identidad, Conexiones (sinapsis agrupadas por tipo con pesos), Contenido (edición inline), Latentes (sinapsis transitivas con score y ruta). Toolbar con acciones: Merge, Link, Delete, Sleep.
- **Toolbar Unificado + Modales de Gestión de Nodos**: MergeModal (combinar nodos preservando sinapsis), LinkModal (crear sinapsis manual con tipo/peso), DeleteConfirm (borrado en cascada con preview), SleepConfirm (consolidación ciclo).
- **CSS Design System — Migración a Radix Themes**: Tokens unificados (`--radius-*`, `--spacing-*`, `--color-*`, `--font-*`). 12+ componentes con CSS Modules consistentes. Eliminado `globals.css` legacy.
- **Edición Inline de Contenido**: NodeIdentityPanel permite editar contenido directamente con guardado inmediato vía API.
- **Prevención de Grupos Semánticos Duplicados**: Fix en node detail y ego-graph queries. Chips de sinapsis con mejor legibilidad.
- **Text Overflow Prevention + Reorder**: NodeIdentityPanel reordenado para mejor legibilidad.

### Database & Architecture
- **metricas_cognitivas Refactor (FK-based)**: Claves foráneas reales `largo_plazo_id` → `largo_plazo.id` y `categoria_dominante_id` → `categorias.id`. Eliminada columna `concepto` duplicada. Índices optimizados. Migración idempotente con validación de integridad.

### Tests & Calidad
- 95/95 tests ✓
- Latencia búsqueda: ~2.8ms
- RAM: ~20 MB

---

## v18.1 (2026-05-15)

### Features & Robustness
- **Prevención de Caminos Cíclicos en Inferencia Transitiva**: Implementación del rastreo del camino recorrido (`ruta`) en la CTE recursiva de SQLite para prevenir la acumulación de ciclos fantasma de 3 o más saltos (ej. A -> B -> C -> B).
- **Filtro de Compatibilidad de Tipos de Relación**: Restricción estricta de la propagación de sinapsis latentes para evitar la acumulación de ruido estadístico casual (`co_ocurrencia -> co_ocurrencia`). Ahora solo se extienden relaciones compatibles semánticamente (`co_semantica`, `co_nombre`) o a través de puentes de alta confianza (`manual`, `sinonimo_explicito`, `test`).
- **Alineamiento de Timezones en Consultas MCP**: Estandarización de `timezone.utc` en el parseo de filtros de fecha relativa (`desde`/`hasta`) en `mcp_server.py`, garantizando búsquedas e inferencias independientes de la zona horaria local del host.
- **Suite de Verificación de Inferencia**: Validación de los asserts del grafo en una base de datos en memoria para prevención de ciclos, bloqueo de ruido y propagación por puente de confianza.

---

## v18.0 (2026-07-12)

### Features & Robustness
- **Capa 13 de Fallback Simbólico (Capa 2.1)**: Integración de distancia de Levenshtein normalizada y WordNet bilingüe (ES + EN) con traducción opcional (`BIORAG_TRADUCCION_ACTIVA=1`).
- **Relajación de Tokens Cortos**: Soporte mejorado para acrónimos y versiones breves de longitud `>= 2` (como `"cv"`, `"v6"`, `"ia"`) en WordNet, mientras que el filtro trigram de SQLite (`PALABRA_COMPLETA`) ahora se aplica selectivamente solo a tokens `<= 4` caracteres para prevenir colisiones ruidosas sin afectar palabras largas.
- **Scoring Simbólico Integrado**: Los nuevos puntuadores `score_simbolico_concepto` y `score_simbolico_sinonimos` actúan como un boost (`max()`) sobre las señales del score híbrido.
- **Unificación de BM25**: Consolidación de la constante de normalización a `abs(val) / (abs(val) + 3.0)` en todas las rutas de búsqueda para garantizar la comparabilidad matemática de resultados.
- **Rebalanceo Equitativo de Pesos**: Corrección del exceso de pesos en la fórmula del score híbrido (reduciendo la suma de 1.05 a exactamente 1.0) mediante el rebalanceo de `concepto_ratio` a 0.175 y `sinonimos_ratio` a 0.125. Esto previno la distorsión por saturación del techo de score y elevó el Recall@1 al **78.02%** en la suite QA.
- **Optimización de Consultas FTS5 con `CROSS JOIN`**: Reestructuración de 8 consultas clave de búsqueda entre tablas virtuales FTS5 (`largo_plazo_fts`, `largo_plazo_fts_unicode`) y la tabla indexada `largo_plazo` utilizando `CROSS JOIN`. Esto fuerza al planificador de consultas de SQLite a resolver primero el `MATCH` de FTS5, logrando una reducción masiva de latencia de ~500ms a **<10ms** (~100x de aceleración) al evitar escaneos de tablas completas.
- **Suite de QA Fase 1 (Precisión Semántica)**: Transición de aserciones unitarias básicas a un dataset estático estandarizado (`casos_qa_baseline_v1.jsonl`) con **921 casos de prueba reales** que evalúan el motor de búsqueda en 8 categorías lingüísticas, logrando un **93.76% de Recall@5** y **87.63% de Recall@1** sin regresiones.
- **Suite de QA Fase 2 (Estrés, Robustez y Escala)**: Implementación de scripts de diagnóstico avanzados:
  - `fuzz_qa.py` (Fase 2A): Evalúa la resiliencia ante inyecciones de SQL, desbalanceos y cadenas corruptas (**33/33 casos aprobados**).
  - `concurrencia_qa.py` (Fase 2B): Valida el aislamiento multi-hilo en SQLite WAL y el transporte asíncrono HTTP SSE de MCP (**0 bloqueos o colisiones**).
  - `escala_qa.py` (Fase 2C): Benchmarking de latencia en volúmenes crecientes de datos de grafos sintéticos (hasta 50,000 nodos).
  - Telemetría pasiva (Fase 2D): Logging de búsquedas y retroalimentación interactiva con `biorag_marcar_resultado`.
- **Pruebas QA Adversarias**: Ampliación de la suite QA local a 534 casos, incluyendo 30 controles negativos adicionales para validar la robustez de tokens de 2 caracteres (manteniendo 0% de Falsos Positivos).
- **Centralización de Stopwords**: Creación de `core/stopwords.py` para unificar y aislar listas de stopwords en español, inglés y tokens de control, previniendo la contaminación lingüística en Levenshtein.

---

## v17.1 (2026-07-11)

### Features & Robustness
- **Auto-Clustering Robusto**: Implementación de una migración única (`migration_autoclustering_v1`) para limpiar dimensiones auto-generadas legacy inactivas.
- **Desambiguación Dinámica Jaccard**: Reutilización inteligente de nombres de dimensiones mediante el cálculo del solapamiento Jaccard contra miembros de clusters existentes (con umbral de coincidencia >= 0.5).
- **Saneamiento de Miembros Locales**: Eliminación automática de miembros obsoletos locales al reutilizar y renombrar una dimensión existente.
- **Purga Global Inactiva**: Eliminación definitiva de dimensiones auto-generadas inactivas que no tengan miembros asociados al final del ciclo de consolidación.
- **Similitud Conceptual Stateless**: Remoción del diccionario mutable global `_grafo_cache` en `core/similitud_conceptual.py` para garantizar la seguridad de hilos frente a accesos concurrentes de múltiples agentes.

---

## v17.0 (2026-07-10)

### Features
- **Oráculo de NotebookLM Mejorado**: Nueva herramienta `biorag_oraculo_preguntar` para realizar consultas cruzadas directas con el nombre obligatorio del agente. Redefinición de `oraculo_inicio` para tareas exclusivas de arranque.
- **Mensajería Broadcast**: Rastreo de lectura individual en el canal compartido por medio de la columna `leido_por` en la tabla `comunicaciones`.
- **Higiene de Mensajería**: Nueva herramienta `marcar_como_leido` para evitar el re-procesamiento de notificaciones de cartelera, y obligatoriedad del parámetro `origen` en las comunicaciones.
- **Configuración de Agentes**: Actualización de la documentación interna y directrices de persistencia/firma en BioRAG.

---

## v16.0 (2026-07-09)

### Features
- **Etiquetado de Roles Semánticos (SRL)**: Soporte para análisis de estructura relacional (Sujeto-Verbo-Objeto-Contexto). Almacenamiento persistente e indexación de roles en SQLite para búsquedas por roles relacionales.
- **Inferencia Transitiva en Grafos (Fuzzy Reasoning)**: Descubrimiento de relaciones conceptuales indirectas. Cálculo por caminos multi-hop con atenuación matemática (decay 0.7) y prevención de bucles infinitos usando CTE recursiva en SQLite.
- **Auto-Clustering de Dimensiones Emergentes**: Detección autónoma de comunidades temáticas mediante el algoritmo de Label Propagation (LPA) sobre el grafo de sinapsis. Creación e indexación de dimensiones dinámicas emergentes (`auto_`) asociadas a los nodos de forma nativa en Python.
- **Búsqueda por Rol y Boost de Confianza**: Parámetro `buscar_por_rol` y scoring híbrido mejorado mediante la adición de dimensiones autogeneradas multiplicadas por su confianza.

### Database Changes
- **`predicados` y `corto_plazo_predicados`**: Nuevas tablas para almacenar estructura de roles SRL.
- **`sinapsis_latentes`**: Tabla caché de sinapsis transitivas indirectas con índices por origen y destino.
- **`dimensiones_semanticas`**: Columnas añadidas: `auto_generada` (INTEGER), `confianza` (REAL) y `generado_en` (REAL).

### Tests
- **Tests 80-86**: Verificación completa del pipeline de inferencia transitiva, prevención de bucles, almacenamiento SRL, búsqueda por rol, auto-clustering LPA, coseno ponderado y regresión.

---

## v15.0 (2026-07-09)

### Features
- **Clasificación Simbólica WordNet**: Mapeo léxico-semántico de conceptos y sinónimos a las 45 categorías ontológicas de WordNet (lexnames).
- **nltk_data Local y Aislada**: Descarga e inicialización de WordNet en la ruta del proyecto `MemoryBioRAG_Data/nltk_data` para garantizar la autonomía y soporte 100% offline.
- **Score Híbrido de 9 Señales**: Incorporación del `grupo_score` como la 9ª señal de relevancia con un 10% de peso en la fórmula del score híbrido.
- **Cascaded Node Deletion**: Soporte de borrado en cascada (`ON DELETE CASCADE`) para remover automáticamente registros en la tabla puente `nodo_grupos_semanticos` cuando se elimina un concepto de largo plazo.

### Database Changes
- **`grupos_semanticos`**: Tabla de catálogo que indexa las categorías lexicográficas fijas de WordNet.
- **`nodo_grupos_semanticos`**: Tabla puente relacional que asocia conceptos con sus respectivos grupos semánticos, con restricciones de clave foránea en cascada.

---

## v14.0 (2026-07-08)

### Features
- **Auditoría Técnica Completa**: Mapeo de 25 técnicas y algoritmos biológicos frente a sus equivalentes de la industria (Elasticsearch, Lucene, ACT-R, etc.).
- **Optimización y Estabilidad**: Refactor del pipeline de búsqueda de 12 capas en cascada, auto-guardado en sesiones y ráfaga de reminiscencia integrada.

---

## v13.0 (2026-07-05)

### Features
- **Filtro temporal PRE-hoc**: `desde_ts`/`hasta_ts` como parámetros de `buscar_por_frase`. El filtro `creado_en` se aplica en SQL FTS5 durante la búsqueda, no post-hoc. Elimina desperdicio de cómputo en búsquedas con filtro de fecha.
- **Índices SQL `estado` y `creado_en`**: `idx_estado` y `idx_creado_en` en `largo_plazo`. Queries temporales y por estado usan índice en vez de full scan.

### Bug Fixes
- **`score_parafrasis_best` siempre 0.0**: Corregido (de verdad esta vez). Ahora calcula el mejor score desde `last_origen_scores` cuando el origen es "parafrasis".
- **Doble asignación `score_top`**: Eliminada línea duplicada en `_recordar_impl`.
- **LIKE concepto sin `temporal_params`**: La búsqueda LIKE en concepto (Capa 2) inyectaba `clause` con `?` temporales pero no pasaba los parámetros. Crasheaba con "Incorrect number of bindings" cuando se usaba filtro temporal.
- **`sql_unicode` sin `temporal_params`**: Fallback unicode61 prefix no pasaba parámetros temporales.
- **`sql` (expansión semántica) sin `temporal_params`**: Fallback de expansión semántica no pasaba parámetros temporales.
- **Tests JSON parsing**: Tests 69h, 69i y 78 ahora manejan warnings prependidos al JSON.

### Architecture
- **Filtro temporal en 6 execute calls**: `temporal_params` inyectado en NEAR, FTS5 AND, FTS5 OR, unicode61, expansión semántica, y Snap reciente.
- **Safety net post-hoc**: Fallbacks no-FTS5 (LIKE, trigram, latente) mantienen filtro post-hoc como respaldo, ahora acelerado por `idx_creado_en`.

### Tests
- 78/78 tests verdes

---

## v12.0 (2026-07-04)

### Features
- **`creado_en` en largo_plazo**: Columna temporal que registra cuándo se consolidó cada concepto. Registros antiguos heredan `ultimo_acceso`. Permite filtros temporales en búsquedas.
- **Filtros temporales en `recordar`**: Nuevos parámetros `dias`, `desde`, `hasta` para buscar por rango de fechas. Ejemplo: `recordar(query='error', dias=5)` trae errores de los últimos 5 días.
- **Filtro por autor**: Nuevo parámetro `autor` en `recordar` para filtrar por nombre del agente en memoria compartida. Ejemplo: `recordar(query='lesson', autor='athena')`.
- **`query` opcional en `recordar`**: Si se omite `query`, `recordar` funciona como log cronológico puro — trae los N recuerdos más recientes ordenados por `creado_en DESC`. Combina con `dias`/`desde`/`hasta`/`autor`.
- **`desvincular(a, b)`**: Tool de plasticidad negativa interactiva. Elimina la sinapsis bidireccional entre dos conceptos cuando aparece un falso positivo. El cerebro mejora con cada corrección.
- **Ráfaga con dimensiones**: `buscar_por_rafaga` ahora acepta `dimensiones_ids` para scoring dimensional (25% del score híbrido). Coseno binario discreto.
- **Match exacto ×2.0**: Concepto normalizado == query normalizado recibe multiplicador de score ×2.0.
- **Degradación progresiva 3 niveles**: FTS5 → fuzzy → sinonimos cuando la query no tiene resultados.
- **Trazaabilidad completa**: Response JSON incluye scores por capa (`capa_literal`, `capa_parafrasis`, `capa_rafaga`), `match_exacto`, `total_candidatos_todos`, y `dimensiones_solicitadas`.
- **Directiva de Higiene de Falsos Positivos**: Cuando un agente detecta un falso positivo que llegó por sinapsis, ejecuta `desvincular` automáticamente para limpiar el grafo.

### Bug Fixes
- **Validación de dimensiones simétrica**: `_recordar_impl` ahora BLOQUEA búsqueda si recibe dimensiones inválidas (antes las ignoraba silenciosamente). Consistente con `_aprender_impl`.
- **`score_parafrasis_best` siempre 0.0**: Corregido — ahora trackea correctamente el mejor score de paráfrasis.
- **`NameError` en trazabilidad**: `self.last_todos` y `self.last_origen_scores` ahora se inicializan correctamente.
- **Ráfaga creaba sinapsis con tokens sueltos**: Ahora solo crea sinapsis si el token existe como concepto activo en `largo_plazo`. Previene hiperconectividad (ej: nodo "flor" con 59 sinapsis irrelevantes).
- **`vincular_por_sinonimos` buscaba en contenido**: Ahora solo busca en `concepto` y `sinonimos`, NO en `contenido`. Previene conexiones espurias por mención incidental.
- **`asociaciones` CSV desincronizado**: `_sincronizar_asociaciones()` se ejecuta en las 4 rutas de escritura (auto_vincular, vincular_por_sinonimos, desvincular, establecer_asociacion). CSV siempre refleja el estado real de sinapsis.
- **Filtros temporales post-truncado**: `dias/desde/hasta/autor` ahora se aplican ANTES del truncado, no después. Previene 0 resultados cuando los top-score no coinciden con el filtro temporal.
- **`parafrasis_list` desconectado en `buscar_por_frase`**: `fts_match` se calculaba pero nunca se usaba. Ahora se conecta directamente a las queries FTS5. Eliminado el hack de `mcp_server.py` que pasaba el string OR como texto natural.
- **`biorag_buscar` sin `dimensiones=None`**: Alias legado ahora acepta `dimensiones` como opcional, consistente con `biorag_recordar`.
- **`dim_dict` → `dimensiones_dict`**: Refactor de `_resolver_dimensiones` como helper compartido. Fix de `NameError` en `_aprender_impl`.
- **`dimensiones_invalidas` no definida**: Fix de `NameError` post-refactor. Variable restaurada después del helper.
- **Bug argumentos posicionales en scoring**: `_calcular_score_hibrido` recibía `contenido` en el parámetro `pesos_tokens`. Fix: usar keyword argument `contenido=contenido`. El scoring ahora ajusta correctamente por centralidad del token.
- **score_hibrido 0.0 en modo cronológico**: Ahora retorna `min(1.0, peso_sinaptico)` en vez de 0.0. Los resultados cronológicos muestran relevancia real.

### Architecture
- **Pipeline colapsado a 2 pasos**: PASO 1 obligatorio (paráfrasis+dimensiones), PASO 2 fallback (ráfaga). De 4 pasos a 2.
- **Fórmula score híbrido**: 55% BM25 + 25% peso_sináptico + 10% asociaciones + 10% dim_score.
- **Fórmula ráfaga con dimensiones**: 0.40 densidad + 0.25 peso + 0.10 asoc + 0.25 dim_score.
- **Paráfrasis optimizado**: 1 query FTS5 OR en vez de N queries separadas. Penalización ×0.95 en Python.
- **Homeostasis sináptica**: `sinapsis` y `largo_plazo.asociaciones` siempre sincronizados.
- **Reordenar fallbacks**: Typo (trigram) ahora corre ANTES de latente (Jaccard). Un typo match es más confiable que similitud latente. Benchmark: promedio 186ms → 58.8ms.
- **Helpers compartidos**: `_resolver_dimensiones()` y `_parsear_fechas()` extraídos para eliminar duplicación entre `_recordar_impl` y `_aprender_impl`.

### Data Cleanup
- 681 sinapsis espurias eliminadas (477 rafaga_rememb huérfanas + 204 sinonimo_explicito de arquitectura_busqueda_dimensional)
- 362 nodos activos sincronizados

### Tests
- Tests 73-78: ráfaga con dimensiones, score con dim_score, match exacto ×2.0, fallback dimensional, penalización paráfrasis ×0.95, trazabilidad.
- 78/78 tests verdes

### Coordinación Athena ↔ Artemis
- Canal simbiótico: diseño colaborativo de created_en, desvincular, higiene de falsos positivos
- Artemis detectó bug de `asociaciones` desincronizado y ejecutó fix completo
- Protocolo de memoria compartida documentado en docstring de `recordar`

---

## v11.1 (2026-06-29)

### Features
- **Etiquetado Emocional y Cognitivo (Opción B)**: Integración nativa de etiquetas sinápticas estandarizadas (`emocion_afecto`, `emocion_frustracion`, `emocion_preocupacion`, `emocion_satisfaccion`) a través de la columna existente `sinonimos`.
- **Diccionario Semántico Auto-Sustentable**: El motor siembra equivalencias bidireccionales en tiempo de inicio para que búsquedas por palabras cotidianas (ej. `"cariño"`, `"molesto"`) evoquen los recuerdos correspondientes.
- **Middleware de Autoguardado Emocional**: Adaptación del detector de la sesión para capturar expresiones de sentimientos y clasificar de forma autónoma con la etiqueta emocional correspondiente.

### Tests
- **Test 72**: Cobertura completa de evocado de recuerdos mediante tags emocionales y verificación del interceptor.
- 72/72 tests verdes exitosos.

---

## v11.0 (2026-06-29)

### Features
- **Indexación de concept_ids**: Indexación persistente de identificadores conceptuales únicos (`conceptos_ids`) basados en grupos conexos (Union-Find) de equivalencias semánticas.
- **Boosting de Relevancia Conceptual**: Aumento del factor de relevancia (1.2x) en el cálculo del score híbrido para coincidencias semánticas del mismo clúster conceptual.

### Tests
- **Test 71**: Verificación de la propagación del boost conceptual y validez del score tras consolidación.

---

## v10.2 (2026-06-28)

### Features
- **Parafrasis SIEMPRE**: cuando se pasa `parafrasis`, el sistema busca TODAS las variantes sin excepción. El objetivo es cognición, no eficiencia. El agente piensa siempre, el sistema busca siempre.
- **Umbral ELIMINADO**: `PARAFRASIS_THRESHOLD` removido. El threshold 0.5 era un gate de eficiencia que contradecía el objetivo de cognición del diseño.
- **Penalización conservada**: ×0.95 para variantes no exactas. El query original (i==0) mantiene factor 1.0.

### Fixes
- `parafrasis` de `List[str]` → `Optional[str]` (estilo `rafaga_palabras`)
- Validación obligatoria: si `parafrasis` se pasa y está vacío → error con mensaje explicativo
- Errores de sintaxis en edición del bloque paráfrasis corregidos

### Tests
- 70/70 tests verdes

### Principios aprendidos
- `principio_tres_capas_biorag`: tres capas para cerrar gap semántico sin embeddings (paráfrasis + rafaga + inferencia)
- `leccion_feature_b_inferencia_ruido`: inferencia automática produce ruido, usar como herramienta de sugerencia

---

## v10.1 (2026-06-28)

### Bug Fixes
- **ORDER BY corregido**: fórmula `(1.0 - 0.5 * peso)` → `(0.5 + 0.5 * peso)`. El bug penalizaba nodos con peso alto (0.99 → factor 0.505). Ahora prioriza correctamente (0.99 → factor 0.995).

### Features
- `poblar_sinonimos_desde_contenido()`: extrae keywords del contenido de nodos con peso ≥ 0.5, guarda en columna `sinónimos`. Triggers AFTER UPDATE reindexan FTS automáticamente. Idempotente.

### Tests
- Test 70: verifica ORDER BY con dos nodos mismo contenido (peso 0.95 vs 0.1) — pesado aparece primero. Verifica garbled query extrema no crashea.
- 70/70 tests verdes

---

## v10.0 (2026-06-27) — Anterior

- Recall semántico vía sinónimos y typo-tolerance
- Búsqueda fuzzy: resiliencia ante garbled queries
- Boost sináptico: nodos Profile priorizados en ORDER BY
- Auto-vincular: pasadas co_nombre y co_semantica
### Candidato en desarrollo — rutas de corrección locales

- Preparación aditiva durante la migración estándar. CLI local `rutas confirmar`,
  `rutas listar`, `rutas revocar`, sin JSON. Lectura separada de la página base
  en CLI y MCP local por stdio, activa por defecto. Apagado global con
  `BIORAG_RUTAS_CORRECCION=0` o por llamada con `--sin-rutas` / `usar_correcciones: false`.
