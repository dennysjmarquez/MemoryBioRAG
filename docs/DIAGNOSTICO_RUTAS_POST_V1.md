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

## Resultado comunicado del diagnóstico de admisión

El diagnóstico local (`860c4f4`, manifiesto del examen `13e63ee`) reprodujo
**2/8 admitidos y 6 no admitidos**. Entre esos seis, **5** ya mostraron el
objetivo en la primera página y **3** no lo mostraron en la segunda. Son
conteos superpuestos (al menos dos episodios en ambas categorías), no un
desglose mutuamente excluyente. No se reportaron falta de contexto
independiente ni falta de original activo. Esto demuestra la discrepancia de
páginas en la copia, no que el paso del tiempo la haya causado. El dictamen
v1 no cambia. Pendiente: caracterizar la evidencia de la sugerencia prohibida,
sin divulgar tokens ni repetir el examen completo.

## Diagnóstico de la sugerencia en negativos

Para reconstruir el evento en derivados descartables, usar el mismo comando
con manifiesto y entorno congelados añadiendo `--diagnose-negative` en lugar
de `--diagnose-admission`. Solo reconstruye el brazo de enseñanza con acción,
prueba los negativos de sus rutas promovidas y cuenta coincidencias de
consulta y contexto. No consulta las terceras formulaciones ni declara un
dictamen. Comparar primero promociones, negativos evaluados y el número de
sugerencias al objetivo con el examen original; si no coinciden, reportar el
delta en vez de atribuir la causa. No compartir palabras ni identificadores.

## Resultado comunicado del diagnóstico del negativo

El diagnóstico local (`efe6cd1`) reprodujo **2 promociones, 2 negativos
probados y 1 sugerencia del objetivo prohibido**. Esa única sugerencia
incluyó dos entradas de evidencia: **1 coincidencia de consulta + 5 de
contexto** y **2 de consulta + 5 de contexto**. No son dos falsos positivos,
ni se pueden sumar como si fueran palabras distintas. El umbral simple de
al menos dos coincidencias de consulta por forma no habría eliminado esta
sugerencia: una entrada ya cumple. El resultado tampoco demuestra que subir
más el umbral sea una buena regla general.

Siguiente investigación: controles sintéticos emparejados que mantengan
cercanía temática y distingan mismo objetivo de recuerdo vecino. Comparar
regla actual y alternativas fuera del flujo operativo, midiendo falsos
positivos y rescates perdidos. No ajustar con el banco v1 ni usarlo como
validación de un candidato. No cambiar defaults, motor base ni publicación.

## Comparación sintética de guardas

Ejecutar `python scripts/experimentos/comparar_guardas_rutas.py`. Sobre cuatro
pares construidos para ilustrar colisiones, la regla actual emitió en 4/4
positivos y 4/4 negativos; exigir dos pistas en una formulación dio 3/4 y
2/4; restringirlas a la reformulación exitosa dio 3/4 y 1/4. El negativo
restante reproduce el caso estructural de indistinguibilidad: positivo y
negativo tienen las mismas coincidencias con la ruta, pero diferente intención.
Estas proporciones no estiman tasas reales. No se selecciona una nueva regla:
queda por investigar evidencia del objetivo que separe recuerdos vecinos sin
perder paráfrasis útiles.

### Descriptores contrastivos (prueba de mecanismo)

El mismo script añade cuatro pares distintos con descriptores del objetivo y
un vecino suministrados a mano. Se quitan las pistas comunes al vecino y las
ya presentes en el tema o formulaciones de la ruta. Con señal exclusiva del
objetivo y ninguna señal exclusiva del vecino, el filtro conserva 3/4 positivos
y emite en 0/4 negativos, frente a 4/4 y 4/4 de la regla actual. Sin señal
contrastiva se abstiene (un positivo); también veta la evidencia mixta.
El resultado no valida extracción automática, cobertura real ni latencia.
No aplicar al motor ni ajustar usando v1. Próximo paso: obtener descriptores
de originales reales o de un corpus nuevo sin mirar la consulta reservada,
seleccionar vecinos de manera acotada y medir pérdidas y abstenciones.

### Extracción automática en microcorpus sintéticos

