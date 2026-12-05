# Piloto de preparación — no confirmatorio

Cuatro preguntas, dos episodios dependientes, español e inglés. Incluye dos
intenciones sobre una raíz, pistas en prosa y un caso sin aprobación documentada.
`fuentes.json` es un borrador de fixture sintética; todavía no se ha cargado ni
comprobado por MCP. Este piloto sirve para verificar el flujo y no se reutilizará
como evidencia confirmatoria tras conocer sus resultados.

El agente solo recibe `entradas.json` y respuestas MCP. El evaluador conserva
`gold.json` aparte. Antes de ejecutar, comprobar que las fuentes citadas contienen
los fragmentos, fijar la política de seguimiento y verificar que los casos
marcados como dependientes de pistas no se resuelven ya en la consulta inicial.

## Primera corrida exploratoria

`python scripts/qa_piloto_canal2.py` cargó los nodos por MCP en una fixture
temporal, instaló el conjunto sintético de aristas y comparó tres copias. Los
tres positivos quedaron fuera de la llamada inicial en todos los brazos. Con
una llamada inicial y dos seguimientos, histórico y estable recuperaron los
3 fragmentos; C3 recuperó 1 (custodia). El caso sin evidencia no mide abstención:
la política recoge fuentes, no genera una respuesta ni se abstiene explícitamente.
El guion lee el gold solo después de recoger todos los recorridos. No es una
prueba confirmatoria ni autoriza retocar C3 con estos casos.
