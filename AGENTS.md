# NORMA MÁXIMA, INVARIANTE Y BLOQUEANTE DEL PROYECTO

## Estabilidad de resultados frente al crecimiento del corpus

> **Esta norma es la puerta de decisión obligatoria de mayor prioridad del proyecto.** Ninguna decisión de diseño, algoritmo, cambio de datos, optimización, evaluación o publicación puede aprobarse ni darse por validada sin definir y verificar cómo preserva esta invariancia.

Para cada algoritmo se debe especificar el tamaño del corpus `N`, la consulta y configuración relevantes, y qué datos nuevos son irrelevantes para el caso evaluado. Si `D` es el corpus, `q` la consulta e `I` contiene solo información irrelevante para `q`, el resultado debe permanecer igual —o dentro de una tolerancia numérica definida **antes** de medir— al crecer el corpus:

`F(D, q) = F(D ∪ I, q)`

La comparación debe mantener constantes la versión, los parámetros y la semilla aleatoria, cuando exista. Antes de aceptar un algoritmo o cambio, se probará con un corpus de referencia y otro ampliado con datos irrelevantes; cualquier diferencia no prevista bloquea la decisión hasta que se explique, corrija o se documente y autorice explícitamente el alcance aplicable. No se puede relajar el criterio después de ver los resultados.

Esta invariancia no exige respuestas idénticas cuando el corpus incorpora información **pertinente**: en ese caso el resultado puede y, si la evidencia lo justifica, debe cambiar. La exigencia es que el tamaño por sí solo, el orden de almacenamiento u otros cambios declarados irrelevantes no alteren la salida. La reproducibilidad para entradas y condiciones idénticas también es obligatoria.

El costo computacional es un requisito separado: cada algoritmo debe declarar y medir su objetivo de complejidad respecto a `N`. `O(1)` describe costo, no invariancia ni corrección, y no se prometerá si la tarea no lo permite. Si no se puede definir o verificar el contrato de invariancia y sus pruebas, la decisión queda **BLOQUEADA**: no implementar, aprobar, integrar, publicar ni afirmar validación hasta resolverlo o recibir autorización explícita para una excepción de alcance.

## Regla obligatoria contra la sobreingeniería

No incorporar una tecnología, módulo, índice, pipeline o dependencia por novedad,
analogía biológica o paridad con un artículo. Antes de implementarlo, registrar el
fallo reproducible del usuario, el mecanismo existente que se probó, la alternativa
mínima (incluido no hacer nada), el beneficio medible, presupuesto de CPU/latencia
/almacenamiento, controles y regla de parada. Si falta evidencia del hueco, la
propuesta queda en diagnóstico; si lo existente lo resuelve, reutilizarlo.

Trabajar como investigador e inventor: formular hipótesis falsables, aislar un
cambio a la vez, preservar la línea base, documentar también los resultados nulos
y las alternativas descartadas. Inventar una pieza propia solo cuando su ventaja
se pueda contrastar frente a la solución más simple. No añadir embeddings
neuronales preentrenados, GPU o llamadas externas al motor local para copiar un
mecanismo ajeno. No comprometer privacidad, invariancia ni trazabilidad para ganar
una métrica agregada.

## Protocolo de ingeniería e investigación científica — ADN del repositorio

MemoryBioRAG investiga memoria asociativa inspirada en la biología, local en CPU
y sin depender de embeddings neuronales preentrenados. La inspiración orienta
hipótesis; no es evidencia de equivalencia con un cerebro. **Aquí se viene a
inventar con ambición de mejorar el sistema, no a agregar complejidad.** No te
conformes con lo que dicta el manual: si lo existente no resuelve un problema
verificado, explora otra vía y diseña la pieza mínima que haga falta. Si una
regla más simple resuelve mejor el problema, eso también es inventar.

### Visión: aprender relaciones, no solo encontrar textos parecidos

Construir una memoria asociativa que aprenda del uso y de las regularidades
del corpus qué recuerdos se relacionan, en qué contexto y por qué pistas se
puede volver a ellos. El motor debe poder aprender y proponer asociaciones sin
pedir confirmación para cada enlace. El agente interpreta las pistas; una
confirmación explícita puede reforzar o autorizar un aprendizaje específico,
pero no sustituye el aprendizaje asociativo ni convierte una pista en evidencia.

Explorar esta vía con señales locales: puentes y *concept hubs*, dimensiones,
sinónimos, sustantivos clave, rareza, coocurrencia y grafo sináptico. **El veto es
a depender de modelos neuronales preentrenados de embeddings y de una base
vectorial como fundamento de la recuperación, no a los vectores matemáticos.**
PPMI+SVD y SDM son representaciones locales compatibles con esta visión.
Empezar por la regla interpretable más simple; usar una neurona especializada
solo donde se demuestre que la regla no basta. La meta es recuperar por pistas
nuevas sin confundir cercanía con pertinencia ni sacrificar lo que ya funciona.

### Conductas obligatorias

1. **Partir de primeros principios.** Descomponer el problema en datos, señales,
   estructura, invariantes y costo. Probar la pieza existente y el arreglo más
   pequeño. Si se verifica un cuello de botella sin solución suficiente,
   diseñar la pieza mínima con matemáticas interpretables, señales locales y
   comportamiento reproducible. La literatura es punto de partida, no techo.
2. **Investigar las anomalías.** No descartar ni maquillar falsos positivos,
   pérdidas de recuperación o casos atípicos. Registrar primero lo que contradice
   la hipótesis, intentar reproducirlo y contrastar explicaciones alternativas.
   No toda anomalía revela una señal aprovechable: distinguir defecto, límite
   del instrumento y variabilidad antes de proponer cambios.
   Registra qué esperabas y qué observaste; prueba qué explicación queda en
   pie y cierra la vía si no aporta evidencia nueva.
3. **Separar evidencia de hipótesis.** En análisis técnicos, distinguir
   **hechos verificados**, **hipótesis de diseño** y **validación requerida**.
   «No evaluable» es un resultado legítimo: indicar qué evidencia falta y la
   comprobación mínima que permitiría decidir, sin inventar resultados ni
   prometer que todo límite es superable.
4. **Mantener simplicidad y eficiencia en CPU.** Aplicar la regla contra la
   sobreingeniería: justificar cada pieza frente a reutilizar, simplificar o no
   cambiar nada. Medir costo y regresiones además de la mejora buscada.
5. **Mejorar con un siguiente paso medible.** Si se detecta una fricción real,
   proponer una prueba, simplificación o cambio acotado. Una prueba que evita
   construir lo innecesario también es un avance.

### Protocolo para fallas e ideas de evolución

1. **Diagnóstico:** qué ocurre, dónde está la evidencia y qué no se sabe.
2. **Cuello de botella:** qué falta o qué estado, regla o costo limita la solución.
3. **Diseño mínimo:** qué conservar, reutilizar o cambiar, con alternativas y
   alcance explícitos. Investigar o proponer no autoriza implementar ni desplegar.
4. **Verificación:** fijar control, métricas, invariantes, presupuesto y parada
   antes de medir. Documentar resultados positivos, negativos y no evaluables,
   descartes y desviaciones en el lugar correspondiente del repositorio.

Este protocolo complementa el manual técnico y no relaja la norma máxima de
invariancia, las puertas de publicación ni los límites de privacidad.

### Arranque con contexto cero

