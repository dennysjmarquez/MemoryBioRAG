# Estrella C3 en producción: `manual_v7`, contratos Python/MCP y costo (auditoría del 06-12-2026)

**Alcance:** auditar antes de tocar. **No se cambió el comportamiento del motor:** `core/` está intacto y
`BIORAG_CANAL2_MODO=ancla_c3` sigue siendo el modo por defecto. No se tocó ninguna base viva ni se publicó nada.
La única medición con datos se hizo sobre una **copia** del snapshot de QA (`snapshots/qa_escape_qcr_20260811.db`,
SHA-256 `104dd2902aaf24c3…`), comprobando que el original no cambió. Solo se publican conteos y tiempos, sin
títulos ni contenidos. [V] = verificado con archivo y línea, prueba o medición; [D] = interpretación.

Base: HEAD `30ea559` de `arena/da3df5df-memorybiorag`.

## 1. ¿Está `manual_v7` protegido del desgaste y de la poda? Sí [V]

| Ruta | Filtro | Prueba |
|---|---|---|
| Desgaste sináptico del sueño (`consolidation.py` L511–516) | `constants.SQL_NO_ES_DEL_AGENTE` | `test_manual_v7_intocable.py::test_desgaste_sin_poda…` (nueva) |
| Poda `peso < 0,05` (`consolidation.py` L527, L529) | ídem | `test_enlaces_del_agente_intocables.py` (ya existía; cubría `manual_v7`) |
| Poda termodinámica F4 (`dmn_engine.py` L587–605), directa y llamada desde el sueño | ídem | nueva, con `TERMODINAMICA_DMN=True` |
| Hormiguita: prefiltro, cuarentena, borrar y re-pesar (`dmn_reflexion.py` L859–865, L889, L1237–1243) | `TIPOS_SINAPSIS_AGENTE` | nueva (antes solo con `manual`) |
| Refuerzo de ráfaga (`rafaga.py` L341–345) | `SQL_NO_ES_DEL_AGENTE` | — (revisado en el código) |

- **Prueba nueva:** `tests/test_manual_v7_intocable.py`, con 10 casos (los 5 parametrizados con `manual` y con
  `manual_v7`), cada uno con un control automático que sí cambia.
- **Prueba de mutación:** con `constants.py` cambiado para que deje fuera a `manual_v7` (en una copia en `/tmp`),
  fallan exactamente los 5 casos de `manual_v7`. Con el código real pasan los 10, y los 9 de la prueba anterior
  siguen pasando.
- **Conclusión:** no hacía falta tocar `consolidation.py`.

**Observación aparte, sin cambios.** El aprendizaje por feedback positivo (`synapses.py` L88–97, «LTP asintótico»
sobre las aristas del camino) **sube** el peso de cualquier arista del camino, incluidas `manual` y `manual_v7`.
No es desgaste ni poda, y viene de un acierto confirmado, pero cambia el peso de un enlace del agente. Queda
anotado por si se quiere decidir explícitamente.

## 2. Contratos de `obtener_asociaciones_enriquecidas`: Python frente a MCP [V]

Hay dos puertas:
- **El método** `SQLiteMemoryBioRAG.obtener_asociaciones_enriquecidas(…, ancla_c3=False)` (`memory_store.py`
  L553–561). Solo activa C3 con `ancla_c3=True`.
- **La función de módulo** `core.memory.synapses.obtener_asociaciones_enriquecidas(self, …,
  ordenar_candidatos=None)` (L462). No tiene parámetro `ancla_c3`; C3 entra solo si se le pasa
  `ordenar_candidatos`.

### Inventario de llamadores (rama actual)

| Llamador | Puerta | Argumentos | Resultado |
|---|---|---|---|
| `core/mcp_server/search.py` L788–792 (`recordar`) | método | según `BIORAG_CANAL2_MODO` (por defecto `ancla_c3`): `ancla_c3` → `ancla_c3=True`; `manual_estable` → `estable_por_raiz=True`; **cualquier otro valor** → sin argumentos | C3 por defecto |
| `scripts/qa_comunicaciones_200.py` L36, L161 | método | `ancla_c3=True` explícito | C3 |
| `scripts/qa_despertar_c3.py` L45 | método | `ancla_c3=True` explícito | C3 |
| `docs/…/paso2_examen_rescate/examen_rescate.py` L143–144; `h2_medicion/laboratorio_h2.py` L270–271; `h2_ciclo2/sonda_except_pass.py` L86 | método | **sin argumentos** = «lo que muestra hoy el canal 2» (histórico) | histórico, por diseño de esos estudios |
| `docs/…/ciclo_3/verificar_piso.py` L10–14 | método | **sin argumentos**: comprueba que la réplica del piso del Ciclo 3 coincide con el orden histórico de producción | histórico; **dejaría de verificar** si el valor por defecto pasara a C3 |
| `tests/test_anchor_c2.py` L30–36 | función | `consultar()` sin argumentos como **brazo histórico de control** | histórico |
| `scripts/probar_ancla_canal2.py` L84–88 | función | `medir()` sin argumentos como control histórico | histórico |
| `scripts/qa_orden_canal2.py`, `auditar_tipos_canal2.py`, `auditar_manual_oculta_c3.py`, `auditar_candidatos_canal2.py`, `qa_fuerza_vinculo_mcp.py`, `qa_peso_nacimiento_sombra.py`, `qa_pista_adicional_real.py`, `qa_torneo_memoria.py`, `qa_torneo_ampliado.py` | función | brazos explícitos (`estable_por_raiz`, `ordenar_candidatos`/`_ordenar`) y, en varios, un brazo sin argumentos como control | según el brazo |
| `docs/…/experimento_16_protocolo_ns1_sintetico/extraer.py` L68 | función | `top_vecinos=5` | histórico |

