# Triage: ruido en resultados principales de `recordar`

Informe del usuario del 2026-12-05, vía MCP en OpenCode. Las salidas crudas y la
base indicadas están en la máquina del usuario, no en este checkout. No se
reprodujo la incidencia y el marcador y la versión instalada no coincidían.
Estos síntomas describen resultados principales, no vecinos de Estrella C3.

| Búsqueda | Observación reportada | Hipótesis por verificar |
|---|---|---|
| Vehículo favorito, ráfaga forzada | 215 indicados; perfiles en el top‑10, recuerdos de vehículos al fondo | Términos genéricos, nombre propio, expansión y puntuación híbrida pueden contribuir. No se ha aislado BM25. |
| Vehículo que le gusta, ráfaga y `deep` | 242 indicados; recuerdo de vehículo en el puesto 3 detrás de dos perfiles | No atribuir el cambio a `deep`: también cambiaron consulta, términos, paráfrasis y límite. La descripción «todo CV» contradice el puesto 3; verificar contra la salida cruda. |
| Gustos personales | Aviso de brecha, score inicial .45; posible placeholder a .31 | Confirmar el contenido y cómo se creó el nodo. Una coincidencia de título no prueba que contenga hechos. |
| Papa Pitufo, sin ráfaga forzada | Un protocolo irrelevante a .1856 | Falso positivo reportado incluso sin ráfaga. Evaluar abstención sin eliminar rescates válidos de puntuación baja. |

En el código de esta rama, al forzar ráfaga se añade vocabulario de las
paráfrasis, se mezclan candidatos únicos y se reordena por score híbrido. El
total agrega el total de ráfaga: no equivale necesariamente a candidatos únicos.
El .50 activa o avisa de brecha; no es filtro de resultados ni probabilidad
calibrada. BM25 normaliza por longitud; eso no descarta efectos del contenido
extenso, pero tampoco prueba que BM25 premie la longitud.

## Reproducción recomendada

En una **copia local** con el mismo servidor y configuración, guardar salidas
JSON saneadas de las cuatro llamadas. Asegurar que marcador e instalado apuntan
al build bajo prueba. Para vehículos, tomar una llamada exacta como control y
cambiar un solo factor por brazo: ráfaga, paráfrasis, `deep` o `asociados`. Capturar
origen de candidatos, tamaños, ranking y scores por etapa antes de atribuir
causa. Añadir un control sintético largo/corto con evidencia etiquetada. Para
abstención y placeholders, separar «el motor recuperó un candidato» de «hay
un fragmento que sustenta la respuesta». No fijar un umbral global ni borrar
nodos antes de verificar regresiones, incluidas las de abismo léxico.

## Reproducción local: Papa Pitufo

El auditor abre el origen en solo lectura, hace una copia SQLite por variante
y utiliza MCP stdio con el perfil aislado de QA (neurona de ranking, expansión automática
semántico por paráfrasis/dimensiones y autoguardado desactivados en el helper;
se respetan las paráfrasis que se pasan explícitamente). El JSON no incluye
contenido, rutas ni nombres de recuerdos; los identificadores de comparación
son locales al informe. Los logs de diagnóstico de MCP pueden contener nombres:
no compartir stderr sin revisarlo.

```sh
python3 scripts/auditar_ruido_recordar.py /ruta/a/copia.db --caso papa_pitufo > pitufo.json
```

En el snapshot QA, la petición reportada y los controles sin asociaciones y
sin paráfrasis devolvieron cero resultados. En una copia local previamente
auditada se reprodujo exactamente el score reportado:

| Variante | Resultados servidos | Score del mismo candidato |
|---|---:|---:|
| Reportada | 1 | .1856 |
| Sin asociaciones | 1 | .1856 |
| Sin paráfrasis | 1 (total indicado: 2) | .3015 |
| Sin inferencia | 1 | .1701 |
| `modo_estricto: true` | 0 | — |

No hubo match exacto, ráfaga ni fallback dimensional en la llamada reportada.
La evidencia descarta que quitar asociaciones o inferencia resuelva este
caso. **Para esta consulta puntual**, `modo_estricto: true` ofrece una salida
vacía sin modificar el motor. No convertir esa opción en valor por defecto:
no se midió cuántos rescates válidos perdería. Tener el mismo score no
establece paridad completa de base, build o configuración con OpenCode.

Para auditar los otros reportes, usar `--caso vehiculos_1`, `--caso vehiculos_2`
o `--caso gustos`. La corrida conjunta en el snapshot excedió el tiempo de
esta sesión y no produjo un informe completo. El auditor compara identidades
y scores, no juzga tema o evidencia. La validación de una corrección general
requiere etiquetar positivos de rescate y negativos, y ejecutar el gate.

## Matriz completa de controles en el snapshot de QA

Se completaron las cuatro consultas y sus variantes en el snapshot. Papa
Pitufo dio cero en todos los brazos. Para las otras tres, `asociados=false`
conservó exactamente el orden y los IDs principales. Quitar ráfaga conservó
el top‑10 de `vehiculos_1`, pero redujo lo servido de 8 a 4 en `vehiculos_2`
y de 10 a 2 en `gustos`. Quitar paráfrasis alteró las tres listas. El `total`
reportado para gustos fue 7 con 10 filas servidas en ráfaga: **no debe leerse
como el número de filas que el agente recibió**. Esta matriz no etiqueta
contenido ni reproduce por sí misma la dominancia de CVs de la base reportada.
No se modificó el formato MCP, el score, ni la política de abstención.

```sh
python3 scripts/auditar_ruido_recordar.py snapshots/qa_escape_qcr_20260811.db
```
