# Neurona Sináptica Estrella — canal 2 de BioRAG

![Anatomía de C3: 17 entradas, puntaje lineal y corte a cinco vecinos](../imagenes/anatomia_c3_canal2.svg)

## Por qué se creó

El grafo de BioRAG ya permite saltar entre recuerdos sin C3. El problema es que el agente solo ve unos pocos vecinos: un vínculo fuerte puede no aportar nada nuevo y una pista discreta puede quedar fuera. C3 aprende a combinar señales para hacer visible esa pista **antes de cortar la lista**. No crea aristas, no sustituye la búsqueda principal ni decide qué respuesta es verdadera. El agente toma la pista, reformula y verifica contra la fuente.

### No confundir con la neurona del canal 1

Esta es la ilustración original del **reordenador de resultados principales**. Sus 29 entradas, seis ocultas y corrección residual no describen C3. La imagen adjunta coincide byte por byte con el archivo existente del repositorio.

![Anatomía original: 29 señales, seis ocultas y una corrección del canal 1](../imagenes/anatomia_neurona.png)

## Tres nombres, tres funciones

| Nombre corto | Función | Estado |
|---|---|---|
| Ranking (canal 1) | Reordena los resultados principales de búsqueda. | Integrada en el motor; su actuación depende de su configuración y campeón. |
| Estrella C3 (canal 2) | Ordena los vecinos que ya existen para mostrar pistas al agente. | Activa por defecto en esta rama. |
| Fuerza de vínculo | Puntúa qué relación tienen dos recuerdos (`core/neurona_asociativa.py`). | Activa por defecto solo para el peso de nacimiento de coocurrencias nuevas al consolidar. No es C3. |

Al consolidar, se consulta a Fuerza de vínculo solo después de que la regla
existente haya decidido crear una arista de coocurrencia. El peso propuesto se
limita a 0,90, el techo que ya utiliza su refuerzo. Si no hay propuesta válida,
se conserva el peso histórico de la ruta. `BIORAG_NEURONA_ASOCIATIVA=0` desactiva
esta delegación para nacimientos futuros; no repesa enlaces existentes. No se
consulta a Fuerza de vínculo desde `recordar`.

## Anatomía exacta de C3

- **9 entradas one-hot de tipo:** `sinonimo_explicito`, `co_semantica`, `latente_confirmada`, `co_ocurrencia`, `co_nombre`, `legacy_csv`, `test`, `pmi_hebbiano` y `_otro`.
- **1 entrada de fuerza:** peso crudo de la arista, sin el redondeo de presentación.
- **7 agujas congeladas:**

| Aguja | Qué mide entre la raíz y el vecino |
|---|---|
| `C_tfidf` | Coseno de concepto y contenido, ponderado por rareza congelada. |
| `R_max` | Rareza de la unidad compartida más distintiva. |
| `R_pistas` | Señal saturada de las otras unidades compartidas, excluyendo la más rara. |
| `X_r0_max` | Mayor cobertura direccional de sustantivos clave en el texto del otro recuerdo. |
| `X_r0_min` | Menor cobertura direccional: exige señal en ambos sentidos. |
| `S_tem_idf` | Solapamiento temático ponderado por rareza de las dimensiones. |
| `B_r0` | Mejor cobertura direccional de puentes del otro recuerdo. |

Las 17 entradas se normalizan con `mu` y `sd` congeladas. La puntuación es `w · ((x − mu) / sd)`: **sin capa oculta y con ε = 0**. `Syn_cruzado` no es una columna del modelo congelado. Los sinónimos sí participan en otras agujas. El modelo no recibe la pregunta original.

La integración toma vecinos activos, con peso mínimo `0.50`, deduplica por raíz y aplica el orden aprendido antes del corte. `manual` y `manual_v7` conservan prioridad; se muestran hasta cinco vecinos y hasta dos `sinonimo_explicito`. Si no puede hidratar o puntuar los rasgos, el canal 2 completo de esa respuesta vuelve al orden histórico. `asociados:false` omite este orden.

## Cómo se entrenó

