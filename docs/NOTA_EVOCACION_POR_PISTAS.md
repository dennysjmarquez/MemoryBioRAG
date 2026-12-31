# Evocación por pistas: un recuerdo, varios caminos

**Observación de Dennys.** Al intentar recordar, una persona no siempre sigue la misma vía. Puede empezar por un color, un objeto o una situación; un recuerdo intermedio puede traerle una pista, y esa pista cambia lo que busca después. La analogía con BioRAG está en ese recorrido: el agente interpreta la pregunta, prueba una formulación, reconoce una pista entre los resultados o asociados y reformula hasta encontrar el recuerdo.

**Ejemplo observado: la lección de la Hormiguita.** En una sesión apareció primera tras reformular hacia la poda y las asociaciones. En otra, Athena vio el nombre del recuerdo entre los asociados de un listado cronológico y lo buscó por dos vías: Hormiguita y caché, y comas y CSV. Ambas lo devolvieron primero. La pista fue útil aunque el listado cronológico no fuera la ráfaga que Athena pretendía ejecutar.

**Distinción.** Estas sesiones muestran el mismo destino por recorridos distintos, no la repetibilidad de una llamada idéntica ni un rescate por una ruta guardada. La evocación por pistas ya se observó sin ese aporte. Las rutas provisionales buscan conservar un recorrido confirmado para volver a usarlo por separado, sin sustituir la búsqueda normal. La analogía describe un comportamiento funcional, no una equivalencia biológica con el cerebro.

**Ubicación propuesta.** En el README encaja como ejemplo para explicar cómo se recuerda por pistas. Solo llevar al agente la regla operativa, si hace falta: al reconocer una pista pertinente, contrastarla con el objetivo original y usarla para reformular, sin confundirla con evidencia confirmada.

## Quién decide el siguiente salto

El motor devuelve recuerdos y asociaciones; el agente interpreta qué pista merece seguir, cambia los términos, pide otra vista y decide cuándo detenerse. El salto puede ser una reformulación que nace al leer un resultado, no solo el recorrido de una arista existente. En Hormiguita, Athena extrajo una pista de un listado cronológico y la convirtió en dos consultas distintas.

No todo resultado lateral es ruido inútil: algo que no responde a la pregunta puede contener una palabra o asociación que cambie la búsqueda. El valor está en ofrecer pistas que el agente pueda contrastar con el objetivo, no en maximizar la cantidad de resultados. Esta división no elimina el coste: cada consulta usa CPU y el agente consume tokens y tiempo al interpretar y reformular. Su ventaja potencial es invertir ese trabajo en saltos selectivos, en vez de ampliar el grafo indiscriminadamente. La semejanza con el recuerdo humano es funcional: distingue lo que la memoria trae de quién decide qué hacer con ello.

## La calidad de la memoria condiciona al agente

El agente decide cómo seguir, pero no puede hacerlo bien si la memoria le ofrece señales engañosas: asociaciones rotas, extractos que ocultan la pista decisiva o resultados que aparentan más certeza de la que tienen. Por eso la integridad del grafo, la fidelidad del contenido y la distinción entre evidencia y pista importan tanto como el ranking. No se trata de prometer una memoria perfecta, sino de darle al agente señales fiables, diversas y verificables para decidir si seguir buscando, responder o abstenerse.

Esta es una diferencia de diseño frente a una integración RAG de una sola pasada: la recuperación no termina al entregar candidatos; esos candidatos pueden orientar la siguiente consulta. Es una analogía funcional, no una afirmación sobre conciencia artificial ni de exclusividad frente a otros sistemas.
