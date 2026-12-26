# Estado y siguiente paso — rutas episódicas (PR #57)

**No publicar ni fusionar.** V1 cerrado como fracaso: 2/8 rutas aprendidas
(mínimo 4), 0/8 rescates exclusivos (mínimo 3), una sugerencia prohibida de dos
negativos probados. Sin diferencias de página base en las dos comparaciones;
los dos objetivos ya aparecían en base. Revocación de rescate y guardas
obsoletas sin señal suficiente. El selector cortical no fue medido.

Diagnósticos posteriores en copia: se reprodujo 2/8 de admisión. Entre los
seis restantes, en cinco ya aparecía el objetivo al inicio y en tres no
aparecía tras reformular (conteos superpuestos). Se reprodujo la sugerencia
prohibida: una emisión con dos entradas, 1 y 2 pistas de consulta y 5 de
contexto en cada una. Eso no demuestra que el contexto por sí solo bastara.

Descartados como reglas operativas: palabras sueltas o umbral de dos (no
separan vecinos); ventanas fijas (intercambian huecos, no separan vocabulario
idéntico); orden como veto (confunde negación o cita con afirmación).

## Único diagnóstico pendiente en v1

En checkout limpio del diagnóstico, usar el comando local anterior con
`--frozen-manifest manifiesto_preflight_v3.json --diagnose-negative`, mismos
insumos, entorno y reloj. No ejecutar sin el modo diagnóstico ni regenerar
el manifiesto. Compartir solo los conteos. `formulation_coverage` agrupa
fracciones de coincidencia por entrada; si la forma de origen no permite
identificar un denominador único, registra `no_evaluable`. Esperamos reproducir
2 promociones, 2 negativos y 1 sugerencia prohibida antes de interpretar.

## Después

Cerrar el diagnóstico sin experimentar más con el banco v1. No repetir su
replay confirmatorio, ajustar sus umbrales, cambiar el motor, usar el banco
para entrenar o ajustar ni fusionar el PR. No cambiar defaults en este trabajo:
las rutas siguen experimentales en la rama, sin autorización de publicación.
Si se plantea un v2, escribir antes de ver datos nuevos su hipótesis,
criterios verificables, comparación y regla de parada. Conservar datos y
copias en privado; no pedir otro informe externo para reanudar.

## Cierre del diagnóstico v1

La corrida diagnóstica local en `2065551` reprodujo 2 promociones, 2
negativos y 1 sugerencia prohibida. Las dos entradas de evidencia de esa
única sugerencia cubrieron **1/4 (25 %) y 2/5 (40 %)** de las pistas de sus
formulaciones; ambas tenían 5 coincidencias de contexto. Esto demuestra
cobertura parcial en ese caso, no que el contexto bastara por sí solo ni
que un umbral concreto conserve rescates. Se cumple la regla de parada:
no hay más corridas pendientes sobre v1 y su dictamen no cambia. El comando
anterior queda como registro, no como instrucción para repetirlo. Cualquier
regla nueva requerirá un protocolo y datos nuevos.
