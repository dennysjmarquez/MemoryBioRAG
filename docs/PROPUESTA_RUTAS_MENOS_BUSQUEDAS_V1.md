# Propuesta formal — ruta guardada, menos trabajo en la próxima búsqueda (v1)

> **Frase de decisión (Arena):** «No me demuestres que BioRAG guardó un camino;
> demostrame que Athena ya no tuvo que caminarlo entero.»

**Estado:** PROPUESTA PARA APROBACIÓN — **nada de esto está implementado ni medido.**
El plan de medición está congelado en `docs/PLAN_AHORRO_SALTOS_RUTAS_V1.md`
(métricas M1–M7, banco, criterios §7, respuestas de Arena en §11); este documento
es la propuesta formal de ingeniería que lo acompaña: hueco → diseño → medición →
tests → lo que falta.
**Fecha:** 2026-12-26 · **Origen:** Dennys + Athena-OEC · **Rama:**
`arena/8563c03b-memorybiorag` @ `dc380ad` (+ docs `59588cfc`).

**Esto no autoriza:** merge, release, escritura sobre la DB viva, cambios al
prerregistro de rutas episódicas, ni escritura en `sinapsis`.

---

## 1. El hueco exacto — verificado en código, no supuesto

Todo lo de esta tabla se comprobó leyendo el código el 2026-12-26 (o está
archivado como baseline); nada es inferencia:

| # | Hecho | Evidencia |
|---|---|---|
| 1 | **Las rutas nunca se convierten en grafo:** cero escrituras de rutas en sinapsis | grep `INSERT INTO sinapsis`: 87 coincidencias, **0 en `core/mcp_server/`** |
| 2 | **La ruta guardada es de UN solo destino:** no existe ningún campo de cadena de intermedios | esquema `provisional_routes_shadow_v1 (referencia, consulta, destino, origen)` — `core/memory/provisional_route_schema.py:5-7` |
| 3 | **`feedback` no acepta una cadena:** solo una referencia de intento, sin array de nodos | `intento_ruta: Optional[str]` — `core/mcp_server/synapses.py:56` (tool `feedback_con_ruta`, L47) |
| 4 | **La entrega solo dispara con coincidencia literal** del intento fallido almacenado (o alias exacto de `pregunta_original`): una reformulación que añade un detalle nuevo no matchea | `match_attempt(query, failed, successful)` — `core/mcp_server/route_provisional.py:146`; alias L130-135 |
| 5 | **Nunca se midió si entregar la ruta ahorra trabajo:** el ensayo de pistas exige un juego JSONL local que no existe («No hay un juego independiente disponible para ejecutar en esta entrega») y ningún ensayo existente compara OFF/ON pareado post-aprendizaje | `docs/ENSAYO_RUTAS_PISTAS.md`; `ensayo_coste_primera_respuesta.py` compara `normal` vs `ruta_primera`, no rutas guardadas |

**Lo que YA existe y NO se reconstruye** (medio ya construido y guardado —
verificado hoy, no asumido):

| Capacidad | Dónde |
|---|---|
| Entrega `aporte_ruta` como campo **separado**, página ordinaria intacta, dedup y veto únicos | `route_provisional.py:117-159` (`supplement`) + `correction_routes.compose_suggestions` |
| Confirmación con **recibo** (`guardada_en_observacion` / `destino_visible_antes` / `sin_par_verificable`) | `route_provisional.py:161-237` |
| Evaluación de entregas (`evaluar_aporte_ruta` → acierto/rechazo) y **revocación** con `recuerdo_conservado: True` | `route_provisional.py:239-282` |
| **Abstinencia** ante destinos competidores (`len(rows) != 1` → no ofrece) y ante destino ya visible | `route_provisional.py:136-137, 146` |
| Verificación de «lo mostrado» **con halo** de asociaciones | `visible_concepts` — `route_provisional.py:22-34` |
| Persistencia de ruta, intentos, preguntas-alias, entregas y revocaciones en SQLite | `provisional_route_schema.py` (5 tablas) |

**Conclusión del hueco:** no es «no hay rutas» ni «no hay entrega». Son tres
cosas concretas: (a) la ruta es de un nodo y muere como atajo; (b) la activación
exige coincidencia literal, así que una pista nueva no reactiva nada; (c) jamás
se midió si entregarla en la primera llamada reduce el **trabajo total**.

---

## 2. El diseño (aprobado por Dennys; congelado en plan §2–§3)

**En una línea:** cadena = registro del hipocampo (proveniencia y revocación);
estrella = atajo de navegación en canal propio; confirmación = consolidación.

1. **Parámetro `ruta_nodos` en `feedback`** — array **ordenado**, solo con los
   **nodos intermedios** (`[{nodo, aporte}]`). El **destino va aparte, en
   `concepto`**. Default `null` → feedback común, cero efectos de ruta.
   «Si una cosa la llevó a otra, el que consiguió el que era va en esa ruta»:
   todos los intermedios declarados, no solo el destino.
