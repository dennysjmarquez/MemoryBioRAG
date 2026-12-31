# Plan: ahorro de saltos con rutas episódicas (v1 — enlace separado)

> **Frase de decisión (Arena):** «No me demuestres que BioRAG guardó un camino;
> demostrame que Athena ya no tuvo que caminarlo entero.»

**Estado:** PLAN FIJADO + §11 RESUELTO POR ARENA (2026-12-26) — Fase 0 en curso.
Ni implementado ni medido. Las métricas, el banco y los criterios de este documento
se fijaron **antes** de tocar código; las 5 respuestas de Arena se congelaron en §11
antes de Fase 1.
**Fecha:** 2026-12-26 · **Origen:** Dennys + Arena + Athena-OEC.
**Partida:** rama `arena/8563c03b-memorybiorag`, commit `dc380ad`, árbol limpio
(estado registrado el 2026-12-26 antes de escribir este plan).

**Esto no autoriza:** merge, release, activación, escritura sobre la DB viva,
cambios al prerregistro de rutas episódicas, ni ninguna pieza de la v2 (sinapsis).

---

## 0. La pregunta (y lo que NO se pregunta)

**Pregunta:** ¿una ruta guardada reduce el **trabajo total** de Athena en la próxima
búsqueda *comparable*?

**No se pregunta:**
- Si el motor guardó la ruta — eso ya funciona (`guardada_en_observacion`).
- Si el destino «aparece» — eso es **entrega**, no ahorro. Un destino que llega en la
  llamada 1 pero con el mismo total de trabajo demostró entrega, no ahorro.

**Prohibido como comparación:** pitar la pregunta nueva contra la búsqueda difícil
original si la pregunta nueva es más fácil. La comparación es
**misma reformulación, dos brazos** (ver §6).

---

## 1. Gap verificado (evidencia, 2026-12-26)

| Hecho | Evidencia |
|---|---|
| Las rutas no se convierten en grafo | grep `INSERT INTO sinapsis`: 87 coincidencias, **cero en `core/mcp_server/`** (todas en `core/`, scripts, tests, dashboard) |
| La ruta vive en tablas shadow y solo alimenta esa consulta | `provisional_routes_shadow_v1`, `provisional_route_attempts_v1`, `provisional_route_delivery_v1`; suplemento `aporte_ruta` |
| La ruta es efímera en memoria de sesión | `TTL = 300`, `CAPACITY = 128` (`core/mcp_server/route_provisional.py:18-19`) |
| Ya existe confirmación, evidencia y revocación | `confirm_selected`/`confirm`, `assess` (`evaluar_aporte_ruta`), `revoke` (devuelve `recuerdo_conservado: True`) |
| Ya existe entrega por intento fallido | `supplement()` + `match_attempt(query, intento_fallido, exitoso)` |
| Ya existe verificación de «lo mostrado» | `visible_concepts(payload)` — incluye `resultados`, sugerencias, `contexto_expandido`, `aporte_ruta` y el halo de `asociaciones`/`asociaciones_enriquecidas` |
| Flags de encendido/apagado | `BIORAG_RUTA_PROVISIONAL` (`'0'`/`'1'`, default `'1'`), `BIORAG_RUTA_APORTE_REFERENCIA`, `BIORAG_RUTA_PISTAS_EXPERIMENTAL` |
| Ya hay ensayos de costo y de rutas | `scripts/experimentos/ensayo_coste_primera_respuesta.py` (brazos `normal` vs `ruta_primera`, cuenta `llamadas`), `ensayo_rutas_pistas.py` (`_session(db, enabled)`, campos `ofertas_indebidas`, `abstenciones`, `rescates_adicionales`) |

**Conclusión:** el hueco no es «no hay rutas» — es que la ruta confirmada **muere**
y que nunca se midió si entregarla en la primera llamada ahorra trabajo.

---

## 2. Alcance de v1

### SÍ (a implementar)