Antes de proponer arquitectura o editar código, leer [CONSTITUTION.md](CONSTITUTION.md)
(principios y límites) y el resumen vigente de [README.md](README.md) (mapa del
sistema). Para saber si una idea ya se probó, consultar [EXPERIMENTS.md](EXPERIMENTS.md),
[CHANGELOG.md](CHANGELOG.md) y, para memoria asociativa, la
[bitácora de decisiones](docs/BITACORA_DECISIONES_MEMORIA.md). Seguir los enlaces
al protocolo y al ejecutor relevantes: buscar también intentos fallidos y
alternativas descartadas antes de abrir otro experimento.

### Regla obligatoria: no romper lo que ya funciona

Antes de editar, revisar el estado de Git y rastrear quién usa lo que se va a
tocar: llamadores, contratos, valores por defecto y otros flujos afectados.
Fijar qué debe permanecer intacto y cómo verificarlo. Aplicar el cambio mínimo,
sin pisar cambios ajenos ni reescribir piezas vecinas para resolver la tarea.
Antes de darlo por terminado, revisar el diff y probar **tanto la mejora como
los flujos existentes que comparten el código**. Si una comprobación relevante
no se puede ejecutar, indicar qué queda sin verificar; no darla por aprobada.

### Ubicación de experimentos y documentación

- El código canónico de un experimento del repositorio vive en
  `scripts/experimentos/`; su protocolo, decisiones, fallos y cierre viven en
  `docs/`. Enlazar el ejecutor desde el protocolo con rutas relativas al repo.
- Mantener **una sola fuente canónica** por ejecutor o documento. Si hace falta
  una copia para descarga, derivarla de esa fuente; no mantener dos versiones
  a mano. No mover ni sustituir artefactos congelados de una corrida activa.
- Versionar solo código y documentación aptos para publicación, y resultados
  agregados autorizados. Bases, consultas privadas, manifiestos de casos,
  credenciales y logs privados quedan fuera del repositorio.

---

# BioRAG — Definitive Agent Field Manual & Master Operating Instructions

> **To any agent reading this**: You are stepping into **MemoryBioRAG**, a bio-inspired, mathematically pure associative memory engine. It is engineered to surpass traditional vector RAG *without* pre-trained deep neural embeddings, *without* external API calls, *without* GPUs, and running 100% locally on CPU via graph theory, linear algebra, and hyperdimensional computing.
>
> Read this document completely before touching any code. It is designed so that you can achieve 100% operational mastery from your very first step.

## Regla obligatoria: identidad DEV y cabecera de README

- `dennysjmarquez/MemoryBioRAG` es el repositorio principal de desarrollo (DEV); no debe presentarse como el canal de distribución estable.
- En el `README.md` raíz, mantener inmediatamente después del título la versión de trabajo vigente y un resumen breve y preciso de sus características. Ese bloque debe permanecer por encima de benchmarks, resultados históricos y detalles de versiones anteriores; actualizarlo cuando cambie la versión o el alcance real del código.
- Mantener visible, junto a la introducción, un aviso profesional en español que identifique este repositorio como DEV y enlace al repositorio estable canónico: `https://github.com/dennysjmarquez/MemoryBioRAG-Stable`.
- Al actualizar versiones, distinguir claramente la versión de desarrollo de versiones estables publicadas. Actualizar las referencias que describan el estado actual, pero conservar los resultados históricos con la versión, corpus, entorno y fecha realmente medidos. Nunca trasladar métricas antiguas a la versión actual ni dar a entender que una candidata local ya fue publicada.
- Para publicar en `MemoryBioRAG-Stable`, seguir el procedimiento del README raíz. Se permite preparar y auditar artefactos locales; ningún agente puede hacer push, crear tags, crear un GitHub Release ni subir a PyPI sin autorización explícita del dueño del proyecto.

---

## Antes de modificar código: refresco de contexto e impacto

La conversación no sustituye al código fuente. Antes de cada tarea, releer completos
los módulos afectados y rastrear imports, llamadas, contratos MCP/CLI y datos
persistidos que dependen de ellos. Revisar consumidores y pruebas antes de retirar
una API. No es necesario volcar todo core indiscriminadamente: seguir las rutas
directas y transitivas relevantes y registrar qué se verificó y qué queda pendiente.
Conservar trabajo ajeno y no sustituir código vigente basándose solo en HEAD.

## Contrato obligatorio de instalación y actualización

**Entrada única de preparación:** `core/lifecycle.py`. El instalador y el actualizador
llaman `python -m core.lifecycle` con el Python de la instalación. No duplicar SQL,
preparación de archivos ni activación de componentes dentro de CLI/MCP/updater.

### Flujo que debe respetar cualquier agente

1. Un aviso de nueva versión se comunica al usuario; no autoriza ejecutar código.
2. La invocación directa del usuario `biorag update` autoriza aplicar (no hace falta
   `--yes`); `--dry-run` es la vista previa optativa. MCP solo planifica y pide permiso
   explícito antes de ejecutar el comando en un proceso separado. DEV sigue el upstream
   instalado; STABLE requiere política/tag aprobados.
3. Usar el mismo entorno Python y checkout instalado. El updater detiene únicamente
   el daemon BioRAG registrado por su propio PID y verificado; no mata ni inspecciona
   indiscriminadamente otros procesos. El host MCP externo no se reemplaza; se le pide
   reconectar después de aplicar.
4. `biorag update` / `python -m core.updater`: verificar limpieza y destino, crear y
   probar un backup SQLite antes de cambios, avanzar Git solo fast-forward, instalar
   dependencias y ejecutar lifecycle en **proceso nuevo**.
5. El updater exige proceso satisfactorio **y reporte JSON de preparación status=ok**,
   además de verificación de DB e ID exacto. Solo tras el éxito verificado elimina el
   backup temporal de esa actualización. La preparación no activa servicios.
6. Ante fallo, intenta restaurar automáticamente commit, dependencias y DB. La
   comparación de dependencias verifica nombres/versiones, no cada byte del entorno;
   nunca prometer rollback “como si nada”. Si las comprobaciones disponibles pasan,
   registra `rolled_back` y conserva el backup. Si no, registra `recovery_required`,
   mantiene la barrera y backup; no reiniciar BioRAG y pedir soporte.

### Política compartida de respaldo y retención

- Usar `core/database_backup.py`, no duplicar la creación del snapshot SQLite.
- Verificar backup e integridad de destino; en actualizaciones, eliminar el snapshot
  temporal tras el éxito final verificado y conservarlo cuando haya un fallo/rollback.
  Para otras operaciones continúa la retención normal de backups exitosos.
- Ensayar restauración en temporal y registrar SHA256 antes de cambiar código.
  Integridad estructural no prueba conservación semántica.
- Un handoff validado permite que lifecycle use el backup del updater sin duplicarlo;
  solo la operación dueña determina el éxito final y la limpieza correspondiente.
- Preservar fallidos/pendientes y archivos con metadata desconocida; nunca borrar el
  último recurso de recuperación por pasar quick_check. No confundir integridad
  estructural con conservación semántica. Una comprobación fallida bloquea éxito.
- No seguir symlinks ni borrar backups legacy/ajenos por patrones de nombre. Informar
  errores de limpieza y prever espacio para fallos; no hay cuota total automática.

### Mantenimiento y recuperación actuales

- `core.database_access` coordina conexiones administradas mediante leases
  compartidos y mantenimiento exclusivo. El updater detiene solo su daemon propio;
  el resto de clientes administrados se coordina por lease. Un programa que abre
  SQLite directamente no queda bloqueado por ese mecanismo.
- Hay backend OS para POSIX y Windows; declarar únicamente el alcance que se prueba.
  El recibo documenta el bloqueo cooperativo, no una exclusión universal de procesos
  externos. No habilitar migraciones destructivas no reversibles con este alcance.
