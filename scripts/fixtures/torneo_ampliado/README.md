# Lote congelado: corpus mixto CPython 3.11.9

Seis fragmentos de la documentación CPython (PSF License; URL y SHA del
archivo original en el manifiesto), envolturas y distractores sintéticos. Las
preguntas laterales y enlaces se diseñaron deliberadamente para estrés; no
son autoría independiente ni muestra representativa. No seleccionar ni editar
casos según resultados. Un inicio y hasta dos seguimientos idénticos por brazo.

Modelos fijados: SQLite FTS5 BM25 `unicode61`, denso local TF-IDF + SVD exacta
(12 dimensiones, NumPy 2.4.6, coseno; no es un encoder preentrenado), BioRAG
congelado y agente extractivo determinista. Python 3.11.2, SQLite 3.40.1.
El agente intenta referencias nombradas en vecinos antes que las del texto,
no recibe gold. Redacta con una cita del documento mejor puntuado por solape
con la pregunta; si hizo seguimiento, admite una cita de un documento cuyo
encabezado resuelve la consulta. La validación gold exige fragmento y fuente
fijados. No se presenta el agente extractivo como un LLM ni se estima la
variación de un modelo generativo.

Tres repeticiones de cada brazo con semillas 11/29/53 en el brazo aleatorio;
intervalo pareado exploratorio por episodio con bootstrap (5.000, semilla 913).
Rival propuesto: HippoRAG, sin reemplazo si no se puede ejecutar con un backend
real. `test` y `bench_unknown` son tipos inyectados deliberadamente, no se estima
su prevalencia en producción. Motor, pesos de producción y gate intactos.