1. **Parámetro nuevo en `feedback`:** `ruta_nodos` — array **ordenado**, solo con los
   **nodos intermedios** que ayudaron a dar un salto. El **destino va aparte, en
   `concepto`** (parámetro ya existente). Default `null` → feedback común, cero
   efectos de ruta.
2. **Declaración por nodo:** por cada intermedio, qué se tomó de él y qué salto
   permitió. La declaración es del agente y **se registra, no se valida**.
3. **Verificación del servidor:** cada intermedio existe, está activo y **fue mostrado
   en esta sesión con evidencia de la misma sesión** (`visible_concepts` de las
   entradas de la sesión) — **no basta que el nombre exista** (§11.2);
   `destino == concepto`. El «sí, era ese» de Dennys confirma **solo el destino**,
   no los saltos.
4. **Activación por pista válida en el primer `recordar`:** si una pista válida
   activa la ruta, el destino se entrega como `aporte_ruta` en esa primera llamada.

### NO (bloqueado hasta v2, con medición propia)

- Escribir en `sinapsis` (la estrella destino↔intermedios) — **sin escribir en
  `sinapsis`**.
- Subir pesos: ni `peso_sinaptico` de nodos ni peso de aristas.
- Cambiar el ranking, los defaults, el componente cortical o la calibración.
- Cambiar **la regla de omisión** (`destino_visible_antes`) o cualquier métrica del
  prerregistro vigente. El halo-visible sigue contando como visible.
- Consolidación por ciclo de sueño.
- Reutilizar este banco para entrenar el scorer cortical (los casos son examen).

---

## 3. Diseño

### 3.1 Forma del parámetro

```python
feedback(
    concepto="nodo_destino",          # el destino — APARTE, nunca dentro del array
    util=True,
    confirmar_ruta=True,
    intento_ruta="<ref>",             # ya existente
    recuperacion_ruta="<ref>",        # ya existente
    ruta_nodos=[                      # nuevo — default null
        {"nodo": "nodo_intermedio_1", "aporte": "palabra X → salto a ..."},
        {"nodo": "nodo_intermedio_2", "aporte": "sinónimo Y → ..."}
    ]                                 # orden = orden real de los saltos
)
```

**Reglas del servidor (error visible, nunca éxito silencioso):**

| Condición | Recibo |
|---|---|
| `ruta_nodos` ausente o `null` | feedback común, sin campo de ruta |
| Intermedio inexistente o dormido | `nodo_no_disponible` + cuál falló |
| Intermedio no mostrado en esta sesión | `nodo_no_mostrado` + cuál falló |
| `destino` ≠ último contexto / destino no confirmado | `destino_invalido` |
| Todo válido | `guardada_en_observacion` + `nodos_validados`, `declaraciones_registradas` |

El destino **no** se exige dentro del array; el servidor cruza `concepto` contra la
ruta y lo reporta aparte.

### 3.2 Verificación vs declaración

- **Servidor verifica hechos:** existencia, estado activo, presencia en la sesión.
- **Agente declara uso:** qué tomó de cada nodo y qué salto permitió. Es la parte
  interpretable; queda registrada junto a la ruta.
- **Humano confirma una sola cosa:** el destino. Los intermedios quedan como
  «declarados y mostrados», no como «confirmados».

### 3.3 Activación por pista válida (el comportamiento nuevo)

- **Hoy:** `supplement()` solo dispara si la consulta nueva coincide con el intento
  fallido almacenado (`match_attempt`).
- **v1 añade:** disparo si las *pistas* de la ruta (intentos fallidos + intermedios)
  se cruzan con las pistas de la consulta nueva (`route_cues`, ver
  `core/memory/route_cue_store.py`).
- **Anti-oferta:** una sola entrega por `recordar`; **no** ofrecer el destino si ya
  aparece en los resultados ordinarios de esa misma llamada (evita la oferta indebida
  del control «destino ya aparece»).
- ✅ **Regla congelada por Arena (§11.1):** la coincidencia de palabras **solo busca
  rutas candidatas, nunca recomienda**. Para ofrecer el destino, la consulta debe
  aportar un **detalle verificable que distinga ESTA ruta de las alternativas
  plausibles**. Nodo intermedio compartido o 2 palabras en común = **no** es pista
  válida. Si no se distingue → **no hay aporte** (abstención).