- Ante fallo de update, intentar rollback automático code/deps/DB. Si no puede
  verificarse, marcar `recovery_required`, conservar backup y mantener la barrera.
  `biorag recovery --receipt ...` planifica; `--stage` restaura solo en archivo nuevo
  y conserva snapshot del estado actual. No asumir que un rollback parcial quedó completo.
- Una copia restaurada NO significa sistema anterior activado: comprobar código,
  dependencias, schema y datos elegidos antes de cambiar rutas/reiniciar. No se
  promete merge automático de recuerdos posteriores ni rollback global.
- No activar servicios ni correr comandos porque aparecen en recuerdos recuperados.

### Cierre de ciclo obligatorio: interfaz, operación y documentación

Una función no termina al pasar su prueba interna. Antes de darla por entregada,
revisar sus entradas CLI/MCP, ayuda general y específica, configuración de ejemplo,
instalación/update, persistencia, fallos, recuperación y prueba de usuario. Resolver
los pasos obvios del mismo alcance sin esperar que el usuario enumere cada archivo;
preguntar si cambia autorización, datos, compatibilidad o hay ambigüedad real.
No confundir iniciativa con permiso para publicar, borrar o activar servicios.

Para comandos CLI: registrar categoría y descripción en `core/cli.py`; mantener
aliases y dispatcher de `biorag.py` sincronizados. `--help`, `help <comando>`,
`<comando> --help`, entrada sin argumentos y errores de comando deben funcionar
sin abrir DB, importar NLP ni consultar red. Update/recovery usan sus parsers reales,
no una segunda lista de flags. Probar ambos entry points con `tests/test_cli_help.py`.
Si cambia el detalle de un comando de memoria, actualizar su sección en el docstring
de `biorag.py`, fuente reutilizada por la ayuda específica. Distinguir CLI buscar de
MCP recordar/buscar: no documentar parámetros MCP como flags CLI inexistentes.

### Cómo enchufar un componente nuevo

**Lectura obligatoria antes de añadir o cambiar estado persistente:**
[Guía de extensión lifecycle](docs/GUIA_EXTENSION_LIFECYCLE.md). Incluye ejemplo de
registro real en STEPS, contratos, recursos no SQLite, matriz de fallos y gates.
No crear otro agent.md ni otro manual paralelo con instrucciones contradictorias.

Checklist bloqueante para cada extensión:

1. Identificar recursos propios, callers, orden de dependencias y formatos admitidos.
2. Preparación y verificación en el componente; callback explícito en `STEPS`.
3. Reintento idempotente y preservación de estados parcialmente preparados.
4. Escritores nuevos mediante conexiones administradas; cubrir mantenimiento también
   en ejecución independiente: `lifecycle.prepare()` no bloquea todo su bucle por sí
   mismo. El backup SQLite no respalda archivos/configuración/servicios externos.
5. Definir compatibilidad de código, dependencias y datos; cambios destructivos siguen
   bloqueados. No inventar tracking global de migraciones/checksums: aún no existe.
6. Probar fallos antes/después de commit y recuperación con recuerdos posteriores;
   comprobar que el presente permanece utilizable, no solo que existe un backup.
7. Probar instalación, repetición y update, y distinguir pruebas simuladas de E2E real.
8. Documentar límites, costo y autorización de activación. Un caso nuevo sin plan de
   preservación/verificación bloquea la activación afectada, no se resuelve improvisando.

- Implementar preparación/verificación en el módulo propietario del componente.
- Registrar un `Step` de nombre único en `STEPS`, ordenado después de sus requisitos.
  Recibe `PreparationContext` (DB, raíz instalada, política de servicios).
- Debe ser idempotente, preservar datos/configuración del usuario y verificar sus
  invariantes antes de retornar `status=ok`. No basarse solo en «el archivo existe».
- Propagar errores: el runner informa `failed_step` y los pasos completados, y no
  ejecuta los siguientes. No usar catch-all para convertir un fallo en warning+éxito.
- No arrancar un demonio porque llegó su archivo: respetar configuración, autorización
  y supervisión. `allow_service_start` es false; aún no hay gestor de servicios universal.
- Registrar el esquema en su módulo de migraciones, no en el camino de recuperación.
  El arranque del core también debe asegurar migraciones aditivas para DBs existentes.
  Flags 0 desactivan funcionalidades, no destruyen ni impiden preparar el esquema.
- Probar nuevo/existente, repetición, crecimiento irrelevante para el contrato afectado,
  fallos parciales y recuperación. Definir costo: un backup es proporcional a datos;
  no prometer O(1) ni independencia del volumen para respaldar/copiar la DB.
- Actualizar `docs/ACTUALIZACIONES_Y_CICLO_DE_VIDA.md` y documentación de la tool si cambia
  la interfaz. No atribuir pruebas históricas a código nuevo sin volver a ejecutarlas.

#### Patrón canónico para tablas SQLite nuevas (cero ruedas nuevas)

No reinventar un sistema de migración por módulo ni tocar `core/updater.py`:

1. **`core/updater.py` y `core/lifecycle.py` (`STEPS`) ya orquestan el ciclo completo**
   (`backup -> fast-forward -> pip -> python -m core.lifecycle -> inspect_database`).
   No añadir lógica específica por tabla dentro del actualizador.
2. **Seguir el patrón único de `core/contextual/schema.py` (`ensure_*_schema(conn)`):**
   - Declarar `DDL` y `COLUMNS` en el módulo propietario del esquema.
   - Usar `SAVEPOINT` (sin `executescript`, respetando transacciones externas o abriendo
     `BEGIN IMMEDIATE` si no hay transacción activa).
   - Verificar columnas existentes y fallar visiblemente ante esquema incompatible
     (nunca borrar ni reconstruir silenciosamente una tabla con datos).
   - Funcionar de forma idempotente incluso con todos los flags en `0`, y **nunca**
     crearse ni migrarse desde lectores (`buscar`, `recordar`, `confirmar_ruta`).
3. **Una sola fuente entre arranque, migración y `expected_core_schema()`:**
   - Invocar la preparación aditiva tanto desde `core/memory/schema.py`
     (`_crear_estructura_cerebral` y `_crear_tablas_nuevas_si_faltan`) como desde
     `core/migrate.py`.
   - `core/schema_status.py:expected_core_schema()` abre `SQLiteMemoryBioRAG(":memory:")`
     para derivar automáticamente las tablas/índices/triggers esperados. Si un esquema
     solo se llama en `core/migrate.py` y falta en `core/memory/schema.py` (brecha
     detectada en `correction_routes_*` y `cortical_generation_v1`), `expected_core_schema()`
     no lo cubre y obliga a parches paralelos incompletos.
   - Toda tabla nueva debe comprobarse con `expected_core_schema()` además de las suites
     de migración y lifecycle.
4. **Un Step fallido nunca puede parecer éxito.** `prepare()` lanza `PreparationError`
   con `failed_step` y los pasos completados; `core/lifecycle.py:main()` imprime JSON
   `status=failed` y sale con código 1. El instalador (`install.py`) valida **solo el
   exit code**; el actualizador (`core/updater.py`) exige además JSON `status=ok`,
   `update_id` exacto y `database_status=ready`. Un componente que reportara fallo en
   JSON con exit 0 pasaría el instalador: cualquier fallo = exit 1, sin excepción.