### Lectura y recomendación [D]

- **No cambiar el valor por defecto** de `ancla_c3` en `memory_store.py` ni de `ordenar_candidatos` en
  `synapses.py`:
  - en el método, cambiaría lo que miden `verificar_piso.py` y los tres estudios de laboratorio que usan «sin
    argumentos = histórico»;
  - en la función, contaminaría los brazos de control de `test_anchor_c2.py`, `probar_ancla_canal2.py` y de varios
    scripts de QA.
- La diferencia CLI/Python frente a MCP es real, pero hoy **ningún llamador de producción** fuera del MCP usa el
  método sin argumentos esperando C3.
- **Si se quiere paridad sin romper controles,** la opción menos invasiva sería una función explícita (por ejemplo,
  `argumentos_canal2_desde_entorno()`) que el MCP y quien lo necesite llamen a propósito. Los controles seguirían
  pidiendo el histórico sin argumentos. Queda como propuesta; no se implementó.
- **Hallazgo nuevo [V]:** en el MCP, un valor desconocido de `BIORAG_CANAL2_MODO` (por ejemplo, la errata
  `ancla-c3`) cae **en silencio** al orden histórico (`.get(modo, {})`, L791), sin aviso en el log. Propuesta: un
  `logger.warning` una sola vez por proceso. Toca `core/`, así que necesita OK; no se implementó.

## 3. Costo de C3 y efecto de un precorte por peso crudo [V]

**Script:** `scripts/qa_costo_precorte_c3.py`.
- Abre la copia con el motor para aplicar las migraciones, como hace el gate.
- Mide cada raíz con ≥ 6 candidatos (mínimo de 3 repeticiones).
- Simula un precorte a los K candidatos no manuales de mayor peso crudo. Lo recortado va al final.
- Añade raíces densas sintéticas **solo a la copia**.

Evidencia: `costo_precorte_c3.json`.

**Incidente de medición, corregido antes de publicar.** El snapshot tiene el esquema antiguo (sin
`sustantivos_clave_exactos`). Abierto sin migrar, C3 falla, y Canal 2 vuelve al orden histórico, con un aviso en
el log. Una primera versión del script midió ese fallback. Una segunda tenía un error propio (una variable que
tapaba la función de C3) con el mismo efecto. El script final:
- migra la copia;
- cuenta los fallos de C3;
- **aborta si el ordenador no termina en una raíz**.

En producción el motor añade la columna al abrir la base (`schema.py` L471–472), así que este fallback no se da
con bases abiertas por el motor.

### Raíces reales del snapshot (695 raíces con ≥ 6 candidatos; mediana 20, máximo 158)

| Medida | Valor |
|---|---|
| Fallos de C3 | 0 |
| Raíces donde C3 cambia el top-5 visible frente al histórico | 689 de 695 |
| Tiempo histórico por raíz (mediana) | 0,13 ms |
| Tiempo de C3 por raíz: mediana / p95 / máximo | 25 ms / 94 ms / 196 ms |
| Primera llamada en frío (carga y verificación SHA-256 de los artefactos + una raíz) | 242 ms, una vez por proceso |

| Precorte por peso crudo | Raíces donde recorta | Raíces cuyo top-5 de C3 cambia | Vecinos que C3 mostraba y se pierden |
|---|---|---|---|
| K = 25 | 272 | 164 | 296 |
| K = 50 | 90 | 54 | 78 |
| K = 100 | 15 | 7 | 8 |
| K = 250 | 0 | 0 | 0 |

### Raíces densas sintéticas (texto corto, en la copia)

| Candidatos | Histórico | C3 | C3 por candidato |
|---|---|---|---|
| 100 | 0,4 ms | 17 ms | 0,17 ms |
| 250 | 0,9 ms | 42 ms | 0,17 ms |
| 500 | 1,9 ms | 85 ms | 0,17 ms |
| 1000 | 4,6 ms | 176 ms | 0,18 ms |
| 2000 | 9,1 ms | 357 ms | 0,18 ms |
| 5000 | 24 ms | 921 ms | 0,18 ms |

### Lectura y recomendación [D]

- **El costo de C3 crece linealmente con el número de candidatos.** Con texto real es unas 7 veces mayor por
  candidato que con el sintético (~1,25 ms frente a ~0,18 ms), porque las agujas recorren contenido más
  largo. No es O(1).
- **Costo por llamada (estimación):** `recordar` pide Canal 2 para hasta `BIORAG_LIMITE_MCP` = 10 raíces, así que
  C3 añade del orden de 0,25 s típicos y alrededor de 1–2 s en el peor caso de esta base. No se midió por MCP de
  extremo a extremo.
- **No conviene un precorte por peso crudo:** con K ≤ 100 ya pierde vecinos que C3 sí mostraba (8 a 296).
  K = 250 no recorta nada en esta base, pero tampoco se puede validar aquí: ninguna raíz pasa de 158 candidatos.
- **Si hiciera falta acotar la latencia,** la vía que no cambia el orden es reducir costo, no candidatos. Por
  ejemplo, cachear por recuerdo las unidades y vectores que hoy `Rasgos` recalcula en cada llamada, con una
  invalidación correcta (ver §2 del experimento de rareza local). Cualquier tope exigiría antes medir raíces
  realmente densas.
