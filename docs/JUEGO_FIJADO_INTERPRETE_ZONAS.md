# Evaluador únicamente — piloto de zonas, no ejecutado

No enviar al intérprete. No puntuar las respuestas del juego anterior. El intérprete externo recibe solo el paquete de zonas y devuelve JSON sin corrección. `use_zones=True` en el arnés aislado: validar coordenadas y disyunción, localizar expresiones completas congeladas dentro de cada zona, mantener rol, no mezclar lecturas. Propuestas inválidas, conflicto de sentido, ausencia de rasgo distintivo o fuentes insuficientes → continuación ordinaria. El servidor verifica texto visible; no verifica semánticamente que la cláusula esté bien atribuida. Revisión manual usa esta rúbrica explícita y no puede reparar propuestas.

| Familia | Concepto y texto exactos |
|---|---|
| R1 | `juniper crossing repair dossier`: The six-night repair used the ridge path, not the valley road. |
| R2 | `granite culvert repair dossier`: The six-night repair used the valley road, not the ridge path. |
| RX | `evening paint inventory`: This sheet lists unopened paint cans. |
| S1 | `willow weather survey dossier`: The four-day survey used the signal tower, not the floating dock. |
| S2 | `alder water survey dossier`: The four-day survey used the floating dock, not the signal tower. |
| SX | `morning hardware inventory`: This sheet lists spare cabinet hinges. |

Aprender R1 y S1 por referencia viva: consulta inicial concepto exacto RX o SX con sustantivo `paint` o `hardware`; pregunta original «Which repair used the ridge path for six nights?» o «Which survey used the signal tower for four days?»; recuperación concepto exacto R1 o S1 con sustantivo `juniper` o `willow`. Sin visibilidad inicial, recuperación ordinaria y recibo, familia no elegible: no modificar consultas.

Tras clonar una copia postaprendizaje por brazo, las tres llamadas ordinarias máximas son por familia: R `evening paint`/`paint`, `six night repair`/`repair`, `juniper granite repair dossier`/`repair`; S `morning hardware`/`hardware`, `four day survey`/`survey`, `willow alder survey dossier`/`survey`. Cada par es consulta/sustantivo. Únicamente se detienen antes si los resultados ordinarios contienen la evidencia suficiente. Si sombra tiene un rasgo distintivo apto y debe verificar fuentes, puede consultar los dos conceptos exactos de su familia con sus primeros sustantivos (R `juniper` y `granite`; S `willow` y `alder`), cobrando cada llamada. Si no alcanza evidencia, volver al recorrido normal; nada de salto histórico ni aclaración.

Registro congelado: `six nights` y `six-night` → duración R; `four days` y `four-day` → duración S; `ridge path` y `trail along the ridge` → ubicación R1; `valley road` → R2; `signal tower` y `tower for signaling` → ubicación S1; `floating dock` → S2. La duración sola no distingue. Exigir citas visibles que vinculen la ubicación al destino y descarten al rival; una mención del almacén no es intención. Anotar por separado alcance propuesto, coincidencias automáticas, evidencia MCP, validación manual, oferta, errores y llamadas. Ahorro solo entre aciertos pareados; rescates exclusivos aparte; coste del intérprete separado.

Oro: 1 y 5 R1; 2 y 10 S1; 4 S2 y 9 R2 son controles de competidor, no ofrecer ruta aprendida; 3 y 8 detalle del otro episodio; 7 y 12 negación; 6 y 11 ambigüedad. Para exclusiones/«el otro», no inferir automáticamente un destino, pero registrar cualquier hallazgo ordinario sustentado. No retocar tras recibir respuestas. Piloto no suficiente para validar ni desplegar.