- ⚠️ **Bloqueante de Fase 1:** escribir y congelar el **verificador de contraste**
  (cómo se prueba que el detalle distingue la ruta de las alternativas) antes de
  implementar. Sin eso, §3.3 no se codifica.

### 3.4 Recibo de la entrega

`aporte_ruta` conserva su forma actual (`concepto`, `contenido`, `tipo`,
`coincidencia`, `referencia_aporte`). **Aprobado por Arena (§11.3):** se añade un
campo informativo con la **pista que activó la ruta** (explicación breve de la
recomendación) — aditivo, no reemplaza nada. La **secuencia completa de intermedios
queda para auditoría** (registro), **no** se vuelca en cada respuesta. Si el destino
ya salió en los resultados ordinarios de esa misma llamada, **no se duplica**.

---

## 4. Banco y congelación (préstamo del prerregistro, sin tocarlo)

Se crea un **banco propio e independiente** de `docs/PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md`.

- **8 episodios** con estructura declarada: ID objetivo activo distinto, intento
  fallido o pobre, reformulación exitosa, pista de contexto independiente, tercera
  consulta reservada y al menos un negativo plausible. Menos de ocho → no se inicia
  la medición.
- **Selección ciega:** orden cronológico del episodio, desempate por ID estable,
  primeros ocho; exclusión de objetivos/formulaciones de bancos expuestos
  (`--exclude-exposed`); sin mirar resultados para elegir.
- **Selección y sello por persona distinta de quien ajusta la regla** (§11.5),
  antes de medir, **sin ver resultados de los brazos**. Si no hay segunda persona:
  fijar **por adelantado** la regla de selección (la de arriba) y declarar el
  resultado como **«piloto, no evaluación ciega independiente»** — etiquetado
  obligatorio.
- **Copia consistente:** SQLite Backup + `quick_check` + SHA-256 congelados; commit
  limpio; Python/NumPy/`OPENBLAS_NUM_THREADS=1`/instante UTC registrados. Solo
  derivados descartables. Nunca la DB viva ni el snapshot oficial como sustituto.
- **4 controles de abstenión obligatorios** (§7, M4):
  1. intermedio que sirve a **varios destinos**;
  2. consulta sobre **otro episodio**;
  3. destino que **ya aparece** en resultados ordinarios;
  4. ruta **revocada** (verificar que revocar quita **solo** la recomendación, no el
     recuerdo ni sus enlaces existentes).

---

## 5. Métricas — fijadas ANTES de implementar

| # | Métrica | Numerador / denominador |
|---|---|---|
| M1 | **Saltos totales** | llamadas `recordar` + lecturas de verificación + preguntas al humano hasta la decisión correcta, por caso y por brazo → **Δ pareado** |
| M2 | **Primera llegada** | índice de llamada en que aparece el destino + **canal**: ordinario vs `aporte_ruta` |
| M3 | **Aciertos** | decisiones correctas del evaluador / casos; **no puede bajar** entre brazos |
| M4 | **Ofertas indebidas** | destinos ofrecidos donde corresponde abstenerse / controles; **debe ser 0** |
| M5 | **Página ordinaria idéntica** | comparaciones con IDs y orden idénticos entre brazos (sin contar `aporte_ruta`) / comparaciones; **100%** |
| M6 | **Regresión global** | QA baseline 921 + suite pytest + ensayos existentes, antes vs después del cambio: **sin diferencias** |
| M7 | **Revocación limpia** | aportes que desaparecen al revocar / aportes; **100%**, con `recuerdo_conservado` intacto |

**Definiciones operacionales:**

- **Salto** = una llamada de recuperación (`recordar`) o una lectura de verificación
  de un nodo, o una pregunta al humano. Las tres cuentan: si el destino llegó antes
  pero el total no bajó, **no hay ahorro**.