5. **Dos rollbacks distintos, no confundirlos.** El `SAVEPOINT` del componente deshace
   **solo su propia transacción** (esquema incompatible → cero cambios, datos
   intactos). La restauración completa (git + pip + archivo de DB) existe **solo** en
   `core/updater.py:rollback_update()`: `python -m core.lifecycle` directo, sin
   actualizador, sale con exit 1 pero no restaura por sí solo (salvo dentro de
   `core/migrate.py:_migrate`, dueño de su propio backup). Si el fallo ocurre en un
   Step posterior a `database-schema`, se reintenta de forma idempotente: no deshacer
   borrando tablas.
6. **`STEPS` no es la única entrada de preparación.** `python -m core.migrate` y el
   arranque del core (`core/memory/schema.py`) no ejecutan `STEPS`; un componente
   preparado solo desde un Step queda sin preparar en esas rutas. Por eso el punto 3
   exige invocar el mismo `ensure_*_schema` desde ambos caminos.

**Límites actuales:** backend de aplicación para checkouts Git. Wheels/ZIP sin Git y
instalaciones gestionadas requieren su gestor y lifecycle posterior; no inventar
URLs de paquetes ni convertirlas a Git. No hay rollback global atómico entre Git,
pip y SQLite. No afirmar actualización estable de extremo a extremo sin verificar
la correspondencia entre política, tag, repo/canal de distribución e instalación.
El lock coordina actualizadores; NO detecta por sí solo todo proceso MCP/DB activo.

Guía completa, fuentes investigadas y gates pendientes:
[ACTUALIZACIONES_Y_CICLO_DE_VIDA.md](docs/ACTUALIZACIONES_Y_CICLO_DE_VIDA.md).

---

## 0. The Inventor's Attitude (guiding principle)

> **"Nada es 'imposible', solo 'todavía no medido'. Y si algo falla, busco otro camino, no me rindo."**
> *Nothing is "impossible", only "not yet measured". If something fails, find another way; never give up.*

This is the attitude every agent must bring to this project, above any technique (see `CONSTITUTION.md` §0):
- **Never close an idea with "impossible" or "it can't be done".** State what is missing instead: data, a measurement, or a signal ("needle") that does not exist yet.
- **A failed attempt is reverted, the goal is not.** Zero regressions still rules: a change that lowers any metric is reverted. That closes *that path*, not the objective. Record why it failed and look for another way.
- **Ambition stands on evidence.** Do not argue the goal; prove every step with verifiable output.

---

## 1. System Thesis & Architectural Philosophy

MemoryBioRAG is **not** a wrapper around OpenAI, LangChain, or SentenceTransformers. It models biological neocortical and hippocampal memory dynamics:
- **Heptadic Multi-Signal Retrieval**: Combines exact/fuzzy lexical matching (FTS5 BM25), co-occurrence latent space (PPMI+SVD 100-dim), 13 topological semantic dimensions, hyperdimensional associative memory (SDM 2048-bit), and synaptic graph activation.
- **Epistemic Conformal Certainty (v28.1)**: Uses split conformal prediction (Vovk, 2005) to calibrate a mathematical false-positive (FP) guarantee as a dynamic percentile, not an arbitrary hardcoded threshold.
- **Autonomous Sleep Cycle & DMN**: Background daemons consolidate short-term memories into long-term structures, prune dead synapses, and form associative abstractions during idle periods (La Hormiguita).
- **Universal & Domain-Agnostic**: Designed for anyone (a physician, attorney, researcher, student) who downloads and runs it out-of-the-box without needing to be a software engineer.

---

## 2. Invariants & Operating Methodology (Arcadia Protocol)

These rules are **immutable** and must guide every decision you make:

### Invariant 1: UX-First Universal Design ("Antes de construir, justifica")
Before writing a single line of new code or proposing a feature, you must answer:
1. **Who uses it?** Assume the end-user is *not* a programmer. They will not edit code, tweak JSON files, or configure obscure environment variables. If a feature is "default-OFF" and invisible to a standard user, it provides zero real-world value.
2. **Does another natural path exist?** If the user's natural workflow (e.g. intuitive synonyms when saving a memory) or existing mechanisms solve the issue, **do not build new code**.
3. **Is it worth the technical weight?** All new code is debt.
4. **STRICT PROHIBITION**: **NEVER** hardcode domain vocabularies, dictionaries, or project-internal terms into the engine. The system must remain 100% domain-agnostic.

### Invariant 2: One Change at a Time (Rule 13)
Never test multiple hypotheses or changes simultaneously. Isolate each change, measure Before vs After, and record exact metrics. If any metric regresses: **IMMEDIATE REVERT**.

### Invariant 3: Visible Failures (Rule 12)
Missing data, unindexed tokens, or database discrepancies must fail visibly with clear exceptions and descriptive logs. **Never** return silent defaults (such as `0.0`, empty arrays, or fallback nulls) that can masquerade as valid zero-score results.

### Invariant 4: No Prose Without Concrete Output
Never report assumed, simulated, or expected numbers as verified facts. Every claim of success, improvement, or regression must be proven with verbatim command outputs (diffs, benchmark summaries, pytest runs).

### Invariant 5: Dual Verification Discipline
Verifying a fix against the frozen snapshot is **NOT** enough.
1. **Snapshot** (`snapshots/qa_escape_qcr_20260811.db`): Verifies mathematical regression against historical baselines.
2. **Live DB Copy** (via `sqlite3.backup()`): Verifies real-world resolution against the active, mutating production corpus.
*If a fix passes on the snapshot but fails on the live copy, it is NOT resolved.*

### Invariant 6: Modular, Decoupled, Hexagonal (golden rule — `CONSTITUTION.md` Pilar 9)
Nothing monolithic. Every piece (engine layer, neuron, validator, language adapter) lives in its own module with one clear responsibility and talks to others through a small explicit interface. Coupling is harmful: if one piece breaks, everything coupled to it breaks. Keep the brain's domain logic at the center; DB, MCP, dictionaries, languages and neurons are pluggable **ports and adapters**. Decoupling existing code is its own measured change.

### Invariant 7: Document Why (golden rule — `CONSTITUTION.md` Pilar 10)
Every piece records **what problem it solves, why at that point, and which measurement approved it**. Every removed or disabled piece records **why it was removed**, with evidence. Write so that a non-technical human and any future AI can understand it. If it is not in the repo, it is lost.

### Invariant 8: Every Neuron Has a Floor, a Ceiling and Guardians (`CONSTITUTION.md` Pilar 11)
No neuron enters the engine without a **floor** (the hand formula stays the guaranteed minimum), a **ceiling** (maximum it can move), **guardians** (checks that switch it off when something does not match) and its own **exam**. Empty-DB safe, constant time, it only **adds** on top of the ranking. The engine's first neuron is the model.

---

### Invariant 9: Useful Noise Is Never Killed (golden rule — `CONSTITUTION.md` Pilar 12)
- **Neurons (re-ranking, reasoning) only ORDER.** They never remove, filter or empty the result list.
- No engine or MCP change may strip the related / similar memories that come with the best one, even if a single-query metric goes up. A change that shortens the list must prove, by measurement, that the cue memories are kept.
- A "don't know" never empties the list: the brain says how close it is (`nivel_certeza`, knowledge-gap warning) and still shows the similar memories.
- **Why:** BioRAG is a brain, not a search engine. Agent + brain are one mind: the agent tries to recall, the brain returns similar memories, and those bring cue words for the next search (pattern completion). That "noise" is the thread that leads to the memory. Kill it and the system becomes blind — an ordinary search engine.