El [artefacto congelado](paso3_agujas/ciclo_3/pesos_congelados_ciclo3.json) registra **1.507 raíces de entrenamiento** de Estudio ∪ Validación en bases de control: 375 en español (`es`), 240 en inglés (`en`), 585 en japonés (`ja`) y 307 en chino (`zh`). Configuración: semilla 2711, 300 pasos, tasa 0,03, L2 0,001, cinco pliegues agrupados por idioma/documento y hasta 100 candidatos por raíz en el entrenamiento. En servicio no se vuelve a estimar la rareza, la normalización ni los pesos. No se usó la base privada para entrenar. Véanse [resultados de Ciclo 3](paso3_agujas/ciclo_3/RESULTADOS_CICLO_3.md) y [auditoría de 4A.3](paso4_neurona/NOTA_AUDITORIA_4A3.md) para los experimentos posteriores, distintos de esta integración. El Paso 4 (retador residual sobre el ancla) [se cerró como R2](paso4_neurona/CIERRE_PASO4.md): ningún retador pasó la selección, así que se sirve el ancla congelada sola.

Rareza local (DEV, en sombra, sin activar): un experimento probó a sustituir la tabla congelada `rareza_EV.json` por una rareza calculada sobre la propia base. Confirmó que los términos frecuentes de la base que no están en la tabla congelada entierran pistas raras. Aun así, falló el criterio de costo fijado de antemano, así que C3 sigue sin cambios. Ver [resultados](rareza_local/RESULTADOS_RAREZA_LOCAL.md).

## Operación y evidencia

`BIORAG_CANAL2_MODO=ancla_c3` es el predeterminado en esta rama. `historico` desactiva C3 y `manual_estable` es un control sin inferencia. Reiniciar el MCP tras configurar el modo en su entorno; véase [`.env.example`](../../../.env.example).

```sh
python -m pytest -q tests/test_anchor_c2.py tests/test_mcp_canal_stdio.py tests/test_qa_intuicion_asociaciones_e1.py
python scripts/qa_pista_reformulacion_c2.py --competencia
./scripts/run_qa_suite.sh --canal2
```

En el episodio sintético con competidores, C3 verificó en dos llamadas donde histórico y manual estable no verificaron dentro de tres. En un nuevo episodio sintético, C3 verificó 2/2 en cinco llamadas totales frente a 1/2 en seis del histórico. También existe un caso en el que C3 gana una pregunta y pierde otra sobre la misma raíz. Estos son resultados de laboratorio, **no equivalen a una certificación de producción, generalización lingüística o superioridad externa**. La QA canónica y la evaluación confirmatoria del canal 2 son controles separados.

El rescate histórico cuando una pista no verifica la respuesta, y la selección guiada por la pregunta, siguen como experimentos separados. Una variante no puede perder aciertos del top-5 de C3 en los casos pareados de protección. Véase el [protocolo de comparación](../../PROTOCOLO_COMPARACION_MEMORIA_ASOCIATIVA.md).

## Auditoría de agujas y tipos

- `python scripts/auditar_agujas_canal2.py`: ablación de una señal a la vez,
  neutralizando su contribución estandarizada sin reentrenar. En 27 casos ES,
  omitir `R_pistas` causó tres salidas del top-5 (MRR@5 0,889 → 0,778);
  omitir `X_r0_max` produjo dos entradas y ninguna salida, pero un acierto
  de rango 1 se perdió (MRR@5 0,889 → 0,944). Omitir `C_tfidf` perdió un
  acierto de rango 1 y ninguno de top-5. En los nueve casos EN, ningún puesto
  del objetivo cambió. No generalizar a otros corpus ni modificar C3 con esto.
- `python scripts/auditar_tipos_canal2.py`: el snapshot oficial, leído en solo
  lectura, contiene una fila `test`, 566 `manual` y 13 `manual_v7` entre las
  aristas de peso ≥ 0,50 con al menos un extremo activo, antes de deduplicar.
  Es un inventario de aristas, no frecuencia de exposición a agentes. Una
  sonda sintética confirma que `test` y un tipo desconocido pueden mostrarse,
  y que cinco aristas manuales pueden desplazar una pista que el puntaje
  simulado pondría primera. No se alteraron los filtros ni el grafo real.