- **Ahorro** = `ΔM1 ≥ 1` en un caso comparable, **con** M3 sin pérdida **y** M4 = 0.
- **Comparable** = misma reformulación, mismo estado congelado, mismo agente y
  configuración; solo cambia el lector de navegación (apagado/encendido).

---

## 6. Protocolo de medición — antes, después, brazos

### Fase 0 — ANTES de tocar código (baseline congelado)

1. Registrar commit, árbol limpio y entorno.
2. `python3 -m pytest tests/ -v` completo → resultado archivado.
3. `BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python3 scripts/evaluar_qa.py`
   → métricas baseline archivadas.
4. `python scripts/experimentos/humo_rutas_confirmatorio.py`,
   `ensayo_coste_primera_respuesta.py`, `ensayo_rutas_pistas.py` **tal cual están**
   → salidas archivadas (son la referencia del comportamiento actual).
5. Baseline ya registrado en este plan: `tests/test_provisional_route_reader.py` →
   **30 passed** (2026-106 s).

*Gate de salida de Fase 0: todo verde y archivado. Si algo falla aquí, no se avanza.*

### Fase 1 — Implementar lo mínimo de §2

Diff acotado: parámetro + validación + activación por pista + recibo + tests.
Nada de §2-NO. Se muestra el diff a Arena antes de medir.

### Fase 2 — Medición pareada

Para cada episodio del banco congelado:

1. Reproducir intento fallido + reformulación + confirmación → ruta guardada
   (`guardada_en_observacion`) sobre un derivado.
2. Congelar el **estado posterior** a ese aprendizaje (mismo grafo, mismo contenido).
3. Dos derivados **idénticos** byte a byte del mismo estado → dos sesiones **nuevas**:
   - **Brazo OFF:** `BIORAG_RUTA_PROVISIONAL=0`
   - **Brazo ON:** `BIORAG_RUTA_PROVISIONAL=1`
4. Misma consulta de prueba (la reformulación reservada), mismo agente, misma
   configuración, **sin decirle el destino esperado**.
5. Contar M1, M2, M3 por brazo. Conservar los resultados malos. **No ajustar la
   regla mirando los casos reservados.**
6. Correr los 4 controles de abstenión en el brazo ON (M4) y la revocación (M7).

### Fase 3 — Regresión (§8)

### Fase 4 — Informe a Arena

---

## 7. Criterios — fijados antes de medir

**Éxito (piso APROBADO por Arena, 2026-12-26 — §11.4):**
≥ **1 caso comparable** con un salto menos (`ΔM1 ≥ 1`), **con**:
- aciertos sin pérdida (M3 intacto),
- cero ofertas indebidas (M4 = 0),
- página ordinaria idéntica (M5 = 100%),
- M6 sin diferencias,
- y el ahorro **no consumido en verificaciones o preguntas extra** (la cuenta de
  M1 ya las incluye: si el total no bajó, no hay ahorro).

Un solo caso con esas condiciones **sí** demuestra que la v1 aporta.

**Umbral para decidir si la v2 (sinapsis) merece ser estudiada** — NO autoriza
escribir en `sinapsis` ni subir pesos por sí solo:
≥ 50% de los casos elegibles con `ΔM1 ≥ 1` y `ΔM1` mediano ≥ 1, con M3/M4/M5/M6
íntegros. Incluso alcanzado, la v2 requiere su **propio** gate de medición y
aprobación aparte. Un solo caso afortunado **no** habilita escribir en el grafo.

**Fracaso:** ninguna corrida válida alcanza el piso, o se rompe M3, M4, M5 o M6.

**No concluyente:** fallo de ejecución, banco < 8, control obligatorio ausente o
entorno no congelado. Se conservan los datos y solo se repite con el **mismo banco y
mismo protocolo** al corregir el fallo. **No se cambian criterios con el resultado a
la vista.**

---

## 8. Pruebas de que nada se degrada (checklist ejecutable)