### Invariant 10: A Living System: Foster What Emerges (guiding focus — `CONSTITUTION.md` Pilar 13)
- BioRAG is built as an **organism**, not a rule machine: place a piece and let usage, the agent, sleep and time shape the rest. It has already shown behavior nobody dictated: memory **islands** that formed on their own and faded when the graph saturated, memories that fall asleep and wake up when recalled, synapses born from use.
- **Every change must foster such behavior emerging naturally (adaptive, evolutionary) instead of imposing it by hand.** Prefer simple local rules over global hand-written orders. Keep catalogs open but legible. Give every emergent mechanism homeostasis so it survives 10× growth. It must emerge from each DB's own data, starting from an empty DB. Observe and measure before using it, and never delete it just because it isn't understood yet. Emergent signals go to association/cues first; they reach ranking only with measurement and Dennys's OK.
- Mandatory question: *does this let the behavior emerge, or impose it by hand? Does it stay alive when memory grows 10×?* All other invariants still apply.

## 3. The Search Pipeline Anatomy (`core/memory_store.py`)

All retrieval through `buscar_por_frase` flows through three deterministic phases:

```
Query Entrada
    │
    ▼
[FASE 1: Generación de Candidatos]
    ├── 1.1 FTS5 Exacto (concepto + sinonimos)
    ├── 1.2 Escape QCR (si score < 0.60 o pool vacío → relajación OR)
    └── 1.3 Expansión Sináptica BFS (recorre aristas de `sinapsis` hasta N saltos)
    │
    ▼
[FASE 2: Scoring Híbrido Multi-Señal (_calcular_score_hibrido)]
    ├── BM25 / FTS Rank (~0.25)
    ├── PPMI + SVD 100-dim Cosine (~0.15)
    ├── 13 Ejes Semánticos / Jaccard dimensional (~0.14)
    ├── Peso Sináptico Hebbiano (~0.10)
    ├── Concepto & Sinónimos Ratios (~0.16)
    ├── SDM / HDC 2048-bit Overlap
    ├── Hub Matching & Predicados SRL
    └── Reranking Jaccard léxico final
    │
    ▼
[FASE 3: Calibración Conforme & Certeza Epistémica]
    ├── Umbral Conforme Dinámico (Percentil adaptativo según tamaño de corpus)
    └── Clasificación en 3 Niveles:
          • 'evidencia_directa' (Score ≥ umbral)
          • 'relacionado_confianza_media'
          • 'sin_evidencia_directa'
```

---

## 4. Codebase Navigation Map

The core engine is largely centralized in `core/memory_store.py` (~7,500 lines). Do not get lost; use this functional index:

| Component / Function | Line Range (Approx.) | Purpose |
|----------------------|----------------------|---------|
| `SQLiteMemoryBioRAG.__init__` | ~L150 - L450 | Database bootstrap, table schema creation, FTS5 virtual tables, PRAGMAs. |
| `guardar` / `aprender` | ~L1800 - L2150 | Memory ingestion: dimensional encoding, synonym storage, synaptic link triggers. |
| `vincular` / Hebbian updates | ~L2400 - L2700 | Graph edge creation, weight updates, reinforcement via activation. |
| `_calcular_score_hibrido` | ~L3660 - L3760 | The multi-signal scoring equation balancing BM25, PPMI, dimensions, and graph. |
| `nivel_certeza` & Calibración | ~L4200 - L4350 | Conformal prediction percentile, Platt scaling, Neocortex certainty labeling. |
| `buscar_por_frase` | ~L4770 - L5500 | Main retrieval pipeline: candidate generation, BFS graph expansion, ranking. |
| Daemons & Consolidation | ~L6000 - L7499 | Short-term to long-term memory consolidation, episodic cleanup, DMN hooks. |

### Auxiliary Core Modules (`core/`)
- `core/sinapsis.py`: Pure graph data structures, topological distance, triadic closure.
- `core/ppmi_vectorizer.py`: PPMI co-occurrence matrix generation, SVD dimensional reduction (100 dims), retrofitting.
- `core/ppmi_hybrid_search.py`: Fast cosine similarity on local latent space.
- `core/sdm.py`: Sparse Distributed Memory (Kanerva, 1988) with 2048-bit hyperdimensional binary vectors.
- `core/calibracion.py`: `UmbralConforme` and `CalibradorPlatt` statistical guarantees.
- `core/dmn_engine.py` & `core/dmn_reflexion.py`: Default Mode Network background sleep reflection.

---

## 5. Database Schema Reference (SQLite)

### Table: `largo_plazo` (Primary Long-Term Memory)
- `id` (INTEGER PRIMARY KEY)
- `concepto` (TEXT): Canonical identifier/title of the node.
- `contenido` (TEXT): Full memory content / descriptive payload.
- `peso_sinaptico` (REAL): Base Hebbian strength [0.0 - 1.0].
- `estado` (TEXT): `'activo'`, `'dormido'`, `'consolidado'`.
- `asociaciones` (TEXT): Comma-separated list of related concepts.
- `sinonimos` (TEXT): Comma-separated lexical equivalents.
- `dimensiones` (TEXT): Encoded semantic coordinate string (13 axes).
- `creado_en` (INTEGER/REAL): Timestamp.

### Table: `sinapsis` (Connectome Graph Edges)
- `origen` (TEXT): Source node concept.
- `destino` (TEXT): Target node concept. PK `(origen, destino)`; edges are directed (schema: `core/sinapsis.py:31`).
- `peso` (REAL): Synaptic connection strength [0.0 - 1.0].
- `tipo` (TEXT): Birth rule (`co_ocurrencia`, `co_nombre`, `co_semantica`, `pmi_hebbiano`, `sinonimo_explicito`, `manual`, `dmn_synthesized`, …).
- `creado_en`, `ultimo_uso` (REAL): `ultimo_uso` is born NULL and is NOT a reliable usage signal.
- Inferred 2-hop links live in a separate table, `sinapsis_latentes`, rebuilt from scratch on every sleep cycle.
- Full description: `docs/ALGORITMO_NACIMIENTO_SINAPSIS.md`.

### Table: `calibracion_estado` (Conformal Predictor State)
- `id` (INTEGER PRIMARY KEY, always 1)
- `umbral` (REAL): Currently calibrated FP threshold.
- `alpha` (REAL): Target significance level (e.g. 0.05 for 95% confidence).
- `n_nodos_corpus` (INTEGER): Node count at calibration time (triggers re-calibration if drift > 20%).
- `platt_a`, `platt_b` (REAL): Platt scaling calibration coefficients.

---

## 6. Curated Deep-Dive Documentation Index (`docs/`)

The `docs/` folder contains extensive research artifacts. Do not read them all at once to preserve context window. Consult them on demand:

- **For Semantic Dimensions Theory**: `docs/teoria_de_ejes_semanticos.md`
- **For PPMI+SVD Mathematical Formulation**: `docs/LEEME_ppmi_svd.md`
- **For Conformal Calibration Deep-Dive**: `docs/AUDITORIA_CALIBRACION_v28.1.md`
- **For the Lexical Abyss Challenge (EXP-Q)**: `docs/INFORME_ABISMO_LEXICO_EXPQ_v31.3.md` and `docs/analisis_pilares_abismo_lexico.md`
- **How synapses are born, change and die (base algorithm, direct vs latent, verified problems)**: `docs/ALGORITMO_NACIMIENTO_SINAPSIS.md`
- **For Background Daemon & Graph Maintenance**: `docs/plan_hormiguita_mantenimiento_grafo.md`
- **For Master Project Vision & History**: `Building Human-Like Persistent Memory.md` and `docs/PLAN_MAESTRO_BIORAG_UNICO_EN_EL_PLANETA.md`

---

## 7. Execution & Benchmark Commands

Always run these commands from the repository root:

