# Sonda histórica de viabilidad antes del v2.1

**Estado: pendiente de conteos locales.** Esta sonda no arranca la captura,
no es un examen ni modifica el v2 (`a434778`). Se registra antes de recibir
conteos. La extracción histórica y la copia privadas están en el equipo
local; no se incorporan al repositorio. Ningún caso examinado en la sonda
se recicla como caso nuevo del v2.1.

## Instrucciones de la sonda

1. Fijar una extracción histórica ya existente, su intervalo de cobertura
   declarado y una copia SQLite consistente existente. Registrar sus huellas
   localmente. Excluir los episodios, objetivos y formulaciones normalizadas
   del v1 y de los demás bancos expuestos; registrar las exclusiones. No
   abrir la base operativa. Si faltan episodios estructurados o una tercera
   formulación independiente, informar ese déficit; no confundir un dato
   faltante con un fallo base. Si se preparan formulaciones de sondeo, fijarlas
   antes de buscar, una por caso, sin sustituir las que base sí encuentra.
2. Dividir el intervalo de cobertura declarado en ventanas consecutivas de
   56 días UTC, desde el primer día completo. Informar por separado la cola
   parcial, sin extrapolar. En cada ventana ordenar por fecha e ID estable y
   contar objetivos distintos. Registrar examinados, excluidos, con evidencia
   suficiente, elegibles y admitidos. Los admitidos son un subconjunto de los
   elegibles. Al contar ventanas combinadas volver a deduplicar objetivos.
3. Aplicar los predicados del [v2](PROTOCOLO_RUTAS_EPISODICAS_V2.md) en
   derivados frescos: Top 5 base con primera consulta sin objetivo, segunda
   con objetivo y tercera sin objetivo, tanto en el chequeo inicial de la
   tercera como en el estado posterior al `sueno` de enseñanza exigido por
   v2. La admisión se observa con las dos consultas de enseñanza. El control
   post-`sueno` se hace con rutas ausentes o deshabilitadas en el derivado;
   no ejecutar la reservada ni negativos con rutas o selector cortical.
   Si el ejecutor no permite verificar el estado posterior al `sueno` con
   fidelidad, informar esa etapa como no evaluada y los conteos anteriores
   como parciales, no como elegibilidad completa.
4. Aplicar [N1, negativo plausible](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md#n1-negativo-plausible--regla-mecánica)
   y [N2, cero sugerencias es resultado](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md#n2-la-comprobación-de-cero-sugerencias-es-resultado-no-filtro).
   N1 busca un recuerdo distinto y activo, con evidencia histórica, contexto
   utilizable y pista temática compartida, sobre todo el dominio pertinente
   de la extracción, no solo los candidatos a episodio. Aplicar su orden
   temporal y desempate, y verificar plausibilidad. N2 prohíbe usar el
   comportamiento de las rutas para seleccionar, sustituir o descartar el
   negativo. No aplicar N4 como filtro de frecuencia.
5. Entregar solo conteos por ventana e intervalos, incluidos faltantes de
   evidencia o etapas no evaluadas. No enviar consultas, identificadores,
   huellas, extractos ni copias. Una copia posterior aplicada a consultas
   históricas estima viabilidad retrospectiva, no una tasa prospectiva.

## Decisiones que pasarán a v2.1 antes de la captura

La duración se decidirá a partir del rendimiento observado, priorizando
conservar 20 admitidos antes que bajar el tamaño para obtener un resultado.
Comparar ventanas de 56 días y bloques contiguos completos de 112 y 168 días
(deduplicados). Si ni siquiera la alternativa larga respalda alcanzar 20,
reportar que la viabilidad no está demostrada en lugar de fijar una duración
sin evidencia. Registrar en el commit final el conteo y el motivo del ajuste;
no cambiar reglas de cobertura ni de éxito a partir de esta sonda.

Con menos de cinco errores de la regla actual, la comparación será **no
concluyente**, pero su tasa observada y el **límite superior del intervalo
Wilson bilateral del 95 %** serán un hallazgo descriptivo, con denominador
explícito. No equivale a aprobar una alternativa ni garantiza una tasa real.

La copia al inicio fija el universo: **un recuerdo creado después de esa
copia no puede ser objetivo ni control elegible**. Contar exclusiones por
este motivo. A mayor duración aumenta la oportunidad de observar correcciones,
pero también puede aumentar el desfase frente a la operativa. El resultado
solo representa recuerdos ya existentes y activos en la copia inicial.