El experimento acotado toma hasta 32 textos de hasta 512 caracteres cada uno,
elige hasta dos vecinos por solape de tema y original y se abstiene si hay
empate en el límite de selección. Extrae pistas antes de leer las consultas de
evaluación. En tres pares construidos, la regla actual emitió 3/3 positivos y
3/3 negativos; el filtro conservó 2/3 positivos y emitió 0/3 negativos. El
positivo perdido no nombraba la pista específica. Son textos cortos escritos
para mostrar el mecanismo, no evidencia de generalización: falta probar
textos largos y vecinos difíciles, y medir pérdida de rescates antes de
considerar una regla operativa.

### Estrés de posición y competencia

Sobre los mismos tres pares, manteniendo las consultas fijas, se añadió
relleno al final o al inicio de cada texto, y por separado un vecino empatado.
El filtro conserva 2/3 positivos si las pistas quedan al inicio y 0/3 si quedan
fuera de los primeros 512 caracteres o si hay empate en el límite de vecinos.
En las tres condiciones emite 0/3 negativos; las dos últimas son abstención
total, no discriminación exitosa. No ampliar ciegamente el recorte ni resolver
empates por ID. Evaluar ventanas distribuidas con igual presupuesto y comprobar
si el conjunto de vecinos conserva evidencia suficiente para distinguirlos.

### Ventanas distribuidas, mismo presupuesto

En vez de tokenizar solo los primeros 512 caracteres, se compararon ventanas
fijas de 170 al inicio, 170 al centro y 172 al final (sin elegir textos según
la consulta). En los mismos tres pares sintéticos, recuperaron 2/3 positivos
en cada posición frente a 2/3, 0/3 y 0/3 del prefijo. Ambos métodos emitieron
0/3 negativos en cada posición y se abstuvieron por completo con el vecino
empatado. Se verificó el presupuesto `min(longitud, 512)` de 0 a 2048
caracteres. No valida otros desplazamientos, corpus nuevos, latencia real ni
recuperación de vecinos; las ventanas tienen huecos y no resuelven empates.

### Límites de las ventanas y de la exclusividad léxica

Con las pistas alrededor del carácter 300 en cuerpos largos (entre las
ventanas distribuidas), el prefijo conserva 2/3 positivos y las ventanas
0/3. Es un intercambio de cobertura, no una mejora universal al mismo coste.
Con un vecino que contiene las mismas pistas del original, ambos conservan
0/3 positivos aun sin truncamiento. Los negativos siguen en 0/3, pero eso
es abstención total cuando tampoco hay positivos. No promover ninguna regla
con estos datos. La siguiente comparación útil debe separar la recuperación
del pasaje relevante de la evidencia que discrimina dos recuerdos que
comparten vocabulario; más ventanas por sí solas no arreglan lo segundo.

### Relaciones invertidas con el mismo vocabulario

Tres ternas sintéticas contrastan relación literal, relación invertida y
paráfrasis del objetivo. La bolsa de palabras acepta 3/3 literales y 3/3
invertidas. Los pares de palabras adyacentes y ordenados aceptan 3/3 literales
y 0/3 invertidas, pero ambos métodos conservan 0/3 paráfrasis. El orden
aporta evidencia en el caso literal; no interpreta roles semánticos. No
adoptar como condición de ruta. El experimento se ejecutó con el Python del
entorno del proyecto (NumPy instalado), sin banco ni base real.

### Orden como veto, no como requisito

En siete controles sintéticos, suponiendo que la ruta ya propuso el objetivo,
un veto por subsecuencia invertida bloquea la inversión literal y no veta
la paráfrasis correcta. Pero también veta dos peticiones sobre el recuerdo
correcto: una niega la relación inversa y otra la cita para desmentirla.
Además, deja pasar la inversión parafraseada y la mención de ambos sentidos.
El orden no demuestra contradicción. No adoptar este veto ni agregar
listas de palabras de negación específicas de un idioma como parche.
Conservar la abstención cuando no hay evidencia fiable sobre la relación.

## Regla de parada

No añadir más pares sintéticos exploratorios en esta etapa. Hacer como máximo
una reconstrucción exploratoria adicional para medir la cobertura de las
formulaciones en la sugerencia prohibida. Si no reproduce el evento o la
cobertura es ambigua, registrar el límite y cerrar; no repetir para obtener
un dato favorable. Si lo reproduce, registrar los conteos y cerrar igualmente.
La cobertura no autoriza cambiar reglas: cualquier candidato requiere un
protocolo previo y datos nuevos. Ver [estado y comando](ESTADO_Y_SIGUIENTE_PASO.md).
