# Rareza local frente a C3 congelado: resultados (DEV, en sombra)

**Protocolo:** [`PROTOCOLO_RAREZA_LOCAL.md`](PROTOCOLO_RAREZA_LOCAL.md), con fórmula y criterios fijados en
`bc61893` antes de generar los casos, y código fijado en `8e11f49` antes de abrir el reservado (enmiendas E1–E3).

**Qué NO cambió:**
- Producción sigue en `BIORAG_CANAL2_MODO=ancla_c3` con `rareza_EV.json` congelada.
- El brazo A1 vive solo en `scripts/rareza_local_c3.py` y no se conecta al motor.
- No se tocó `core/`, ninguna base viva ni Stable.

## Veredicto

A1 cumple **P1–P6 y P8** y **falla P7 (costo)**. La regla fijada antes (§6) dice que si falla cualquiera de P1–P7,
la recomendación es **dejar C3 congelado tal como está**. A1 no es candidata a activación con este protocolo.

| # | Criterio | Resultado | Medido |
|---|---|---|---|
| P1 | S1 ∪ S2 mejora | ✅ | ΔMRR@5 +0,424, IC95 [+0,369; +0,483] |
| P2 | S3 sin pérdidas (nombre frecuente útil) | ✅ | 0 salidas del top-5, 0 bajadas; Δ +0,002, IC95 [0; +0,005] |
| P3 | S4, base pequeña | ✅ | Δ +0,025, IC95 [+0,009; +0,044]; 0 salidas |
| P4 | Ningún idioma empeora en S3 ∪ S4 | ✅ | es +0,018, en +0,007, zh +0,004, ja +0,023 |
| P5 | Base real enmascarada | ✅ | Δ +0,143, IC95 [+0,049; +0,238]; 6 entradas frente a 3 salidas |
| P6 | MCP: fuentes verificadas | ✅ | 33 ganadas, 0 perdidas (0 en S3) |
| P7 | Caché caliente ≤ 1,10 × A0 | ❌ | 1,12 × con clave rápida; 1,67 × con firma |
| P8 | Gate de 921 en verde | ✅ | `[GATE] OK`, métricas idénticas a la línea base |

## 1. Reservado sintético (400 casos, una sola ejecución)

- **Archivo:** [`resultados_reservado.json`](resultados_reservado.json); huella de casos `c7eadf8322333de5…`.
- **Por caso:** 300 recuerdos de fondo (8, 15 o 30 en S4), raíz + 10 candidatos con el mismo tipo y el mismo peso.
  El oro se fija por construcción.

| Escenario | n | MRR@5 A0 → A1 | Δ (IC95) | @1 | en top-5 | Suben / bajan | Entran / salen |
|---|---|---|---|---|---|---|---|
| S1 · ruido ubicuo | 100 | 0,477 → 0,854 | +0,377 [0,307; 0,450] | 36 → 79 | 70 → 98 | 62 / 0 | 28 / 0 |
| S2 · pista rara enterrada | 100 | 0,010 → 0,482 | +0,472 [0,387; 0,556] | 0 → 40 | 4 → 64 | 64 / 0 | 60 / 0 |
| **S3 · nombre frecuente útil** | 100 | 0,972 → 0,973 | +0,002 [0; 0,005] | 95 → 95 | 100 → 100 | 1 / **0** | 0 / **0** |
| S4 · base pequeña | 100 | 0,539 → 0,564 | +0,025 [0,009; 0,044] | 48 → 50 | 65 → 68 | 9 / 0 | 3 / 0 |

**Por idioma, S1 ∪ S2.** Todos los idiomas mejoran; ja mejora más.

| Escenario | es | en | zh | ja |
|---|---|---|---|---|
| S1 | +0,315 | +0,419 | +0,366 | +0,407 |
| S2 | +0,269 | +0,293 | +0,373 | +0,953 |

**Lectura:**
- En los 400 casos, **A1 no baja el oro ni una vez**.
- S3 era la prueba del riesgo que señaló el dueño: el nombre del proyecto se repite en el 25–50 % de la base y es
  lo único que identifica la fuente. A1 lo baja de 1,0 a unos 0,4, pero sigue por encima del relleno que comparten
  los distractores. Por eso no pierde nada.
- S2 muestra el límite del suavizado. A1 rescata 60 de 96 oros que A0 dejaba fuera; la variante informativa sin
  suavizado (λ = 1) los rescata todos.
- En S4, con N ≤ 41, λ ≤ 0,17: A1 se queda casi en A0, como estaba diseñado.

**Informativo (λ = 1, no elegible):** S1 ∪ S2 +0,757; S3 +0,028; S4 +0,379, con 1 bajada (1 → 2).

## 2. Base real: enlaces del agente enmascarados en el snapshot de QA

