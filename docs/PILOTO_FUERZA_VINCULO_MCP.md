# Piloto exploratorio: Fuerza de vínculo y recuperación por MCP

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --json /tmp/qa-fuerza-mcp.json
```

Un episodio sintético en español, repetido para separar la ruta de sesión de la
ruta de comunicaciones. Las copias parten de la misma base temporal con cinco
vecinos competidores preexistentes; se ejecuta la fase real de nacimiento de
co-ocurrencia sobre entradas controladas, no todo el pipeline de consolidación.
Por brazo se comprueba que nace exactamente el mismo enlace tipado y que los
pesos preexistentes no cambian. La lectura posterior usa MCP stdio y C3 fijo.

| Ruta | Peso histórico → neuronal | Pista top‑5 | Fuente recuperada | Llamadas |
|---|---|---|---|---|
| Sesión | .50 → .90 | sí → sí | sí → sí | 2 → 2 |
| Comunicaciones | .40 → .90 | no → sí | no → sí | 3 → 2 |

El control de sesión conserva su acierto protegido. En comunicaciones la pista
entra primera y desplaza una nota distractora. En ambos brazos la política sigue
los marcadores explícitos del resumen en orden de C3, hasta dos veces tras la
consulta inicial. La traza identifica cada pista seguida, los resultados y la
fuente verificada por concepto y fragmento. No genera ni verifica una respuesta
final ni mide latencia o coste monetario. Ambos pesos neuronales llegan al tope:
no se estima aquí la distribución ni el comportamiento sin señal.

No son dos episodios independientes ni un resultado confirmatorio. La sonda
rápida del QA por defecto y el gate de 921 casos siguen separados de este piloto.
El siguiente paso es congelar episodios nuevos, incluyendo controles sin señal y
casos protegidos con competencia real por el último puesto, antes de medir
confirmación; una pérdida protegida no se compensa con ganancias agregadas.