2. **Verificación del servidor vs declaración del agente:** el servidor verifica
   hechos (intermedio existe, está activo y **fue mostrado en esta sesión**);
   el agente declara qué tomó de cada nodo (se **registra, no se valida**); el
   humano confirma **solo el destino**.
3. **Dos vías exactas conservadas + navegación nueva aparte**
   (precisión de Arena/Dennys, 2026-12-26):
   - **Vías exactas (existentes, intactas):** intento normalizado
     (`match_attempt`) y alias `pregunta_original`. Son el control.
   - **Navegación nueva (aparte):** activación por *pista contrastada* — ver
     el verificador congelado en plan §11.1. La coincidencia de palabras
     encuentra **candidatas**; solo un **detalle nuevo y exclusivo** de la
     pregunta actual recomienda. Intermedio compartido o palabras en común no
     bastan: sin contraste → sin aporte (abstinencia visible).
   - **Contabilidad (Fase 2):** si el aporte salió por cualquiera de las dos
     vías exactas, se registra como **control, NO como ahorro de la función
     nueva**. Solo la navegación contrastada cuenta como candidata a ahorro.
   - **Anti-oferta:** una sola entrega por `recordar`; nunca ofrecer el destino
     si ya aparece en los resultados ordinarios de esa misma llamada.
4. **«Empoderamiento» en v1 = reconocimiento en el recibo, nada más**
   (precisión de Arena/Dennys, 2026-12-26): el recibo reconoce **qué nodos
   aportaron** (`nodos_validados` + `declaraciones_registradas`). **No** sube
   pesos, **no** aplica LTP, **no** crea sinapsis. El `feedback` normal del
   destino queda exactamente como está; guardar la ruta tiene **su propio
   resultado**. Sin recibo → no se anuncia guardado (fallo visible, nunca éxito
   silencioso).
5. **Secuencia conservada como registro:** el orden real de los saltos queda
   guardado para proveniencia y revocación; la revocación quita **solo** la
   recomendación, jamás el recuerdo ni sus enlaces existentes.

**NO de v1 (bloqueado hasta v2 con gate propio):** escribir en `sinapsis`, subir
cualquier peso, cambiar ranking/cortical/defaults/calibración, cambiar la regla
de omisión (`destino_visible_antes`), consolidación por ciclo de sueño, tocar
cualquier métrica del prerregistro vigente.

---

## 3. Cómo se mide ANTES de integrar (congelado en plan §5–§7)

Las métricas y el banco **ya están fijados** en el plan, antes de tocar código:

- **M1 saltos totales** (llamadas `recordar` + lecturas + preguntas hasta la
  decisión correcta, por caso y brazo → Δ pareado) · **M2 primera llegada +
  canal** · **M3 aciertos (no puede bajar)** · **M4 ofertas indebidas = 0** ·
  **M5 página ordinaria idéntica = 100%** · **M6 regresión global = sin
  diferencias** · **M7 revocación limpia = 100%**.
- **Salto** = llamada de recuperación, lectura de verificación o pregunta al
  humano. **Ahorro** = `ΔM1 ≥ 1` con M3 intacto y M4 = 0 — si el destino llegó
  antes pero el total no bajó, **no hay ahorro** (entrega ≠ ahorro).
- **Banco:** 8 episodios propios (independiente del prerregistro), selección
  ciega por regla fija, + **4 controles de abstenión obligatorios**
  (intermedio compartido, otro episodio, destino ya ordinario, ruta revocada).
- **Brazos pareados:** mismo estado post-aprendizaje → dos derivados idénticos
  byte a byte → sesiones nuevas OFF (`BIORAG_RUTA_PROVISIONAL=0`) vs ON (`=1`),
  misma consulta, mismo agente, misma configuración, **sin decirle el destino
  esperado**. Contabilidad por caso: ¿llegó por ordinario o por `aporte_ruta`?
  ¿en qué llamada? ¿cuántos `recordar`/lecturas/preguntas hasta la decisión?
- **Piso de éxito (§7, aprobado por Arena):** ≥ 1 caso comparable con
  `ΔM1 ≥ 1`, M3 sin pérdida, M4 = 0, M5 = 100%, M6 sin diferencias. Umbral de
  v2 (≥ 50% de casos) **no** autoriza escribir en `sinapsis` por sí solo.
- **Criterios no se cambian después de ver resultados** (§7: no concluyente si
  banco < 8 o entorno no congelado; solo repetición con mismo banco).

---

## 4. Qué tests

**Nuevos (unitarios, TDD en Fase 1):**

1. Validación de `ruta_nodos`: ausente/null → feedback común; nodo inexistente
   → `nodo_no_disponible` + cuál falló; dormido → igual; **no mostrado en la
   sesión** → `nodo_no_mostrado`; destino dentro del array → rechazo visible
   (el destino va aparte); array vacío → error visible.
