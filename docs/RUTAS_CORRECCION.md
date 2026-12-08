# Trabajo 2: rutas confirmadas en sombra

```sh
OPENBLAS_NUM_THREADS=1 python scripts/experimentos/medir_rutas_correccion.py \
  --db /ruta/respaldo.db --cases /ruta/privada/rutas.json > informe-rutas.json
```

```json
[
  {"target":"episodio1", "split":"taught",
   "train":{"text":"consulta que falló","context":"pista previa"},
   "success":"formulación posterior cuyo resultado se confirmó",
   "hard_negatives":["id_distractor_confirmado"],
   "heldout":{"text":"tercera formulación reservada","context":"pista disponible al consultar"},
   "negatives":[{"text":"consulta cercana de otro episodio","context":"pista distinta"}]},
  {"target":"episodio2", "split":"unseen",
   "heldout":{"text":"consulta reservada"}, "negatives":[{"text":"consulta cercana"}]}
]
```

IDs únicos y activos. Confirmar localmente el destino de `success` y los negativos; el script no verifica afirmaciones humanas. No publicar los casos ni el informe privado. `unseen` se excluye del ajuste y no crea rutas; esta primera variante apunta a IDs enseñados, de modo que cualquier acierto en un no enseñado puede venir de la preselección léxica y no demuestra transferencia de la ruta.

Motor nativo en su configuración habitual como control, sin un límite artificial de trabajo SQL. Los otros tres brazos conservan su página y comparan sobre el **mismo máximo adicional** de 32 sondas, 256 entradas y 64 evaluaciones, no un presupuesto acumulado entre brazos. Firma+trigramas usa todo el techo; alias y ruta reservan 8/64/16 y dejan 24/192/48 al mismo selector híbrido. Una evaluación de corrección cuenta incluso si el contexto la rechaza. Se reporta por separado latencia nativa y adicional. Cada variante se reconstruye sobre D y sobre D con 32 distractores sin relación. Esta prueba no certifica invariancia con colisiones. Las sugerencias no se convierten en confirmaciones ni desplazan una página pública llena.

El alias exige la frase fallida completa más contexto; la ruta registra la formulación exitosa confirmada además de la fallida y permite coincidencias parciales por palabras completas, siempre con una pista separada de contexto. **No es una red semántica ni cruza si no coincide ninguna palabra de ambas formulaciones.** El informe declara palabras y trigramas compartidos con ambas, solapamiento del contexto, y qué fuente y pistas abrieron cada ruta. Así se distingue una nueva ruta al ID frente a la consulta fallida de reutilizar vocabulario del éxito confirmado. Leer `summary` por split y brazo; `outside_raw_pool` mide propuestas suplementarias, no nuevos aciertos del top 5. Si `outside_raw_cases` es cero, el cruce no se evaluó.
