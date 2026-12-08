# Replay cortical en sombra

```sh
OPENBLAS_NUM_THREADS=1 python scripts/experimentos/medir_neurona_cortical.py \
  --db /ruta/memoria.db --cases /ruta/casos.json > informe.json
```

Usar el entorno Python de BioRAG. El origen se abre en solo lectura y se congela con `sqlite3.backup`. Cada consulta base recibe su propia copia del corpus, y el injerto se enseña en otra copia. No subir el JSON ni el informe a Git si contienen datos privados. El informe incluye IDs.

Formato: lista de objetos como el siguiente (valores ilustrativos, no evidencia real):

```json
[
  {
    "target": "incidente_confirmado",
    "train": {"text": "formulación que falló", "context": "contexto disponible entonces", "anchors": ["recuerdo_previo"]},
    "heldout": {"text": "otra formulación de evaluación", "context": "contexto disponible en esa evaluación"},
    "hard_negatives": ["distractor_confirmado"],
    "negatives": [{"text": "consulta parecida que no busca incidente_confirmado"}]
  }
]
```

`context` y `anchors` son opcionales. Los anchors son IDs ya conocidos al consultar, no inferidos desde el objetivo. `target` y `hard_negatives` deben ser IDs activos. Verificar por fuera del script que el objetivo es correcto, los distractores no son respuestas válidas y la consulta reservada no repite la pista clave ni filtra la respuesta por el contexto. El script rechaza textos de entrenamiento y evaluación con la misma secuencia de tokens, pero no certifica independencia semántica. `train_diagnostic` permite auditar el supuesto fallo original; no entra en el conteo de rescates.

## Qué compara

- Motor base: `buscar_por_frase` con parámetros normales y límite 5. Pool observado: `last_todos` más top 5.
- Brazo A: overlay contextual del piloto con frase enseñada y pista adicional del contenido. Reporta propuestas propias; no cambia el ranking del motor.
- Modelo: scorer lineal de trigramas con cuatro señales: consulta y contexto frente a la firma (`concepto`, `sinonimos`, `sustantivos_clave`) y frente al contenido, por separado. Fase A: margen firma↔contenido del mismo nodo contra candidatos negativos de una ventana determinista de hasta ocho nodos, excluyendo objetivos registrados de esa fase. Los negativos de preentrenamiento son aproximados, no confirmados. Fase B: ajuste por margen con `train` y `hard_negatives` confirmados. Umbral fijo .05. `anchors` se conserva en el formato, pero el scorer actual no lo usa. Las rutas PPMI, ejes y grafo quedan congeladas en `e0d9dad`; no se ejecutan en esta ronda.

`exclusive` exige objetivo en top 5 del modelo, ausente del pool base y de las propuestas del injerto. `top5_rescue` exige objetivo en pool base pero fuera del top 5 base, y presente en el top 5 de sombra; no implica que se amplió el pool. La contaminación resumida mide el objetivo prohibido por cada negativo, no juzga si todos los demás resultados son pertinentes. Para auditar esas otras propuestas, revisar los IDs completos del informe. Los top 5 de sombra son independientes, no una fusión con producción.

Se vuelve a construir y entrenar con dos extensiones separadas: 32 nodos con texto ajeno y 32 nodos que repiten textos de entrenamiento. Las aristas del relleno son internas a cada extensión. La colisión es de contenido, no enseñanza de 32 aliases nuevos. El informe contiene cambios de top 5 del modelo, filas inspeccionadas, mediciones de tiempo y ticks aproximados de VM del SQL base. El informe incluye pares y pesos de ambas fases. El relleno entra también al preentrenamiento: cero cambios de top 5 es un criterio a verificar y no una garantía. El scoring es exhaustivo, así que inspeccionar más filas al crecer el corpus es esperable y **no pasa una exigencia de trabajo invariante**. Todavía no se prueba LSH/SDM ni se afirma una mejora real.
