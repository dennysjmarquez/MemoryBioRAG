# Margen cortical: documento entero frente a pasaje

Reproducir: `OPENBLAS_NUM_THREADS=1 python scripts/experimentos/diagnosticar_agujas_corticales.py --docs`.

Seis preguntas de desarrollo sobre documentación del repositorio, no el banco
privado. Se puntúa exhaustivamente para aislar el puntuador de la preselección.
La variante de pasajes usa ventanas de 80 palabras con paso de 40 y exige que las
dos señales de contenido provengan de la misma ventana. No se reajustan pesos.
El JSON registra cada caso, la lista ordenada de valores y min/mediana/max. El
mejor otro es un competidor sin etiqueta, distinto del señuelo explícito.

| Grupo | Entero: min / mediana / max | Pasaje: min / mediana / max |
|--|--|--|
| Objetivo | -.0129 / -.0001 / .0086 | -.0122 / .0006 / .0087 |
| Señuelo etiquetado | -.0076 / -.0004 / .0079 | -.0059 / -.0004 / .0092 |
| Mejor otro | .0119 / .0231 / .0322 | .0120 / .0232 / .0384 |
| Máximo en negativos | .0183 / .0236 / .0338 | .0186 / .0231 / .0335 |
| Margen frente al señuelo | -.0143 / -.0014 / .0142 | -.0152 / -.0007 / .0127 |
| Margen frente al mejor otro | -.0387 / -.0203 / -.0144 | -.0445 / -.0197 / -.0148 |

Ningún objetivo gana frente al mejor competidor. La variante de pasajes no abre
una separación utilizable. Bajar un umbral global no invierte los órdenes.
Esto limita los pesos y las señales probados; no prueba que todo reentrenamiento
sea matemáticamente inútil. Primero demostrar señal con negativos y luego validar
con casos distintos. Este diagnóstico exhaustivo no se cablea al buscador.

En el respaldo real (`3bbe419`), se aprendieron 2/4 episodios y las dos rutas
recuperaron objetivos en la consulta reservada; después de revocar quedaron
0 rutas activas y 0 sugerencias confirmadas de esos objetivos. La vía cortical
sin rutas obtuvo 0/5. Es evidencia a favor de priorizar las rutas, no una
medición nueva del ranking en la DB operativa. Para comparar con la competencia
actual, usar una copia consistente reciente de la DB operativa y un banco nuevo;
no entrenar con los casos ya expuestos ni probar cambios en la DB viva.

## Qué escala se midió

Los tres caminos calculan `matrix @ weights` (cuatro Jaccard de trigramas
entre consulta/contexto y firma/contenido), sin normalización posterior a
probabilidad. Comparten forma, **no calibración ni pesos**:

- Diagnóstico `--docs`: `pretrain(set())` de cinco épocas con pares propios del
  corpus de documentación, sin ajuste supervisado. Entero y pasajes comparten
  ese vector; la tabla solo describe ese modelo y banco.
- MCP cortical del candidato: también `pretrain(set())`, sobre el corpus activo
  de la propia DB después de la guardia de copias. Su vector depende de la DB.
  Usa la salida cruda `scored` y aplica `score > .30`; no consume el `top` de
  `BoundedIndex.search`, que usa `MIN_SCORE=.05`.
- Replay híbrido calibrado: preentrenamiento con la cohorte de desarrollo, sin
  los objetivos declarados, seguido de `fit(..., initial=initial)` con pares
  supervisados de entrenamiento. El umbral `.30` corresponde a ese ensayo,
  no está recalibrado para los pesos solo preentrenados de MCP. El diagnóstico
  de documentación no demuestra que ambos modelos tengan la misma escala.

En documentación incluso el máximo quedó bajo `.05` y `.30`: con esos pesos
ningún candidato supera ninguno de los cortes. Eso explica el cero absoluto,
pero no explica el orden. Multiplicar todos los puntajes por una constante
positiva tampoco cambia que el margen de los seis objetivos frente a su mejor
competidor **dentro de la misma consulta** sea negativo. Esa es la evidencia
contra un arreglo solo de escala o de umbral. No se usan máximos de negativas
contra máximos de positivas para sostener esa conclusión. Se congela la
inversión en esos pesos hasta demostrar una señal que separe.