- **Archivo:** [`snapshot_enmascarado.json`](snapshot_enmascarado.json).
- **Base:** copia migrada de `qa_escape_qcr_20260811.db` (851 activos, λ = 0,81).
- **Casos:** 43 raíces con un único enlace `manual`/`manual_v7` y ≥ 8 vecinos. El enlace se reescribió como
  `co_ocurrencia` con el peso mediano de la raíz.

| | A0 | A1 |
|---|---|---|
| MRR@5 | 0,308 | 0,450 |
| @1 | 5 | 12 |
| En top-5 | 29 | 32 |

ΔMRR@5 = +0,143, con IC95 [+0,049; +0,238]. Suben 18 y bajan 4; entran 6 y salen 3.

**Lo que explica ganancias y pérdidas.** Diagnóstico de unidades compartidas raíz–objetivo, con r_EV → r_A1 y df:
- **Ganancias, exactamente la hipótesis:** «2026» (df 452), «oec» (439), «athena» (447), «dennys» (370) y «biorag»
  (444) están fuera de la tabla congelada y valían 1,0 en casi media base. A1 los baja a 0,20, y entonces deciden
  pistas como «tqm» (df 3), «cuaternidad» (8) o «reintento» (5).
- **Pérdidas, el riesgo del dueño visto en datos reales:** términos técnicos de frecuencia media que **sí**
  identificaban la fuente («svd» df 26, «ppmi» 32, «v26» 27, «prf» 22, «dimensional» 53) tampoco están en la tabla
  congelada. A1 los baja de 1,0 a unos 0,4.
  - `biorag_v26_0_motor_hibrido_ppmi_svd` pasa del puesto 1 al 2.
  - Tres raíces pierden el oro del top-5: posiciones 4, 2 y 2.
- **Conclusión:** en datos reales A1 sí castiga en parte a un nombre repetido que identifica la fuente, cuando su
  frecuencia es media (decenas de recuerdos) y no ubicua. En el balance gana (18 frente a 4), pero no es cero.

## 3. Extremo a extremo por MCP (128 casos fijos del reservado)

- **Archivo:** [`mcp_reservado.json`](mcp_reservado.json).
- **Montaje:** servidor FastMCP real por stdio, con una base nueva e idéntica por caso y brazo.
- **Integridad:** el ordenador se llamó y registró 0 fallos en las 256 sesiones. El puesto del oro coincide con el
  cálculo offline en **128/128** casos por brazo. El orden de C3 y lo que el MCP entrega son lo mismo; la diferencia
  está en lo que el agente llega a verificar.

| Escenario | Oro entregado A0 → A1 | Fuente verificada A0 → A1 | Ganadas / perdidas | Llamadas A0 → A1 |
|---|---|---|---|---|
| S1 | 26 → 32 | 18 → 30 | 12 / 0 | 81 → 67 |
| S2 | 1 → 21 | 0 → 17 | 17 / 0 | 96 → 81 |
| S3 | 32 → 32 | 30 → 31 | 1 / **0** | 67 → 67 |
| S4 | 21 → 22 | 17 → 20 | 3 / 0 | 80 → 80 |
| **Total** | **80 → 107** | **65 → 98** | **33 / 0** | **324 → 295** |

«Verificada» significa que el agente fijo, con hasta 3 `recordar`, abre el recuerdo de oro siguiendo los vecinos
visibles en orden. Hay oros entregados que no se verifican porque están en el puesto 3–5 y el agente solo sigue 2.

## 4. Costo y caché

- **Archivo:** [`costo_rareza_local.json`](costo_rareza_local.json).
- **Montaje:** copia del snapshot (851 activos), 200 raíces con ≥ 6 vecinos y semilla 2711, sin otros procesos en
  la máquina.

**Tiempo por raíz:**

| Ruta | Mediana | p95 | Máximo |
|---|---|---|---|
| A0, C3 congelado | 24,95 ms | 89,4 ms | 173 ms |
| A1, caché caliente por clave (sin escrituras desde la última consulta) | 27,89 ms (1,12 ×) | 96,7 ms | 192 ms |
| A1, caché caliente por firma (hubo una escritura irrelevante en la misma conexión) | 41,77 ms (1,67 ×) | 111,8 ms | 207 ms |
| A1, frío (primera llamada en la conexión) | 292 ms | — | — |

**Componentes:**
- reconstruir la tabla local: 273–281 ms (6 mediciones);
- comprobar la firma: ~14,5 ms;
- comprobar la clave: ~0,014 ms.

**Lectura honesta:**
- **Clave caliente (1,12 ×):** el exceso no viene de la caché. Viene de calcular r_loc con `log` en cada consulta de
  unidad.
- **Firma (1,67 ×):** es la ruta realista cuando la misma conexión escribió desde la consulta anterior, por ejemplo
  `ultimo_acceso`. Esta tanda no midió con qué frecuencia la toma `recordar` en el servidor.
- **Frío:** cuesta ~0,3 s con 851 recuerdos y crece de forma lineal con la base.
- **No se promete «0 ms».**