```bash
# 1. Suite completa
python3 -m pytest tests/ -v

# 2. QA baseline 921 (antes y después — idéntico)
BIORAG_PATH=snapshots/qa_escape_qcr_20260811.db python3 scripts/evaluar_qa.py

# 3. Lector de rutas con flag apagado Y encendido
python3 -m pytest tests/test_provisional_route_reader.py -v   # ya cubre BIORAG_RUTA_PROVISIONAL 0/1
python3 -m pytest tests/test_normal_mcp_route_detection.py tests/test_mcp_guia_correcciones.py -v

# 4. Humo y ensayos existentes, antes y después
python scripts/experimentos/humo_rutas_confirmatorio.py
python scripts/experimentos/ensayo_coste_primera_respuesta.py
python scripts/experimentos/ensayo_rutas_pistas.py

# 5. Invariancia de la página ordinaria entre brazos (M5) — dentro del ensayo nuevo
```

Además: revisar `git diff` al cierre y confirmar que **no** aparecen cambios en
ranking, cortical, defaults ni en `docs/PROTOCOLO_RUTAS_EPISODICAS_*`.

---

## 9. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Más activación → más ofertas indebidas | M4 = 0 obligatorio + los 4 controles de abstención |
| Pista demasiado genérica dispara rutas ajenas | control «intermedio compartido» y control «otro episodio» |
| Comparación injusta (pregunta más fácil) | misma reformulación, copias idénticas, dos brazos, sin decir el destino |
| Que «entregar» se confunda con «ahorrar» | M1 cuenta trabajo total; la frase de decisión del encabezado |
| Contaminar el prerregistro vigente | banco propio; cero cambios a métricas/umbrales existentes |
| Auto-refuerzo de pesos | fuera de v1: no se sube ningún peso |
| Tocar lo que funciona | M5 + M6 + checklist §8 con flag 0 y 1 |

---

## 10. Entregables para Arena

1. El **diff** (Fase 1).
2. **Matriz por caso**: `E01..E08` + 4 controles, con M1/M2/M3 por brazo (OFF/ON),
   canal de llegada y veredicto por caso.
3. Tabla de métricas M1–M7 con sus denominadores.
4. **Lo que NO se pudo demostrar** (explícito, sin adornos).
5. Comando exacto de reproducción + hashes de la copia y del banco.
6. Veredicto: éxito / fracaso / no concluyente, con los criterios de §7 citados
   textualmente.

---

## 11. Preguntas abiertas — RESUELTAS por Arena (2026-12-26)

> Las 5 respuestas llegaron antes de Fase 1 y quedan **congeladas** aquí. Se citan
> sin reescribirlas; cualquier desvío posterior requiere nueva aprobación de Arena.

1. **Regla de «pista válida» (congelada — §11.1):**
   > «La coincidencia de palabras sirve para buscar rutas candidatas, **no para
   > recomendar**. Para ofrecer el destino, exigí que la pregunta actual aporte un
   > **detalle verificable que distinga esa ruta de las alternativas plausibles**.
   > Un nodo intermedio compartido o dos palabras en común no bastan. Si no se puede
   > distinguir, no hay aporte. Congelá cómo vas a verificar ese contraste **antes de
   > implementar**.»

   → **Tarea pendiente antes de Fase 1:** escribir el verificador de contraste
   (cómo se prueba que el detalle de la consulta distingue ESTA ruta de las
   alternativas plausibles) y congelarlo. Sin eso, no se implementa.

   **Verificador de contraste — CONGELADO 2026-12-26 (cumple la tarea previa;
   escrito ANTES de tocar código):**

   - `cues(texto)` = `route_cues` existente (`core/memory/correction_routes.py`):
     tokens ≥ 3 caracteres que no son stopword.
   - `cues(R)` de una ruta R = unión de `cues` de: cada intento fallido
     almacenado, su alias `pregunta_original` y los **nombres de los nodos
     intermedios** de `ruta_nodos`.
   - `candidatas(Q)` = { R : `cues(Q)` ∩ `cues(R)` ≠ ∅ } — la coincidencia
     **solo recupera candidatas, nunca recomienda**.
   - `detalle(Q, R)` = `cues(Q)` − `cues(R)` — el detalle que la pregunta
     actual **añade** sobre lo que la ruta ya dice.
   - **Elegible(R)** ⟺ R ∈ `candidatas(Q)` **y** `detalle(Q, R)` ≠ ∅ **y**
     ∀ R′ ∈ `candidatas(Q)` ∖ {R}: `detalle(Q, R)` ∩ `cues(R′)` = ∅
     (el detalle nuevo **no aparece** en ninguna otra candidata plausible).
   - **Entrega solo si exactamente una ruta es elegible.** Cero elegibles →
     sin aporte. Dos o más elegibles (p. ej. intermedio compartido y la
     pregunta no distingue) → **abstinencia visible**, nunca elegir por orden
     de fila. Cubre el caso obligatorio F1.
   - La vía `coincidencia='pista_contrastada'` es la **nueva**; las dos vías
     exactas (`match_attempt` y `pregunta_original`) se conservan intactas y
     sus entregas se contabilizan como **control**, no como ahorro (§6, Fase 2).

