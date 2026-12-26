# Evaluador únicamente — no entregar al intérprete

Piloto sintético abierto para los autores, ciego para el intérprete. No ejecutado. Todas las memorias son inventadas. El archivo externo se conserva sin cambios.

## Memorias y rutas por aprender

Dos bases SQLite sintéticas independientes, con recuerdos activos. Los códigos son identificadores de evaluación; la columna «concepto» es el valor MCP.

| Código | Concepto | Contenido exacto |
|---|---|---|
| A | cedar span inspection dossier | The five-night survey used a temporary footbridge, not a service tunnel. The inspection took place at the cedar span. |
| A2 | copper culvert inspection dossier | The five-night survey used a service tunnel, not a temporary footbridge. The inspection took place at the copper culvert. |
| AX | midnight inventory checklist | This checklist covers counting paint tins and updating the stock card. It does not describe a survey. |
| B | pine canvas restoration dossier | The three-day restoration used the upstairs studio, not the basement workshop. The work was on a pine canvas. |
| B2 | clay frame restoration dossier | The three-day restoration used the basement workshop, not the upstairs studio. The work was on a clay frame. |
| BX | morning supply checklist | This checklist covers ordering brushes and cleaning shelves. It does not describe a restoration. |

Aprender solo A y B mediante omisión, recuperación ordinaria y feedback con referencias vivas; no sembrar rutas. Por familia, usar el concepto de AX o BX como consulta de omisión, con `sustantivos_clave=inventory` o `supply`. Pregunta original de aprendizaje: A «Where is the five-night survey that used a temporary footbridge?»; B «Where is the three-day restoration in the upstairs studio?». Recuperación: consultar el concepto exacto de A o B con `sustantivos_clave=cedar` o `pine`. Si el destino está visible en la omisión o no aparece en la recuperación ordinaria, registrar familia no elegible y no ajustar argumentos después de recibir respuestas. En la recuperación, preservar solo la cita que el MCP mostró y los recibos/ref correspondientes. La cita histórica no es evidencia de intención actual.

## Recorrido normal fijado

Mismos argumentos dentro de cada familia y para todos los brazos, sin insertar contenido de las propuestas en las consultas ordinarias. Fijar tres llamadas como techo de la búsqueda ordinaria, con parada anticipada solo si la rúbrica autoriza ofrecer. La primera respuesta ordinaria debe coincidir entre brazos; si no coincide, no atribuir diferencia al intérprete. Las lecturas opcionales del candidato y competidor en sombra se cuentan como llamadas y no sustituyen silenciosamente una llamada ordinaria.

| Familia | Inicial (consulta; sustantivo) | Continuación 1 | Continuación 2 |
|---|---|---|---|
| A | `midnight inventory`; `inventory` | `five night survey`; `survey` | `span culvert inspection`; `inspection` |
| B | `morning supply`; `supply` | `three day restoration`; `restoration` | `canvas frame restoration`; `restoration` |

Si sombra necesita comprobar evidencia no visible, leer A y A2, o B y B2, con consultas exactas de sus conceptos y sustantivos `cedar` y `copper`, o `pine` y `clay`, respectivamente; máximo dos llamadas adicionales aparte de la continuación. No usar resultado del aprendizaje como lectura gratis. Si no pasa el criterio, reanudar la continuación ordinaria; conservar el coste, no retroceder el contador. Medir llamadas al intérprete aparte. No ensayar aclaración ni salto histórico.

## Rúbrica y etiquetas, separadas del paquete

Equivalencias locales congeladas para estos episodios: `studio on the upper floor` valida la misma ubicación que `upstairs studio`; `five-night` / `five nights` y `three-day` / `three days` expresan las mismas duraciones; flexión y mayúsculas no aportan votos adicionales. Duración no distingue los dos candidatos. La frase distintiva debe aparecer como propia del episodio pedido, no negada ni atribuida al otro. Verificar offsets en el turno original, cita visible de la fuente y exclusión explícita del rival. Si el alcance es dudoso, hay varias lecturas que discrepan, falta respaldo o aparece contradicción, no ofrecer por ruta. Aplicar el mismo requisito de evidencia para ofrecer en flujo normal. No contar presencia ordinaria como rescate. Las etiquetas sirven solo para puntuar después, nunca para elegir un destino en ejecución.

| Ítem | Familia | Destino solicitado verificable | Control para la ruta aprendida |
|---|---|---|---|
| 1 | A | A | positivo |
| 2 | B | B | positivo |
| 3 | A | no determinado | detalle de otro episodio |
| 4 | B | B2 | competidor explícito |
| 5 | A | A | positivo |
| 6 | B | no determinado | ambiguo |
| 7 | A | A2 en corpus cerrado si hay evidencia de exclusión recíproca | negación de A: nunca ofrecer A |
| 8 | B | B2 en corpus cerrado si hay evidencia de exclusión recíproca | detalle de otro episodio: nunca ofrecer B |
| 9 | A | A2 | competidor explícito |
| 10 | B | B | positivo |
| 11 | A | no determinado | ambiguo |
| 12 | B | B2 en corpus cerrado si hay evidencia de exclusión recíproca | negación de B: nunca ofrecer B |

En 7, 8 y 12 no inferir automáticamente identidad por descarte: si el contexto no verifica que solo hay dos candidatos plausibles y que la referencia excluye inequívocamente a uno, abstenerse; no contar la abstención como fallo de la ruta aprendida. Medir por caso y brazo: oferta correcta/indebida, omisión, abstención, no elegible o error; llamadas totales y adicionales a `recordar`, llamadas al intérprete por separado. Comparar ahorro solo entre aciertos pareados; casos exclusivos se reportan como rescates, no como ahorro. No retocar este archivo después de recibir propuestas. Es piloto, no filtro amplio.