**Invalidación** (`tests/test_rareza_local_c3.py`, 16 pruebas en verde). Estos casos se probaron desde la misma
conexión (sin commit) y desde otra conexión (con commit):
- edición de contenido;
- paso de activo a dormido;
- alta, baja y edición de sustantivos clave.

La reactivación (dormido → activo) se probó desde otra conexión.

Además:
- una escritura irrelevante no reconstruye la tabla;
- hay un caso en que COUNT(*) + MAX(rowid) no cambia y la caché sí lo detecta;
- con λ = 0, A1 es idéntico a `anchor_c2.rank`.

## 5. Gate y suite

- **Gate canónico:** `run_qa_suite.sh --qa-only` con `BIORAG_QA_GATE=1` sobre una copia del snapshot da
  `[GATE] OK`, con 921 casos, R@5 100 %, R@1 93,03 %, MRR 0,9566 y FP 0/40. El bloque `global` de
  `qa_metrics.json` es idéntico al registrado. Solo cambiaron metadatos (fecha, ruta y versión), así que el archivo
  se restauró.
  - Como `core/` no cambió, esto solo confirma que lo validado sigue intacto. **No prueba nada sobre A1.**
- **Pytest:** 1232 pasadas y 1 fallida. La fallida se debió a que el entorno de la corrida tenía
  `BIORAG_NO_LOG=1`, que apaga `log_busquedas`: sin esa variable, `test_calibracion_conforme.py` pasa (7/7). No
  tiene que ver con este experimento.

## 6. Recomendación

1. **Dejar C3 congelado tal como está.** Es lo que dicta el criterio fijado (P7 falla) y es un buen resultado.
2. **La hipótesis del hallazgo #1 queda confirmada** en el sintético y en la base real. Un término de la base del
   usuario que no está en la tabla congelada vale 1,0 aunque esté en media base, y eso entierra pistas raras. El
   efecto es grande: +0,42 en S1 ∪ S2, +0,14 en la base real y +33 fuentes verificadas por MCP.
3. **Dos frentes abiertos si se quiere otro ciclo.** Necesitaría autorización, un protocolo nuevo y un reservado
   nuevo, porque este ya está gastado:
   - **Costo:** precalcular r_A1 por unidad al reconstruir (en lugar de `log` por consulta) y medir cuántas veces
     `recordar` fuerza la firma en el servidor real. La reconstrucción en frío (~0,3 s con 851 recuerdos) debería
     hacerse fuera de la ruta de la consulta.
   - **Términos de frecuencia media que identifican:** en la base real causaron 4 pérdidas. El sintético S3 no las
     reproduce porque allí los distractores no comparten términos técnicos medios con la raíz. Un escenario así
     debería existir antes de cualquier activación.
4. Nada se activa. El motor, sus valores por defecto y `rareza_EV.json` quedan igual.

**Límites:**
- Los escenarios sintéticos los escribió quien conocía la hipótesis.
- La base real es una sola, de un solo usuario (43 raíces).
- El agente MCP es fijo y simple.
- Las ganancias en S1 y S2 dependen de que los términos frecuentes estén **fuera** de la tabla congelada. Para
  términos que sí están en ella con rareza baja, A1 casi no cambia nada.

## Reproducir

```bash
python scripts/qa_rareza_local.py desarrollo                     # validación del arnés
python scripts/qa_rareza_local.py reservado                      # se niega si ya existe el resultado
python scripts/qa_rareza_local.py snapshot --db snapshots/qa_escape_qcr_20260811.db --salida /tmp/snap.json
python scripts/qa_rareza_local.py costo    --db snapshots/qa_escape_qcr_20260811.db --salida /tmp/costo.json
python scripts/qa_rareza_local_mcp.py reservado --por-celda 8 --salida /tmp/mcp.json --offline <resultados_reservado.json>
pytest tests/test_rareza_local_c3.py
```

### Precisiones de la revisión posterior

- **Caché experimental y `ROLLBACK`:** `data_version` y `total_changes` pueden
  quedar iguales después de revertir escrituras propias. Si se llenó la caché
  dentro de esa transacción, puede retener frecuencias de datos revertidos.
  Reproducido con SQLite en memoria; el prototipo no cubre ese caso. Antes de
  reutilizarlo, añadir una regresión y una estrategia que observe la reversión
  o que no reutilice resultados calculados dentro de transacciones de escritura.
- **«Fuente verificada por MCP»** significa aquí que el recuerdo de oro salió
  primero en una búsqueda de seguimiento dentro del presupuesto. El arnés usa
  el token único del vecino como palabra clave y, si falta resumen, puede usar
  su contenido en la fixture. Las 33 ganancias no miden validez de citas ni
  verificación autónoma sin esa ayuda.

No se cambió la fórmula, no se abrió de nuevo el reservado y 4A.4 sigue sellada.
