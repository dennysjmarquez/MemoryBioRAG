# Prerregistro propuesto: vecindad por rasgos sin consulta textual

**Pendiente de aprobación.** Diagnóstico separado del sello: solo Arena, copia desechable del snapshot QA del repositorio, sin modificar motor, laptop, banco ni corrida. No ejecutar ni construir el instrumento hasta la revisión. Si se autoriza, ejecutor canónico en `scripts/experimentos/`. Sin push hasta autorización.

## Pregunta y contraste

¿Añadir pistas raras compartidas a las dimensiones permite encontrar vecinos pertinentes que las dimensiones solas no encuentran? La unidad es un recuerdo ancla; se excluye el ancla y se devuelven hasta cinco vecinos, sin texto de consulta ni términos extraídos del cuerpo. Las dimensiones sin `query` ya cubren parte del problema. Islas e *hubs* representan agrupaciones y puentes existentes; PPMI+SVD representa vecindad léxica latente. Son antecedentes, no etiquetas de verdad. No medirlos como brazos ni añadir embeddings en esta prueba.

- **A, control:** coincidencia dimensional con los metadatos existentes, mayor número de dimensiones exactas compartidas primero. Es una línea base dimensional aislada, no una afirmación de paridad con el ranking del MCP.
- **B, contraste:** mismos candidatos con al menos una dimensión compartida y mismo puntaje dimensional primario. Desempatar primero por número de pistas raras distintas compartidas que coinciden como sinónimo o sustantivo clave, luego por ID estable. A desempata solo por ID estable. B prueba refinamiento del vecindario dimensional, no rescate fuera de él.
- Una pista es una entrada completa de metadatos, normalizada con NFKC, `casefold` y espacios colapsados. Una forma normalizada repetida entre sinónimos, sustantivos o la etiqueta de una dimensión no vota dos veces: unir los dos primeros conjuntos y quitar las etiquetas dimensionales coincidentes. No equiparar traducciones o paráfrasis por intuición. Rareza: frecuencia documental sobre activos de referencia ≤ max(2, piso(0,05 × N)); contar una vez por nodo, congelar ese diccionario antes de puntuar y reutilizarlo al ampliar. No es una prueba de recalibración con corpus cambiante.

## Casos y evaluación ciega

Semilla `217043`, orden inicial por ID estable. Sortear 20 anclas activas con dimensión y al menos una pista adicional; sin reemplazo ni sustituciones. Antes de ejecutar A o B, un revisor lee en local el ancla y el universo completo de candidatos dimensionales elegibles, en orden ajeno a los rankings y sin ver puntajes. Marca pertinente si ambos recuerdos comparten un problema concreto, función o procedimiento reutilizable; tema amplio, mera palabra compartida o cercanía cronológica no bastan. Congelar etiquetas y razones localmente. Incluir vecinos engañosos presentes en los casos que salgan; no inventarlos ni sustituir casos si faltan. Sin etiquetas completas o sin los 20 casos evaluables, declarar inconcluso. No asumir que el snapshot es solo técnico ni divulgar su contenido.

## Métrica y decisión

Principal: comparar, por ancla, el número de vecinos pertinentes distintos del Top 5 de A y B. Informar ambas sumas, anclas con ganancia/empate/pérdida y vecinos pertinentes exclusivos de cada brazo. Control adicional: documentar si B desplaza algún vecino pertinente de A, aunque lo sustituya por otro pertinente. **Justifica seguir:** al menos 4 de 20 anclas ganan, ninguna pierde un vecino pertinente de A, se conserva la invariancia y se cumple el presupuesto. **No justifica seguir:** ejecución válida sin esa señal; cerrar esta variante sin ajustar umbrales ni repetir. Fallo técnico o cobertura insuficiente: inconcluso, no refutación.

## Invariancia, costo y privacidad

Fijar versión, copia inicial, anclas, etiquetas, normalización y rareza. En una segunda copia agregar 20 nodos sintéticos irrelevantes, con IDs nuevos y sin dimensiones compartidas, pero algunos con pistas comunes para comprobar que no se cuelan. Comparar exactamente IDs y orden del Top 5 de **ambos** brazos, sin exportar IDs; registrar N antes/después. Es un control explícito de crecimiento ajeno al vecindario, no prueba para distractores que comparten dimensiones. Cualquier deriva bloquea seguir.

Una sola evaluación pareada, dos tamaños de corpus, sin barrido. CPU local, un hilo, sin nuevos índices; medir tiempo y candidatos inspeccionados. Tope propuesto: 120 segundos de CPU para lectura, preparación y puntuación automatizadas juntas; si se excede, parar e informar inconcluso. La revisión ciega es aparte; si excede dos horas, parar sin elegir casos más fáciles. Solo publicar agregados: cobertura, métrica, invariancia, costo y estado. No exponer consultas, IDs, contenido ni etiquetas por caso. Un resultado positivo solo vale para este corpus y justificaría planear otra evaluación, no integrar ni afirmar superioridad a embeddings.