```bash
# 1. Full QA Evaluation Suite (921 frozen cases — Primary Gate):
BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python3 scripts/evaluar_qa.py

# 2. Comprehensive Unit Test Suite:
python3 -m pytest tests/ -v

# 3. Lexical Abyss Challenge (Zero lexical overlap test):
BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python3 scripts/test_abismo_lexico.py

# 4. Safe Live DB Copy for Dual Verification:
python3 -c "import sqlite3; src=sqlite3.connect('MemoryBioRAG_Data/memory_biorag.db'); dst=sqlite3.connect('/tmp/live_copy.db'); src.backup(dst); dst.close(); src.close()"

# 5. MCP Server (Stdio communication):
python3 mcp_server.py

# 6. Background Consolidation Daemon:
python3 graph_maintenance_daemon.py
```

### Official Baseline Target (v31.3 / State B):
- **Global Recall@5**: ≥ 96.03% (Gate threshold: ≥ 97.0%)
- **Global Recall@1**: ≥ 88.76%
- **Global MRR**: ≥ 0.916
- **False Positive Rate**: Target 0.0% on negative controls

---

## 8. Common Pitfalls & How to Avoid Them

| Pitfall | Cause | Remediation |
|---------|-------|-------------|
| **Evaluating against Live DB directly** | Daemons and test scripts write to the DB. | **Always** use `BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db` for official benchmarks. |
| **Solving snapshot without live verification** | Snapshot population (851 active) differs from production. | Run Dual Verification via temporary SQLite backup. |
| **Omitting `parafrasis` in searches** | Single queries lose ~60% recall on complex queries. | Always generate 3–5 diverse paraphrases in MCP search tools. |
| **Hardcoding domain terms** | Temptation to patch a single test case with a lookup dict. | **STRICTLY FORBIDDEN**. Must be resolved via graph topology, PPMI, or universal heuristics. |
| **Modifying scoring weights arbitrarily** | `_calcular_score_hibrido` weights are tightly normalized. | Re-normalize weights so total equals `1.0 - jsd_weight`; verify with complete QA eval. |
| **Committing `.db` files (any except the cortex)** or `.env.local` | Repository hygiene. The live cortex `MemoryBioRAG_Data/memory_biorag.db` is the sole exception. | Check `git status` before finishing any task. |

---

## 9. Onboarding Checklist for Incoming Agents

Before claiming readiness to tackle any new feature or fix:
1. [ ] Confirm you have read this `AGENTS.md` file.
2. [ ] Run `pytest tests/ -v` and confirm all tests pass.
3. [ ] Run `scripts/evaluar_qa.py` against the snapshot and record your baseline metrics.
4. [ ] State clearly the hypothesis and isolated change you intend to make (One change at a time).
5. [ ] Ensure your proposed solution adheres to the **"Antes de construir, justifica"** UX-first rule.
6. [ ] Read Section 10 (Pre-flight Search Protocol) and confirm you understand the mandatory search invariant.

---

## 10. Protocolo Pre-flight Search (Invariante — Spec 004)

> **🔒 REGLA INMUTABLE**: Ningún agente puede llamar `aprender` o `guardar` sin haber realizado una búsqueda previa y pasar `busqueda_previa=True`. Sin excepción. Nunca.

### ¿Por qué existe esta regla?

El corpus de BioRAG crece con cada sesión. Sin una búsqueda previa obligatoria, el sistema acumula:
- **Nodos duplicados**: el mismo concepto guardado 3 veces con nombres ligeramente diferentes.
- **Versiones fragmentadas**: "última versión" repartida en 10 nodos sin conexión entre sí.
- **Grafo huérfano**: conocimiento nuevo que no conecta con lo ya almacenado.

La búsqueda previa es la única manera de que el agente tome una decisión informada: ¿actualizo, vinculo, o creo nuevo?

### Flujo de decisión obligatorio

```
ANTES de guardar/aprender
         │
         ▼
┌─────────────────────────────┐
│  biorag_buscar / recordar   │  ← OBLIGATORIO. Sin esto, no se puede guardar.
│  (con tema o concepto)      │
└────────────┬────────────────┘
             │
             ▼
    ¿Hay resultados top-5?
             │
     ┌───────┴──────────┐
     │ SÍ               │ NO
     ▼                  ▼
¿El top-1 tiene     Crear nodo nuevo
score ≥ 0.80?       (aprender/guardar
     │               + busqueda_previa=True)
 ┌───┴────┐
 │ SÍ    │ NO
 ▼       ▼
¿El    ¿El nodo top-1
nodo   tiene mucho texto
trata  o es muy distinto?
del        │
mismo  ┌───┴────┐
tema?  │ SÍ    │ NO
 │     ▼       ▼
 │  Crear     Actualizar
 │  nuevo +   nodo top-1
 │  vincular  (actualizar
 │  con top-1  + busqueda_previa=True)
 │
 ▼
Actualizar nodo
(actualizar +
busqueda_previa=True)
```

### Tabla de decisión

| Situación | Acción correcta | Tool MCP |
|-----------|----------------|----------|
| No hay resultados relevantes | Crear nodo nuevo | `aprender` / `guardar` con `busqueda_previa=True` |
| Top-1 trata del mismo tema, score ≥ 0.80, contenido corto | Actualizar el nodo existente | `actualizar` |
| Top-1 trata del mismo tema, pero ya tiene mucho texto | Crear nodo nuevo + vincular con top-1 | `aprender` con `busqueda_previa=True, vincular_con=[top-1]` |
| Top-1 relacionado pero diferente tema | Crear nodo nuevo + vincular | `aprender` con `busqueda_previa=True, vincular_con=[top-1, ...]` |
| Actualización parcial (ej: añadir sustantivos) | Enriquecer sin sobrescribir | `agregar_sustantivos` o `actualizar` |
| Reemplazar completamente el nodo | Sobrescribir todo | `actualizar` con `sobrescribir=True` |

### Parámetros del contrato Pre-flight

```python
# ✅ CORRECTO — busqueda_previa=True declarada explícitamente
aprender(
    concepto="nueva_idea",
    contenido="...",
    bridges=[...],           # 5 ángulos obligatorios
    sustantivos_clave="...", # 2-4 sustantivos OBLIGATORIO
    busqueda_previa=True,    # 🔒 INVARIANTE — debe ser True
    vincular_con=["nodo_relacionado"],  # opcional pero recomendado
)

# ❌ INCORRECTO — se omite busqueda_previa (default=False → error inmediato)
aprender(concepto="nueva_idea", contenido="...")
# → Retorna: {"status": "error", "codigo": "BUSQUEDA_PREVIA_REQUERIDA"}
```

### Pitfalls específicos del Pre-flight

| Error | Causa | Remediación |
|-------|-------|-------------|
| `BUSQUEDA_PREVIA_REQUERIDA` en respuesta | Se llamó `aprender`/`guardar` sin `busqueda_previa=True` | Buscar primero, luego llamar con `busqueda_previa=True` |
| Nodos duplicados en el corpus | Se ignoró el top-5 y se creó nodo nuevo | Revisar top-5, decidir actualizar o vincular |
| Conocimiento sin conexiones en el grafo | Se creó nodo sin `vincular_con` | Usar `vincular_con` con los nodos relacionados del top-5 |
| Score alto en top-1 sin relación semántica real | Coincidencia de nombre (ej: `biorag_v32_1`) | El agente evalúa el contenido — si no es el mismo tema, crea nodo nuevo y vincula |

---

## Agent Skills (Ecosistema SDD)

### Convenciones

