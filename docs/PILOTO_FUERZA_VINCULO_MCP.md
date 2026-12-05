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

## Primera corrida con casos congelados

[Protocolo y reproducción](../scripts/fixtures/fuerza_vinculo/README.md) fijados
antes de correr (`831a295`). [Trazas completas](../scripts/fixtures/fuerza_vinculo/resultado.json).

| Caso de sesión | Agujas | Peso histórico → neuronal | Puesto de la pista gold | Fuente | Llamadas |
|---|---|---|---|---|---|
| Liravia | 5 ceros | .500 → .634 | 1 → 1 | sí → sí | 2 → 2 |
| Ordelia | 5 ceros | .500 → .634 | fuera → fuera | no → no | 3 → 3 |

Mismos nacimientos tipados y pesos preexistentes intactos; sin cruces de .50,
saturación ni entradas o salidas de top‑5. La neurona **sí cambia el peso con
las cinco agujas a cero**: .634 no es un fallback al histórico. No se observó
una ganancia de fuente (ni pérdidas; 1/2 en cada brazo, cinco llamadas en cada
uno). La cobertura del quinto puesto **no se cumplió**: Ordelia no empezó con
su gold visible en el control. Liravia conserva su acierto en el primer puesto,
lo que no sustituye la protección cerca del corte. Ningún caso fue retocado.

La validación no confirma mejora bajo los criterios congelados. El resultado
previo de comunicaciones sigue siendo exploratorio; esta corrida solo cubre
sesión. Para otra corrida hará falta una fixture nueva que cubra el quinto
puesto con un acierto histórico verificable, comunicaciones y señal no nula
sin saturación. No se cambió configuración, producción, README principal ni
ilustración; tampoco se ejecutó el gate canónico.

## Segundo lote congelado: comunicaciones

Fixture y protocolo congelados en `0d4f6b2`. [Trazas completas](../scripts/fixtures/fuerza_vinculo/resultado_comunicaciones.json).

| Caso | Nacimiento histórico → neuronal | Puesto gold | Fuente | Llamadas |
|---|---|---|---|---|
| Melvara | .400 → .860 | 5 → fuera | sí → no | 2 → 2 |
| Vardena | .400 → .634 | fuera → 2 | no → sí | 1 → 2 |

Ambos nacimientos cruzaron .50 sin saturar. Melvara tuvo señal léxica,
semántica y de rareza no nula; Vardena tuvo las cinco agujas a cero. En
Melvara la pista nueva desplaza la pista gold preexistente y la fuente deja
de recuperarse. En Vardena la pista nueva lleva a la fuente correcta. Son
**una ganancia y una pérdida**, con tres llamadas históricas frente a cuatro
neuronales. **No pasa el criterio de protección**, aunque el total de fuentes
sea idéntico. La pérdida es de visibilidad y recuperación, no de borrado ni
reescritura de la arista protegida. No se cambiaron producción, el umbral ni C3.
