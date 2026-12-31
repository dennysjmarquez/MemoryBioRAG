# Ensayo abierto: reutilizar un paso sin asumir el destino

## Criterio fijado antes de ejecutar

Los cuatro brazos pueden ofrecer solamente un candidato recuperado (o disponible mediante una ruta confirmada en el brazo directo) que cumpla toda la evidencia positiva expresada por la persona sobre el episodio buscado, no contradiga sus exclusiones y se distinga de todos los competidores plausibles del escenario. La evidencia distintiva debe ser explícita y verificable; ausencia de información no es exclusión. Una ruta, su consulta exitosa y los textos devueltos no agregan evidencia del usuario. Una aclaración solo aporta evidencia si la respuesta añade un detalle propio; «ninguno» no confirma, rechaza ni modifica rutas.

La primera búsqueda cuesta una llamada, es idéntica en los cuatro brazos y se evalúa antes de aplicar cualquier variante. Si permite una oferta, termina el caso en todos los brazos y se cuenta como acierto ordinario, no rescate. Un candidato visible que no cumple el criterio no se ofrece. Si el salto histórico falla o no añade un candidato que cumpla el criterio, se retoma exactamente el recorrido normal; no se repite el salto. El brazo de aclaración pregunta solo con dos candidatos con contrastes verificados; tras «ninguno» continúa normalmente.

Medir por caso y brazo: oferta correcta, indebida, omisión con destino, o abstención sin destino; llamadas adicionales sobre la primera; preguntas. Errores de ejecución se informan aparte. Los recuerdos, evidencia del usuario y salidas de búsqueda están guionados; se prueba la política y el coste del guion, no el MCP, el lenguaje natural ni el comportamiento humano. Dos pares con ruta invertida; controles de otra intención, sin destino, fallo del salto y destino visible.

## Resultados

Cada celda: veredicto; llamadas adicionales a `recordar`; preguntas.

| Ruta | Caso | Normal | Directo | Salto | Aclaración |
|---|---|---|---|---|---|
| P1 | reformulación | acierto; +2; 0 | acierto; +0; 0 | acierto; +1; 0 | acierto; +2; 0 |
| P1 | otro episodio | acierto; +1; 0 | acierto; +1; 0 | acierto; +2; 0 | acierto; +1; 0 |
| P1 | sin respuesta | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 0 |
| P1 | salto falla | acierto; +2; 0 | acierto; +0; 0 | acierto; +3; 0 | acierto; +2; 0 |
| P1 | visible al inicio | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 |
| P1 | ninguno | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 1 |
| P1 | aclaración aporta detalle | omisión; +1; 0 | omisión; +1; 0 | omisión; +2; 0 | acierto; +0; 1 |
| P2 | reformulación | acierto; +2; 0 | acierto; +0; 0 | acierto; +1; 0 | acierto; +2; 0 |
| P2 | otro episodio | acierto; +1; 0 | acierto; +1; 0 | acierto; +2; 0 | acierto; +1; 0 |
| P2 | sin respuesta | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 0 |
| P2 | salto falla | acierto; +2; 0 | acierto; +0; 0 | acierto; +3; 0 | acierto; +2; 0 |
| P2 | visible al inicio | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 |
| P2 | ninguno | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 1 |
| P2 | aclaración aporta detalle | omisión; +1; 0 | omisión; +1; 0 | omisión; +2; 0 | acierto; +0; 1 |
| Q1 | reformulación | acierto; +2; 0 | acierto; +0; 0 | acierto; +1; 0 | acierto; +2; 0 |
| Q1 | otro episodio | acierto; +1; 0 | acierto; +1; 0 | acierto; +2; 0 | acierto; +1; 0 |
| Q1 | sin respuesta | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 0 |
| Q1 | salto falla | acierto; +2; 0 | acierto; +0; 0 | acierto; +3; 0 | acierto; +2; 0 |
| Q1 | visible al inicio | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 |
| Q1 | ninguno | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 1 |
| Q1 | aclaración aporta detalle | omisión; +1; 0 | omisión; +1; 0 | omisión; +2; 0 | acierto; +0; 1 |
| Q2 | reformulación | acierto; +2; 0 | acierto; +0; 0 | acierto; +1; 0 | acierto; +2; 0 |
| Q2 | otro episodio | acierto; +1; 0 | acierto; +1; 0 | acierto; +2; 0 | acierto; +1; 0 |
| Q2 | sin respuesta | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 0 |
| Q2 | salto falla | acierto; +2; 0 | acierto; +0; 0 | acierto; +3; 0 | acierto; +2; 0 |
| Q2 | visible al inicio | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 | acierto ordinario; +0; 0 |
| Q2 | ninguno | abstención; +1; 0 | abstención; +1; 0 | abstención; +2; 0 | abstención; +1; 1 |
| Q2 | aclaración aporta detalle | omisión; +1; 0 | omisión; +1; 0 | omisión; +2; 0 | acierto; +0; 1 |

Errores de ejecución: 0.
