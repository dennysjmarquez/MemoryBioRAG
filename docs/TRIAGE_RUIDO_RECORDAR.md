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