2. **Formato de `ruta_nodos` (congelado — §11.2):** `[{nodo, aporte}]`, ordenado,
   **destino aparte en `concepto`**. `aporte` describe qué tomó Athena para el
   siguiente salto; el servidor **verifica la fuente con evidencia de la misma
   sesión**, no solo que el nombre exista. `null` o ausente = no registra navegación.

3. **Respuesta de `recordar` (congelado — §11.3):** mostrar el destino + una
   explicación breve de **la pista que activó la ruta**. Conservar la secuencia
   **para auditoría**, pero **no** volcar todos los intermedios en cada respuesta.
   Si el destino ya salió como resultado ordinario, **no se duplica**.

4. **Umbral (congelado — §11.4):** Arena acepta **un caso comparable con un salto
   menos** como prueba de que la v1 aporta, siempre que:
   - no pierda aciertos (M3 intacto),
   - no haya ofertas indebidas (M4 = 0),
   - no cambie la página ordinaria (M5 = 100%),
   - el ahorro **no se vaya en verificaciones o preguntas extra**.

   El **50% + mediana de un salto** del §7 queda redefinido: sirve **solo para
   decidir si vale la pena estudiar el grafo (v2)**, **no** autoriza escribir en
   `sinapsis` ni subir pesos. Autorizar la v2 exige además gate propio.

5. **Banco (congelado — §11.5):** mínimo **8 del §7** para el piloto, incluidos
   los 4 controles obligatorios. Selección y sello **por alguien distinto de quien
   ajusta la regla**, antes de medir, sin ver resultados de los brazos. Si no hay
   segunda persona: **fijar regla de selección por adelantado** y declarar el
   resultado como **«piloto, no evaluación ciega independiente»** — el etiquetado
   es obligatorio, no decorativo.

---

## 12. Referencias

- `docs/PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md` (+ `V2.md`, `V2_1.md`,
  `docs/CAPTURA_PROSPECTIVA_RUTAS.md`) — **intactos; este plan no los modifica**.
- `core/mcp_server/route_provisional.py` — oferta, `supplement`, `confirm`,
  `assess`, `revoke`, `visible_concepts`, flags.
- `core/mcp_server/synapses.py` — herramienta `feedback`.
- `scripts/experimentos/ensayo_coste_primera_respuesta.py` (brazos
  `normal`/`ruta_primera`, cuenta `llamadas`), `ensayo_rutas_pistas.py`
  (`_session(db, enabled)`), `humo_rutas_confirmatorio.py`.
- `docs/Mi neurona en el sistema/neurona_sinaptica_estrella/h2_propuesta/PROPUESTA_PROTOCOLO_CICLO2.md`
  — inventario de nacimientos de sinapsis (**v2, si algún día se aprueba**).

---

*Plan fijado el 2026-12-26 sin resultados de medición a la vista. Cambiar cualquier
métrica, umbral o caso después de correr invalida la corrida.*
