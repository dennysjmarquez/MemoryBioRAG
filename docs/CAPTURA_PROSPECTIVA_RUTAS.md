# Captura prospectiva para el examen de rutas v1

Esta guía reúne candidatos sin ejecutar el examen. No modifica [el protocolo
v1](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md), el motor, el CLI ni el MCP.
OpenCode no es requisito; sirven el CLI o cualquier cliente stdio que deje
ver la consulta y el resultado real de BioRAG.

1. Antes de empezar, abre un registro privado fuera del repositorio, con
   permisos de solo propietario. Registra el comienzo de la captura en UTC.
   Durante el uso normal, anota consecutivamente las correcciones observadas,
   no solo las que parezcan fáciles de aprender. No provoques fallos ni
   vuelvas a ejecutar búsquedas para fabricar casos.
2. Cuando una primera consulta no encuentre el recuerdo buscado y una
   reformulación del mismo objetivo sí, conserva fecha histórica con zona,
   identificador estable del episodio, formulaciones originales, contexto
   y evidencia de ambas respuestas. Registra el `concepto` exacto del
   resultado de BioRAG; una respuesta del asistente no sustituye esa evidencia.
   Si falta evidencia o no puedes distinguir el objetivo, registra el motivo
   sin convertirlo en candidato elegible.
3. Escribe sin ejecutar una tercera formulación distinta que pida el mismo
   recuerdo, y al menos un negativo plausible con objetivo distinto. Conserva
   estos textos sin editarlos según los resultados del examinador. Marca como
   expuestos los episodios del piloto y cualquier otro ya evaluado.
4. Para producir el JSON del auditor, usa `episode_at`, `episode_id`,
   `split: "taught"`, `target`, `train` (`text`, `context`), `success`,
   `heldout` (`text`, `context`), `negatives` (lista de objetos con `text` y
   `context`) y `hard_negatives` (lista de conceptos distractores). Mantén la
   evidencia original en el registro local, no dentro del informe. La
   selección cronológica congelará los primeros ocho elegibles con objetivos
   distintos; no elijas ocho a mano ni sustituyas casos después de medir.
5. No ejecutes todavía el examen. Al cerrar la captura, comprueba que la
   copia operativa sigue representando el periodo; si quedó antigua, prepara
   una copia reciente y consistente **antes** de congelar el banco. Valida que
   los objetivos seleccionados existen y están activos. Si alguno falta o no
   está activo, esa selección no pasa el preflight. Nada se ejecuta sobre la
   base activa. Comparte al final solo el informe anonimizado.

## Ubicación del banco expuesto del piloto

Ruta local identificada en el equipo donde se hizo el piloto:

```text
/mnt/recursos_compartidos_y_otros/homeDennys/.gemini/antigravity/brain/bf6c4d63-f986-43fe-aee8-499958a7b569/scratch/biorag_piloto/rutas.json
```

Comprobar que sigue ahí antes de usarlo como `--exclude-exposed` en el
[comando del protocolo](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md#ejecución-local).
No usarlo como `--cases` del examen nuevo. Si se movió la carpeta del piloto,
localizar el mismo `rutas.json` en su copia local. No versionar el JSON, la
base ni los logs: esta guía registra solo la ubicación y el propósito.

## Registro de preflight sin corrida

El primer banco recuperado del historial local produjo 11 candidatos elegibles
según el filtro inicial, 8 seleccionados y 8 objetivos activos. La revisión
previa al replay encontró solo **2/8 negativos plausibles**: el filtro léxico
había favorecido consultas demasiado alejadas del tema. Ese manifiesto no
habilita una corrida v1. Conservar los insumos y sus huellas en privado sin
sobrescribirlos. No se ejecutó el examen; esto no es un resultado de las rutas.

Segundo preflight, reportado por el operador local: se usó una sola extracción
histórica (`part`, 2.694 búsquedas). Solo **6/11** episodios encontraron un
negativo conforme a la regla temática; los otros cinco no tuvieron un
candidato con pista temática compartida. Un negativo se repitió entre dos
casos y quedó consignado. No se generó otro manifiesto ni se ejecutó el replay;
el primer banco y su manifiesto quedaron intactos. No interpretar 6/11 como
rendimiento de las rutas ni reducir el mínimo de ocho.

Tercer preflight, verificado localmente por el operador y comunicado por
conteos: se amplió la búsqueda de negativos a los registros pertinentes de
la misma extracción, sin cambiar N1 ni repetir búsquedas. Quedaron **10/11
eligibles**, se seleccionaron los primeros **8** por fecha, con **8/8 negativos
plausibles** y **8/8 objetivos activos**. Se creó un manifiesto nuevo con
`--freeze`, sin sobrescribir el anterior y sin ejecutar `--frozen-manifest`.
Esto habilita la corrida única en copia cuando el propietario la autorice;
no es evidencia de transferencia ni autorización de publicación.