2. Recibo completo en el caso válido (`guardada_en_observacion` +
   `nodos_validados` + `declaraciones_registradas`); sin recibo no se anuncia.
3. **Cero escrituras en `sinapsis`:** conteo de filas antes/después de un
   ciclo completo de ruta → idéntico (guarda contra regresión futura).
4. Puerta 1: pista válida entrega en el primer `recordar`; pista ajena,
   consulta de otro episodio y destino ya ordinario **no** entregan.
5. Revocación: quita el aporte, conserva recuerdo y enlaces (`M7`).
6. dedup: destino en top5 ordinario → sin `aporte_ruta` duplicado (M4/M5).

**Integración (ya existentes, deben seguir verdes):**
`test_provisional_route_reader.py` (baseline 30 passed),
`test_route_phase_a.py`, `test_normal_mcp_route_detection.py`,
`test_mcp_guia_correcciones.py`.

**Dos fallos obligatorios desde el inicio** (precisión de Arena/Dennys):

- **F1 — intermedio compartido sin contraste:** dos rutas comparten un
  intermedio y la pregunta no las distingue → **ningún aporte** (abstinencia).
- **F2 — nombre sin evidencia de sesión:** un nodo nombrado en `ruta_nodos`
  sin evidencia de haber sido mostrado en esta sesión → **no se guarda la
  ruta** (`nodo_no_mostrado`). **El nombre correcto no basta para validar un
  salto.**

**Regresión (M6):** QA 921 + suite completa + ensayos §8, antes vs después.

**Harness pareado (Fase 2):** reproduce episodio → congela estado → corre OFF/ON
→ cuenta M1/M2/M3 por caso y emite la matriz `E01..E08` + controles del §10.

---

## 5. Estado de Fase 0 (baseline archivado en `scratch/fase0_baseline_20261226/`)

| Artefacto | Resultado |
|---|---|
| Commit/entorno registrados | `dc380ad` + `59588cfc`, rama `arena/8563c03b` |
| QA baseline 921 | **verde** — R@5 100.0%, R@1 93.03%, MRR 0.9566, fallos 0, FP 0/40; gate recomputado manualmente contra umbrales → OK (exit 0) |
| `ensayo_coste_primera_respuesta` | **verde** (exit 0, forma canónica de módulo) |
| `humo_rutas_confirmatorio` | **verde** (exit 0) — requirió checkout limpio + `OPENBLAS_NUM_THREADS=1` (ventana limpia con stash; árbol restaurado después) |
| Suite completa pytest | **NO verde: 1516 pasaron y 2 fallaron** (`tests/test_route_phase_a.py`) → los dos **pasaron aislados** (corrida aislada 1: 1 failed/1 passed; corrida aislada 2: 2 passed). Compatible con flake, preexistente — pero **esto no convierte la suite completa en verde** |
| `ensayo_rutas_pistas` | **NO EJECUTADO** — pide juego JSONL local que no existe (exit 2; limitación preexistente documentada en `docs/ENSAYO_RUTAS_PISTAS.md`). **No se sustituye por un caso expuesto para cerrar el número** |
| `test_provisional_route_reader` | 30 passed (registrado en plan §6.5) |

---

## 6. Lo que todavía NO se puede probar (sin adornos)

1. **Que la activación por pista entregue el destino en la práctica** — hipótesis
   de diseño; solo la decide Fase 2 con el banco congelado.
2. **Que algún caso ahorre ≥ 1 salto** — el piso de §7 puede no alcanzarse; se
   reportará como fracaso o no concluyente según §7, sin mover el arco.
3. **La suite completa NO está verde en baseline** — 1516 pasaron / 2 fallaron
   y esos dos pasan aislados (flake clasificado). M6 exige «antes = después»:
   la comparación se hará contra este baseline real, sin maquillarlo.
4. **Atribución causal** — mitigada con redacción idéntica entre brazos y estado
   byte a byte; no es prueba experimental ciega independiente (etiqueta
   «piloto, no evaluación ciega independiente» si no hay segunda persona).
5. **Ahorro en la DB viva** — todo se mide en derivados descartables; la DB viva
   no se toca.

---

## 7. Qué se pide

1. **Aprobar Fase 1** (diff acotado: parámetro + validación + activación por
   pista + recibo + tests) — el diff se muestra **antes** de medir.
2. Resolver si la salvedad de pytest (flake preexistente) y la no-ejecutabilidad
   de `ensayo_rutas_pistas` bloquean el gate de Fase 0 o se archivan como
   preexistentes documentados.
3. Confirmar §11.1 (regla de pista válida) y §11.5 (quién selecciona el banco a
   ciegas) — ya respondidas por Arena, pendientes de ejecución.

*Plan y criterios congelados el 2026-12-26 sin resultados a la vista. Cambiar
métricas, umbrales o casos después de correr invalida la corrida.*