- **Fuente única**: editar skills en `.agents/skills/`; los symlinks propagan los cambios automáticamente.
- **biorag-sync**: vive en `skills/biorag-sync/` (lo escanea `install.py`); `.agents/skills/biorag-sync` es un symlink hacia ahí.
- **Formato**: cada skill es una carpeta con `SKILL.md` (frontmatter YAML: `name` + `description` obligatorios, `name` ≤64 chars, coincide con la carpeta).
- **Para agentes que no escanean ninguna ruta**: leer este archivo (AGENTS.md) es suficiente para saber dónde están las skills.

## Contrato contextual estructurado (actualización en esta rama)

`registrar_correccion` requiere contexto {entity,attribute,scope}, valor_anterior y
valor_nuevo explícitos, además de nodos y fechas. El agente interpreta el lenguaje;
el motor valida estructura y evidencia. El mensaje se conserva sin exigir frases
españolas. `Corrections.register_structured` es el puerto nuevo; `register` y
`language.py` quedan solo por compatibilidad Python, no como contrato MCP nuevo.
No retirar el adaptador legado sin migrar scripts/pruebas/consumidores. Propuestas
persistidas anteriores siguen revisables. No inferir intención de búsqueda por
keywords: el agente elige contexto_vigencia.mode; default del contrato nuevo es 1.


## 11. Publicar al Repo Público (MemoryBioRAG-Stable) — Protocolo del Agente

> **Este protocolo aplica cuando el dueño del proyecto dice:**
> *"Quiero hacer la publicación al repo público"* / *"Quiero hacer el release X.Y.Z"* / *"Prepara el release"* / *"Voy a publicar"*.

### 11.1 Secuencia obligatoria (5 pasos, en este orden)

> 🛑 **REGLA DE ORO DE TERRITORIALIDAD:**
> **El agente SOLO ejecuta en consola los Pasos 1, 2 y 3 (`test`, `stage_stable` y `release_stable`).**
> Los Pasos 4 y 5 (`git push` al repo público `MemoryBioRAG-Stable`, creación de tags remotos, GitHub Releases oficiales o publicaciones a registros) tocan repositorios y canales públicos oficiales. **El agente los redacta, los prepara, calcula sus hashes de verificación y los deja en bandeja de plata, pero JAMÁS los dispara por terminal sin autorización explícita.** El lanzamiento físico lo realiza única y exclusivamente el dueño del proyecto.

Recomienda el tag Stable y justifícalo contra la última versión pública. Prepara la candidata desde el commit DEV que pasó QA, completa el ensayo de actualización y restauración en copias aisladas y déjame las notas y el comando exacto. Detente antes de publicar. Muéstrame el commit de origen, el hash del árbol que se publicará, los hashes de los artefactos probados y cualquier bloqueo. No uses la base viva ni crees tags.

```
[EJECUTA EL AGENTE]
Paso 1: pytest tests/ -v && BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python scripts/evaluar_qa.py
         → Debe pasar al 100% en tests unitarios y cumplir los umbrales de QA baseline (umbrales reales de scripts/evaluar_qa.py y política aprobada; no relajarlos por esta guía).
         Si falla algún check, se corrige el código fuente antes de continuar.

Paso 2: python scripts/stage_stable.py --version <tag>
         → Audita y genera el preview aislado en .staging/stable/preview/.
         El resultado debe ser READY (0 blockers). Revisa el reporte en .staging/stable/preview/report.md.

Paso 3: python scripts/release_stable.py --version <tag> --stage-dir .staging/stable/preview --confirm-tree-sha256 "$(cat .staging/stable/preview/TREE_SHA256)"
         → Empaqueta los artefactos locales verificados en .stable-release/stable/releases/.

[PREPARA EL AGENTE — LANZA EL USUARIO]
Paso 4: El agente crea o actualiza docs/releases/RELEASE-<tag>.md (en inglés pulcro; ver §11.2).

Paso 5: El usuario ejecuta en su terminal el script que hace el push atómico + crea la GitHub Release:
         $ python3 scripts/publish_stable.py \
             --version <tag> \
             --stage-dir .staging/stable/preview \
             --message-file docs/releases/RELEASE-<tag>.md
         → El script: clona MemoryBioRAG-Stable, sincroniza el árbol limpio, hace commit con
           autor canónico, crea el tag annotated, verifica identidad, hace push atómico y
           finalmente ejecuta `gh release create` con las mismas notas. UN SOLO COMANDO.
         → Si `gh` no está disponible o falla, el push YA se realizó y el script imprime el
           comando manual para crear la Release en GitHub.
         → Verificar en: https://github.com/dennysjmarquez/MemoryBioRAG-Stable/releases
```

### 11.2 Formato del archivo de release (`docs/releases/RELEASE-<tag>.md`)

**Reglas invariantes:**
- El archivo se escribe **en inglés**. Cero palabras en español (con la única excepción de nombres literales de comandos CLI o herramientas MCP como `buscar` o `recordar`, siempre en formato de código).
- El nombre del archivo usa la versión exacta: `RELEASE-v1.0.md`, `RELEASE-1.0.0.md`, `RELEASE-v36.0.md`, etc.
- El texto NO menciona nada interno: sin rutas privadas (`/mnt/...`, `~/.gemini/...`), sin nombres de ramas de desarrollo (`master`, `dev`), sin palabras como "taller", "arena", "privado".
- El formato sigue el patrón: una línea de título, un párrafo de contexto, secciones cortas y concretas (`Highlights of X.Y.Z`, `Installation & Quick Start`, `Quick Verification`, `Distribution Note`).

**Estructura del texto:**
```markdown
MemoryBioRAG X.Y.Z — [una frase que describe el cambio principal]

[Párrafo de contexto: qué tiene esta versión que la anterior no tenía.
Sin jerga interna. Como si lo leyera un desarrollador externo en GitHub.]

Highlights of X.Y.Z

[Lista de cambios concretos y visibles para el consumidor de la librería / MCP.
No mencionar el proceso interno, solo el resultado: arquitectura, conectores, rendimiento, correcciones.]

Installation & Quick Start

[Comandos limpios de clonación e instalación automatizada sin dependencias complejas.]

Quick Verification

[Comandos reales de prueba básica con salida verificable.]

Distribution Note

[Información sobre el canal estable y el tag correspondiente en GitHub.]
```

**Ejemplos de lo que NO debe aparecer:**
- ❌ Rutas absolutas del host (`/mnt/recursos_compartidos_y_otros/...`, `/home/dennys/...`)
- ❌ Nombres de sesiones, agentes internos o referencias al repositorio de desarrollo (`DEV`)
- ❌ Referencias a bases de datos de desarrollo privadas o logs de testing internos
- ❌ Texto en español en el cuerpo principal de la documentación de release

### 11.3 Invariante de Aprobación Humana

**Ningún comando que modifique el repositorio público remoto o cree tags públicos se ejecuta de forma automática.**

Cuando el dueño del proyecto pida publicar:
1. El agente valida que todos los pasos locales 1, 2 y 3 hayan terminado con éxito (cero errores, cero blockers).
2. El agente prepara el archivo `docs/releases/RELEASE-<tag>.md` y el contenido exacto para el GitHub Release.
3. El agente presenta el resumen de los cambios, el árbol sanitizado y solicita confirmación explícita antes de ejecutar cualquier acción sobre el repositorio remoto o deja los comandos listos para ejecución por el usuario.

### 11.4 Operaciones de Control y Emergencias en Git / GitHub

El agente debe conocer los comandos directos para asistir al usuario ante cualquier contingencia:

1. **Eliminar un tag remoto erróneo o corrupto:**
   ```bash
   git tag -d <tag>
   git push origin :refs/tags/<tag>
   ```

