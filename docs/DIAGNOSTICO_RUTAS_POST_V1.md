# Diagnóstico posterior al examen de rutas v1

El v1 queda cerrado como fracaso. Este diagnóstico no vuelve a ejecutar el
examen ni altera su manifiesto, banco, dictamen o criterios. No mide el selector
cortical. Ningún resultado de este banco se usará como confirmación de un ajuste.

## Observaciones que faltan

1. **No admisión:** reproducir solo las dos consultas de enseñanza en un
   derivado fresco por episodio, con las mismas pistas y entorno del v1. No
   llamar a `vincular`, `sueno` ni a la consulta reservada. Registrar presencia
   del objetivo en primera y segunda página, contexto independiente, solape
   de temas (el código exige que la intersección cubra al menos la mitad de
   la unión), y disponibilidad del original activo. Contar cada condición
   por separado: pueden coexistir; no imputar una causa única si falta evidencia.
   Verificar que el contador de admisión reproduce 2/8 antes de atribuir causas.
2. **Negativo prohibido:** si se conserva evidencia de la salida, contar las
   pistas coincidentes de consulta y contexto sin transcribirlas. Si no se
   conserva y hace falta reconstruirla, aislar esa reproducción en una copia
   descartable y etiquetarla como exploratoria. La regla actual requiere ambas
   coincidencias y una sola pista de cada tipo puede bastar; eso no demuestra
   que en el caso observado hubiera exactamente una de cada tipo.
3. Publicar solamente conteos y estados no evaluables, sin consultas, palabras
   coincidentes, identificadores ni cuerpos. Si el replay diagnóstico difiere
   de la admisión histórica, informar el delta; no sustituir el resultado v1.

## Límites de interpretación

El salto temporal entre el historial y la copia puede explicar parte de la no
admisión, pero todavía es una hipótesis. Que la búsqueda base ya resolviera
ambas consultas reservadas elimina la oportunidad de rescate en esos dos
casos. La sugerencia prohibida se examina por separado. Sin repetir el v1 ni
proponer cambios de producción antes de obtener este diagnóstico.

## Ejecución del diagnóstico de admisión

En un checkout limpio que incluya `--diagnose-admission`, usar los mismos
argumentos, archivos privados, reloj y entorno registrados por el examen.
Añadir `--diagnose-admission` a la línea que tiene `--frozen-manifest`; no
volver a congelar. El manifiesto original queda intacto. El informe distingue
el commit del examen del commit del diagnóstico; las demás comprobaciones
del manifiesto siguen vigentes. La salida es solo JSON de conteos. Esta
opción no analiza el negativo: eso se mantiene separado.
