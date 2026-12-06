# Rareza local frente a `rareza_EV.json` congelada en Estrella C3: protocolo del experimento (DEV, en sombra)

**Estado:** protocolo fijado **antes** de generar o abrir ningún caso reservado. Se publica en un commit propio. Lo
que cambie después de ese commit se marca como enmienda, con su motivo.

**Reglas de esta tanda (del dueño, 06-12-2026):**
- Estrella C3 congelada (`BIORAG_CANAL2_MODO=ancla_c3`) sigue intacta como referencia de Producción v1.
- **La rareza local no se activa:** vive solo en `scripts/` como adaptador experimental, sin conexión por defecto
  al motor.
- No se abre la 4A.4, no se toca ninguna base viva y no se publica nada en Stable.
- El gate de 921 casos y la suite existente se protegen.
- **Si la rareza local no mejora sin regresiones, dejar C3 tal como está es un buen resultado.**

## 1. Hipótesis y riesgo

- **Hipótesis (auditoría externa, hallazgo #1):** C3 usa la rareza del corpus de laboratorio, y una unidad ausente
  de esa tabla vale 1,0 (máxima rareza). Un término que el usuario repite en gran parte de su memoria (nombre de
  proyecto, de empresa o de herramienta) puede no estar en la tabla. En ese caso satura `R_max` e infla `R_pistas` y
  `C_tfidf` en todos los vecinos que lo comparten, y tapa la pista rara de verdad.
- **Riesgo opuesto (dueño):** que un nombre se repita mucho **no significa que siempre sea ruido**. Si varios
  proyectos conviven en la base, el nombre del proyecto puede ser justo lo que identifica la fuente correcta. La
  rareza local no debe penalizarlo en ese caso.

## 2. Brazos (fijados aquí; un único brazo experimental elegible)

- **A0, C3 congelado:** `core/memory/anchor_c2.rank` tal cual. Rareza `rareza_EV.json`; fuera de tabla = 1,0.
- **A1, C3 + rareza local combinada:** mismos coeficientes, mismas agujas y mismo código de inferencia
  (`c3_inference`). Solo cambia la tabla de rareza de **unidades**; la de dimensiones sigue siendo la congelada.
  - `N` = recuerdos `estado='activo'` de la base y `df(u)` = número de recuerdos activos que contienen la unidad
    `u`. Las unidades de un recuerdo son las mismas que usó el Ciclo 3 para construir la tabla:
    `U3(concepto sin sufijo + contenido) ∪ U3(sinónimos) ∪ U3(sustantivos clave)`.
  - `r_loc(u) = (log(N / max(1, df)) / log N)²`, la misma fórmula y escala que `rareza_EV.json`. Si `N < 2`,
    `r_loc = 1`.
  - `λ = N / (N + N₀)`, con **N₀ = 200**: con pocos recuerdos manda la tabla congelada; con 200 recuerdos la local
    pesa la mitad.
  - `r_A1(u) = r_EV(u) − λ · max(0, r_EV(u) − r_loc(u))`, donde `r_EV(u)` vale 1,0 si la unidad no está en la
    tabla. **Solo puede bajar la rareza, nunca subirla.**
  - Con `λ = 0` (o `N₀ → ∞`), A1 = A0 exactamente. La implementación lo comprueba con una prueba.
- **Informativo (no elegible):** A1 sin suavizado (`λ = 1`), solo para explicar el escenario S4.

## 3. Caché de la tabla local e invalidación

La tabla se recalcula si cambia algo que pueda alterar `N` o `df`: contenido, sinónimos, sustantivos clave,
concepto, estado, altas o bajas. No se usa `COUNT(*)` + `MAX(rowid)` como único criterio.

**Comprobación en dos pasos:**
1. **Clave rápida** `(PRAGMA data_version, conexión.total_changes)`. `data_version` detecta commits de **otras**
   conexiones; `total_changes` cuenta las escrituras de **la misma** conexión, incluso sin commit. Si la clave no
   cambió, se usa la caché.
2. **Si la clave cambió,** se calcula una **firma exacta**: SHA-256 de
   `(concepto, estado, contenido, sinónimos, sustantivos clave)` de todas las filas, en orden de `rowid`.
   - Si la firma coincide (por ejemplo, el MCP solo actualizó `ultimo_acceso`), se usa la caché sin reconstruir.
   - Si no coincide, se reconstruye la tabla.

**Pruebas obligatorias** (`tests/test_rareza_local_c3.py`), cada una desde la **misma** conexión y desde **otra**
conexión con commit:
- edición de contenido sin cambiar el recuento;
- cambio de estado (activo ↔ dormido);
- alta y baja;
- escritura irrelevante (`ultimo_acceso`), que no debe reconstruir.

**Costo:** se mide la reconstrucción (caché fría), el acierto (caché caliente) y la comprobación de firma. No se
promete «0 ms».

## 4. Casos

### 4.1 Sintéticos por escenario (generador determinista, `scripts/qa_rareza_local.py`)

**Estructura de cada caso:** una base aislada en un temporal con:
- `N_base` recuerdos de fondo;
- una raíz R y 10 candidatos enlazados a R, 1 de oro (G) y 9 distractores;
- **todos los candidatos con el mismo tipo (`co_ocurrencia`) y el mismo peso (0,70)**, para que el orden lo decidan
  solo las agujas.

El oro se fija **por construcción**, no por el modelo.

**Vocabulario:**
- relleno común escrito a mano por idioma;
- nombres de proyecto y pistas inventados por el generador: pseudopalabras en es/en y combinaciones de caracteres
  en zh/ja, con muy baja probabilidad de estar en `rareza_EV.json`;
- G contiene además un **token de respuesta** único, que solo está en G (para la verificación por MCP).

| Escenario | Fondo (`N_base`) | Estructura | Qué identifica a G |
|---|---|---|---|
| **S1 · Ruido ubicuo** | 300 | El término de proyecto P está en ~80 % de todos los recuerdos, incluidos R y los distractores. G contiene P con probabilidad ½. R y G comparten una pista rara c (df = 2). Los distractores comparten P y 0–2 palabras de relleno con R | la pista c |
| **S2 · Pista rara enterrada** | 300 | Dos términos locales frecuentes, P (~85 %) y Q (~70 %), en R y en los distractores, que además comparten 1–3 palabras de relleno con R. G comparte con R solo la pista c y 0–1 palabras de relleno | la pista c |
| **S3 · Nombre frecuente útil** | 300 | La base tiene k proyectos disjuntos (k = 4, ~25 % cada uno, o k = 2, ~50 % cada uno, al azar por caso). R y G son del proyecto P₁ y comparten P₁. Los distractores son de otros proyectos, con la misma distribución de palabras de relleno compartidas con R que G | el nombre P₁ |
| **S4 · Base pequeña** | 8, 15 o 30 (al azar) | Mitad estructura S1/S2 y mitad S3 | según la estructura |

**S5, multilingüe:** cada escenario se genera por igual en es, en, zh y ja. Se informa por idioma.

**Tamaños:**
- **reservado:** 25 casos por escenario (S1–S4) e idioma = **400 casos**;
- **desarrollo:** 5 por celda = 80 casos, **solo** para comprobar que el arnés funciona (sin errores ni fallbacks,
  G elegible y ambos brazos ejecutados). No sirven para ajustar nada: la fórmula queda fijada en §2.

**Semillas:** `sha256("rareza_local|<conjunto>|<escenario>|<idioma>|<i>")`, con conjunto = `desarrollo` o
`reservado`.

### 4.2 Base real: enlaces del agente enmascarados en el snapshot de QA

- **Base:** copia de `snapshots/qa_escape_qcr_20260811.db`, migrada por el motor. Es una base de uso real, con sus
  propios términos frecuentes.
- **Raíces:** las que tienen exactamente un enlace `manual`/`manual_v7` activo y ≥ 8 vecinos elegibles. El mismo
  criterio que `scripts/auditar_manual_oculta_c3.py`, que no se usó para diseñar A1.
- **Máscara:** el enlace del agente se reescribe en la copia como `co_ocurrencia`, con la mediana de los pesos de
  la raíz. El oro es su destino: un enlace que el agente decidió a mano.
- **Medida:** el puesto del oro en el top visible con A0 y con A1.

### 4.3 Extremo a extremo por MCP

- **Casos:** un subconjunto fijo del reservado, los 8 primeros de cada escenario e idioma (128 casos), con cada
  brazo en su propia sesión del **servidor MCP real** sobre una copia en el temporal.
- **Cómo se ejecuta A1:** un lanzador de QA (`scripts/qa_stdio_server_rareza_local.py`) sustituye
  `anchor_c2.rank` solo dentro de ese proceso. `core/` no cambia.
- **Agente fijo:**
  1. `recordar` con el concepto de R;
  2. lee `asociaciones_enriquecidas` de R;
  3. sigue los vecinos visibles en orden, con hasta 2 llamadas más de `recordar` (presupuesto total: 3);
  4. **verifica** si el primer resultado de alguna llamada contiene el token de respuesta de G.
- **Se informan por separado:**
  - (a) si G aparece en lo que el MCP entrega;
  - (b) si la fuente se verifica dentro del presupuesto.

## 5. Métricas y estadística

- **Métricas por caso:** puesto de G en el top visible (tope 5, con las mismas reglas de producción), RR@5, acierto
  @1 y acierto @5.
- **Δ = A1 − A0,** emparejado por caso.
- **Ganancias:** G entra en el top-5 o sube de puesto. **Pérdidas:** G sale o baja. Se informan por escenario e
  idioma.
- **IC95:** bootstrap por caso, 2000 remuestreos, semilla 2711.

## 6. Criterios (fijados antes)

A1 solo se **recomendaría como candidata** para un ciclo de activación aparte, con autorización, si cumple
**todos** estos criterios. Ni siquiera en ese caso se activa en esta tanda.

| # | Criterio |
|---|---|
| P1 | S1 ∪ S2: media de ΔMRR@5 > 0 con IC95 inferior > 0 |
| P2 | S3: **0 casos** en que G esté en el top-5 con A0 y salga con A1; IC95 inferior de ΔMRR@5 ≥ −0,02 |
| P3 | S4: IC95 inferior de ΔMRR@5 ≥ −0,02, y casos en que G sale del top-5 ≤ 2 % |
| P4 | En cada idioma, la media de ΔMRR@5 sobre S3 ∪ S4 es ≥ −0,01 |
| P5 | Snapshot enmascarado: IC95 inferior de ΔMRR@5 ≥ −0,02, y salidas del top-5 ≤ entradas |
| P6 | MCP: en cada escenario, fuentes verificadas perdidas ≤ ganadas; en S3, 0 perdidas |
| P7 | Caché caliente: mediana del tiempo por raíz de A1 ≤ 1,10 × la de A0; pruebas de invalidación en verde |
| P8 | Gate canónico de 921 casos en verde con el código del commit (comprueba que lo validado sigue intacto; no prueba que A1 sea mejor) |

**Si falla cualquiera de P1–P7:** la recomendación es dejar C3 tal como está, informando qué gana A1, qué pierde y
por qué.

## 7. Orden y candados

1. Commit de este protocolo.
2. Commit del código: módulo experimental, generador, arnés MCP y pruebas de caché.
3. Desarrollo: solo se comprueba que el arnés funciona. Los errores del arnés se corrigen y se registran como
   enmienda. **La fórmula y los criterios no se tocan.**
4. Reservado: se ejecuta **una sola vez**. El resultado se guarda en `resultados_reservado.json`, y el script se
   niega a ejecutarse si ese archivo ya existe.
5. Snapshot enmascarado, MCP, costo y gate.
6. Informe `RESULTADOS_RAREZA_LOCAL.md` con la recomendación.

**Límites conocidos:**
- Los escenarios sintéticos los escribe quien conoce la hipótesis: pueden medir la forma de escribirlos. Por eso se
  añaden la base real enmascarada (§4.2) y el MCP (§4.3).
- El snapshot es una sola base, de un solo usuario.

## Enmiendas (antes de abrir el reservado)

**E1, arnés MCP:** `recordar` exige `sustantivos_clave`. El agente fijo pasa el token único del nombre del concepto
que ve: el de la raíz en la llamada 1 y el de cada vecino en las siguientes. Es igual en ambos brazos. Es un
requisito de la herramienta, no un cambio de fórmula ni de criterios.

**E2, orden de los pasos:** el conjunto de desarrollo (80 casos offline y 16 por MCP) se ejecutó antes del commit
del código, no después como pedía §7. Solo se usó para comprobar el arnés:
- 80 casos sin errores y con el pool completo;
- el puesto del oro por MCP coincide 16/16 con el cálculo offline en ambos brazos;
- el ordenador registra 0 fallos.

En desarrollo, P2 ya salió en falso: un caso S3 baja del puesto 1 al 2. **No se cambió nada por ello.** La fórmula
(§2), los escenarios (§4) y los criterios (§6) son los de `bc61893`.

**E3, prueba de caché:** una aserción de `tests/test_rareza_local_c3.py` esperaba que «zorvak» bajara de 0,7 en una
base de 40 recuerdos. Con λ = 40/240, el valor correcto según la fórmula fijada es 0,83. Se corrigió la
**expectativa** de la prueba, no la fórmula.
