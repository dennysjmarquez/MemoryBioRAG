# MemoryBioRAG — corte de producción v1

**Corte cerrado y aprobado para desplegar la configuración base.** El
código de referencia es `0e403a7b168f7e85cf58261a3c30d63f02d78fcf`.
«Producción v1» identifica este corte operativo; no reemplaza las versiones
históricas del motor ni constituye una certificación externa.

| Componente | Configuración congelada |
|---|---|
| C3 | Activo: `BIORAG_CANAL2_MODO=ancla_c3`, con las siete señales originales. |
| Fuerza de vínculo | Activa: `BIORAG_NEURONA_ASOCIATIVA=1`, sin adoptar las políticas experimentales de comunicaciones. |
| Filtros experimentales de pertinencia | No activados; solo QA. |
| Pista opcional fuera del top‑5 | No activada; solo QA. |
| Neurona de re-ranqueo | El snapshot validado no tenía campeón entrenado; este corte no depende de uno. |

Los interruptores admitidos y sus valores de ejemplo están en
[`.env.example`](../../.env.example). Los prototipos de QA no tienen variables
de activación en producción.

La [corrida canónica archivada](../../scripts/fixtures/pertinencia_ciega/gate_921_motor.json)
pasó con 921 casos cargados: 875 consultas de recuperación, R@5 100 %, R@1
93,03 %, MRR .9566 y 0/40 falsos positivos canónicos. Las 27 pruebas dirigidas
del cierre también pasaron. Consultar el [estado de validación](../ESTADO_VALIDACION_MEMORYBIORAG.md)
para el alcance y los resultados negativos. No se cambia el gate, el motor
ni los defaults con este corte documental.

## Fuera del corte: producción v1.1

- **Comunicaciones:** 34/40 casos de desarrollo al corte; faltan los seis
  restantes y, si el filtro de selección admite candidata, la confirmación
  en sombra. No se cambia la política activa de nacimientos en v1.
- **HippoRAG oficial:** completar la comparación en la misma máquina a
  1×/10×/100×, con evidencia, costo, latencia y recursos. El piloto previo
  no es una afirmación de superioridad ni de rendimiento equivalente.

El corte deja una referencia lista para desplegar; no registra un despliegue
ejecutado. Una configuración distinta requiere su propia validación.
