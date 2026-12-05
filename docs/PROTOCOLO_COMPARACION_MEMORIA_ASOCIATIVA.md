# Comparación de memoria asociativa por evidencia verificada

**Estado: borrador para revisión, no es una corrida ni una regla de promoción.**
No abre exámenes sellados, no cambia el gate oficial y no modifica C3.

## Pregunta

¿Puede el agente llegar a más respuestas respaldadas por los recuerdos, o a las
mismas con menos trabajo, cuando usa las asociaciones del canal 2?

## Diseño propuesto

- Separar los ejemplos ya vistos (desarrollo) de episodios nuevos. Agrupar
  paráfrasis, variantes y preguntas sobre un mismo episodio para no contarlas
  como observaciones independientes. No usar la base privada para calibración.
- Antes de ejecutar, fijar el corpus, episodios, fuentes aceptables, presupuesto,
  versiones de cada motor, política del agente, métrica primaria y criterio de
  promoción. Registrar hashes y revisar el diseño antes de congelarlo.
- Comparación interna: histórico, manual estable, C3 y C3 con selección guiada
  por la pregunta. Mantener iguales la consulta inicial, el corpus, la política
  del agente (salvo la selección que se compara) y el presupuesto. Comprobar el
  orden de resultados primarios. El selector no recibe la respuesta esperada.
- Comparación externa: un motor asociativo como HippoRAG, con el mismo contenido
  de origen, preguntas y política de verificación. No igualar a la fuerza su
  índice al grafo de BioRAG. Reportar por separado indexación e inferencia,
  incluidas llamadas externas y tokens si existen; una llamada MCP y una llamada
  al otro motor no son necesariamente equivalentes en coste.
- Incluir preguntas distintas sobre una misma raíz, paráfrasis nuevas, pistas
  indirectas, distractores plausibles y casos sin evidencia que requieran
  abstención. Evitar un formato fijo que delate la respuesta.

## Qué registrar

Por episodio: respuesta y cita verificadas, llamadas consumidas (incluido el
presupuesto agotado), latencia, raíces, aristas incidentes y traza de evidencia.
Por idioma: éxitos pareados y discordantes, R@1/R@5/MRR@5 del canal 2 cuando haya
un vecino esperado, entradas/salidas de top-5 y candidato esperado ausente.
Para el resultado final, resumir incertidumbre agrupando por episodio, no por
paráfrasis. No comparar el coste únicamente entre los casos que tuvieron éxito.

Clasificar la primera barrera observada: raíz no recuperada, pista fuera del
pool, pista elegible omitida del top-5, pista visible no elegida, consulta
secundaria fallida o evidencia insuficiente. Una ruta alternativa válida puede
verificar la respuesta; no imponer un único camino cuando existan varios.

## Reproducción del desarrollo (no evaluación externa)

```sh
python scripts/qa_orden_canal2.py --distractores --invertir
python scripts/qa_pista_reformulacion_c2.py --pistas-naturales --parafrasis --variantes
```

El segundo comando usa reglas de desarrollo ajustadas a paráfrasis conocidas;
no es material de confirmación. La cota `--techo-visible` conoce la pista correcta
y no cuenta como el resultado de un agente. El comparador externo y el corpus
nuevo todavía no se han ejecutado.

## Criterio de aceptación y estado de aprobación

- Primaria: diferencia pareada en proporción de respuestas verificadas dentro
  de un presupuesto idéntico de llamadas. Contar los fallos y abstenciones
  incorrectas en el denominador; evaluar separadamente abstención correcta.
- Para declarar mejora de calidad frente al histórico, proponer que el límite
  inferior del intervalo de confianza del 95 % de esa diferencia sea mayor
  que cero, con remuestreo por episodio (no por consulta). El control manual
  estable permite atribuir la diferencia a C3 y no solo a la estabilidad.
- Informar por separado todas las pérdidas de respuestas verificadas, salidas
  de top-5 y coste total. No usar una reducción de llamadas como prueba de
  mejora si también se pierden respuestas.
### Protección top-5 confirmada por Dennys — 2026-12-05

Una variante candidata no puede perder ningún acierto top-5 de **C3 congelada**
en los casos pareados de protección. Hay pérdida si el objetivo gold estaba en
el top-5 de C3 y ya no aparece en el top-5 de la variante, aunque la variante
compense con más entradas en otros casos. Registrar las pérdidas por ID e
idioma. Esta protección no redefine la comparación de C3 contra el histórico:
en esa comparación se informan también sus pérdidas frente al histórico.

El umbral τ no está fijado por esta confirmación. Antes de ejecutar la fase
confirmatoria faltan el corpus y sus hashes, el presupuesto y la política de
recorrido congelados. Este registro no modifica los artefactos congelados, no
se aplica retroactivamente a pruebas de desarrollo y no autoriza 4A.4 ni abrir
exámenes sellados.

## Siguiente pieza: Fuerza de vínculo (separada de C3)

No conectar directamente `Juez` ni `estado()` al recorrido de `recordar`:
`estado()` reconstruye y persiste el artefacto si falta o dejó de estar vigente;
`Juez.peso()` está diseñado para decidir el peso de nacimiento y devolver un
peso de respaldo, no para distinguir una señal ausente de una puntuación válida.

Primera prueba propuesta: construir el artefacto explícitamente en una copia
sintética de laboratorio, congelar su versión y huella y cargarlo en modo solo
lectura. Exponer el juicio como diagnóstico por candidato sin mutar pesos,
aristas ni resultados del canal 1. Verificar cobertura, finitud y coste de la
señal antes de definir cómo mezclarla con C3. Antes de comparar una variante,
fijar la regla de mezcla y ejecutar sobre los mismos candidatos y episodios;
si falta el artefacto o la señal no es válida, conservar C3. No ajustar la
mezcla sobre los episodios confirmatorios. No activar una variante que pierda
un objetivo de protección que C3 ya muestra en su top-5.