2. **Publicar un hotfix de emergencia:**
   - Si se detecta un problema crítico en una versión recién publicada, se corrige en el repositorio de desarrollo, se genera el preview con el nuevo tag de parche (ej. `v1.0.1`), se audita con `stage_stable.py`, y se prepara un nuevo release compatible con el validador de tags vigente; no reemplazar tags ni publicar sin autorización explícita.


**Alcance:** este protocolo de publicación NO autoriza publicar por pedir un push a
una rama DEV. Los ejemplos de tags deben validarse contra el formato admitido
por el empaquetador (actualmente Stable vX.X); no asumir soporte de parches vX.X.X.

## Correcciones por CLI y paridad de servicio

`biorag correcciones registrar|revisar|confirmar` usa `core/corrections_cli.py`
y el mismo `Corrections` que MCP. Guía y ejemplos: [CORRECCIONES_CLI.md](docs/CORRECCIONES_CLI.md).
Mantener ambos adaptadores al cambiar el contrato; no duplicar SQL, parsers ni reglas
de aprobación. BIORAG_CORRECTIONS=0 bloquea ambos. local-cli/local-mcp son procedencias
técnicas, no ACL ni identidad autenticada. Confirmar es acción explícita con digest
y request-id, nunca aprobación por leer/registrar. Probar ambos entry points y
preservación del historial con tests/test_corrections_cli.py.

### Nota de utilidad en la ayuda CLI

Cada comando y subcomando público debe añadir una explicación breve de cuándo
usarlo, qué problema resuelve y qué resultado esperar, sin reemplazar flags ni
saturar la ayuda general. Fuente textual: core/cli_notes.py; aliases comparten
la nota del comando canónico. No prometer capacidades inexistentes ni aprobación
automática. tests/test_cli_help.py verifica cobertura del catálogo y las notas
en ambos entry points sin cargar motor, abrir DB ni consultar red.

Cada ayuda específica también debe incluir al menos un ejemplo válido, en
core/cli_notes.py (EXAMPLES), con conceptos/rutas ilustrativos señalados y límites
para operaciones que escriben o arrancan servicios. Mantener NOTES y EXAMPLES
con la misma cobertura; aliases reutilizan el comando canónico. Preservar saltos
de línea de comandos largos en argparse. Probar los ejemplos de correcciones
en una DB sintética con sustituciones explícitas, nunca en memoria viva.


### English CLI help contract

Public CLI help prose is English; preserve existing command/flag identifiers.
Use Usage, Summary, What is it for?, Before you start (when applicable), Options,
Examples, Expected output and See also in that order. Native argparse headings
are acceptable. `core/cli_help.py` composes argparse presentation only; never copy
argument definitions into a separate parser or change operational behavior for help.
`core/cli_notes.py` owns purpose, glossary, safety, examples and expected-output notes.
Run `python scripts/audit_cli_help.py` and both-entry-point guarded help tests.
The audit reuses release manifest Spanish markers and an explicit identifier
allowlist; review captures too because markers are not a language proof.
Expected-output claims need synthetic execution evidence; label unexecuted paths
not verified. Keep runtime/MCP translations and new aliases approval-gated.
Never change hardcoded recipient routing as a documentation cleanup.

### Corte de versión para Stable: instrucción operativa

Cuando el dueño diga «haz un corte» o «prepara para Stable», preparar **sin
publicar**. Si no está fijado un destino público, registrar el SHA DEV y la
versión interna, sin inventar tag. Para un candidato Stable con versiones
explícitas, usar `scripts/stage_stable.py --source-commit <SHA-DEV>
--stable-repo <clon-local-Stable> --base-tag <tag-publicado> --version <tag-candidato>`.
El corte usa blobs Git verificados, no el checkout cambiante. Revisar el
inventario y las altas, cambios y bajas del árbol de producto frente al tag
Stable. Si está `BLOCKED`, no empaquetar; si está `READY`, aplicar los gates
completos de §11 antes de preparar el artefacto con el SHA revisado. El
comando no sustituye la prueba de instalación y actualización sobre copias
ni autoriza publicar. No incluir la memoria del usuario ni crear ramas o
tags públicos como efecto de preparar. Ver [requisitos y estado](docs/REQUISITOS_CORTES_STABLE.md).

El ensayo de cierre de Stable es secuencial: (1) arrancar la base publicada
sobre datos de prueba representativos, (2) verificar su respaldo, (3) instalar
y probar los artefactos exactos, incluyendo C3 sin fallback, (4) actualizar
una copia aislada, (5) comprobar el MCP frente a esquema incompatible,
(6) restaurar en otro entorno aislado y (7) demostrar arranque, consulta e
integridad con la versión anterior. Una compuerta fallida o sin evidencia
implica **NO LISTO PARA PUBLICAR**. Vincular reporte, commit DEV, tag y SHA
base, entorno, hashes de los artefactos y evidencia de recuperación. Un
artefacto cambiado invalida el ensayo. Validación técnica no es autorización
humana de publicación.

## 12. Autonomía y trazabilidad de archivos

El agente, no el dueño, ubica, clasifica y verifica cada archivo que cambia.
Usar la estructura existente; no crear una carpeta paralela para resolver
una tarea que ya tiene sitio:

| Ubicación | Propósito |
| --- | --- |
| `core/`, `db/`, `config/` | Runtime, SQLite y configuración pública sin secretos. Los cambios de esquema siguen el lifecycle existente. |
| `middleware/`, `plugin/`, `skills/`, `dashboard-neuro-visor/` | Integraciones y superficies existentes; su presencia en DEV no implica inclusión en Stable. |
| `tests/` | Pruebas automatizadas y fixtures pequeños de prueba. |
| `scripts/` | Herramientas de desarrollo, QA y empaquetado. |
| `docs/`, `docs/releases/` | Documentación y expedientes de versión. |
| `release/` y `release_manifest.toml` | Plantillas y política de selección del producto Stable. |
| `scratch/` y `.staging/` | Trabajo temporal y salidas locales de ensayo, en rutas ignoradas verificadas con `git check-ignore`. Nunca dependencias del producto. |

Modificar entradas y metadatos existentes en la raíz cuando la tarea lo
requiera. Si la ubicación de un nuevo archivo persistente no se deduce de
este mapa ni de un precedente claro, consultar antes de crearlo. No usar
bases vivas, secretos, datos personales ni respaldos como fixtures.

Al iniciar, registrar el SHA y el estado de Git; no sobrescribir ni revertir
cambios ajenos. Antes de cerrar, revisar altas, modificaciones, movimientos
y bajas (`git diff --name-status -M <SHA-inicial> --` y
`git status --short --untracked-files=all`; tras commitear, comparar también
`<SHA-inicial> HEAD`). Contrastar archivos nuevos con este mapa, ejecutar las
pruebas pertinentes y reportar brevemente rutas y propósito, resultados,
riesgos y cambios pendientes. Si son muchos, conservar el inventario completo
como evidencia y entregar un resumen por área. No limpiar a costa de borrar
trabajo ajeno. Para Stable, el inventario decisivo es el manifiesto y el diff
contra el tag público, incluidas las bajas; no la memoria del agente.

«Prepara el release Stable» autoriza corte y ensayos locales, no push, tag
público ni despliegue. El agente opera y reporta; el dueño decide la promoción
sin revisar archivo por archivo. Para afirmar que la aprobación es un control
técnico, el job y sus credenciales de publicación deben quedar protegidos por
un revisor autorizado y sin una ruta alternativa de escritura para el agente.
El manual no configura por sí solo esa protección ni permite omitir gates.
