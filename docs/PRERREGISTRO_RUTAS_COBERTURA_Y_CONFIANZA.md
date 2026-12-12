# Prerregistro exploratorio — cobertura independiente y confianza de base

**Diseño anterior a generar datos.** No abrir particiones selladas anteriores,
reusar el banco v1 o cambiar su dictamen ni sus umbrales. Sin activar sombra,
variante local, captura v2 o cambios del motor. No usar las tasas sintéticas
anteriores para inferir prevalencia, calibrar confianza o escoger parámetros.

## Banco nuevo: supuestos y generación

Semilla `217034`. Por cada longitud de formulación (4, 5 y 6 pistas únicas),
construir 50 familias independientes por cada cruce de **tres escenarios de
cobertura** y **dos escenarios de competencia base**, en total **900 pares**.
Tomar 30 por celda para desarrollo y 20 para sellado (540/360), sin compartir
objetivos, fuentes, documentos ni plantillas de familia. Fijar generador,
orden y huellas antes de puntuar; no leer ni evaluar el sellado antes de elegir.

Supuestos, no estimaciones: los positivos pueden conservar más términos de la
formulación cuando nombran el dato buscado, pero un vecino también puede
repetirla casi literalmente. Para cada pista, incluirla por sorteos Bernoulli
independientes para positivo y negativo, con streams separados y probabilidades
fijadas por escenario. No copiar ni invertir la máscara del otro signo:

| Escenario | P(incluir pista) positiva | P(incluir pista) negativa |
|---|---:|---:|
| Señal discriminativa plausible | 3/4 | 1/4 |
| Control sin separación esperada | 1/2 | 1/2 |
| Vecino más literal que la paráfrasis | 1/4 | 3/4 |

Las pistas muestreadas se agregan a expresiones distintas que identifican el
objetivo y el vecino; las demás expresiones no deben introducir coincidencias
accidentales con la formulación. Incluir en cada familia original activo,
vecino que pide otro dato del mismo tema y distractores. Para la competencia,
cruzar (a) un distractor dominante con frase pertinente al tema de consulta y
(b) distractores cercanos sin líder diseñado. Estos son niveles de generación,
no etiquetas de confianza: la confianza se mide con la búsqueda base real.
Contrabalancear dónde cae el distractor dominante entre positivos y negativos
sin condicionarlo a la máscara de cobertura. Vecinos por Top 20 de contexto,
mismos guardas de N1/N2; calificar plausibilidad sin observar rutas.

Preflight solo base: primera sin objetivo, segunda con objetivo, reservada
sin objetivo en Top 5, y negativo con objetivo distinto verificable. Guardar
Top 20 y scores de las mismas llamadas; congelar las páginas para todos los
brazos. Verificar longitudes realizadas, que las celdas de generación tengan
sus 30/20 familias y que por signo se observen, en desarrollo elegible,
fracciones 1/4 y 2/5, valores bajo C50, entre C50 y C67, y al menos C67.
Reportar distribución realizada por signo y escenario, exclusiones y deriva
planeada/realizada. Si una celda queda con menos de la mitad de lo planeado,
faltan niveles de cobertura o en algún signo no hay casos con y sin señal
alta de base, cerrar sin elegir; no regenerar para llenar celdas. Aplicar
los mismos chequeos al sellado solo si se abre.

## Cuatro brazos, incluida la referencia

1. Actual, sin condición nueva.
2. C50 y 3. C67, con las definiciones exploratorias ya fijadas.
4. **Puerta de confianza de base.** Si la página base ya devuelve un primero
   con score finito y positivo, y su margen sobre el segundo es al menos
   **20 % de su propio score**, y el contenido del primero comparte al menos
   **80 % de las pistas únicas** de la consulta (recorte fijo de 1024
   caracteres con `route_cues`, conjunto no vacío), la ruta no emite. Exigir
   segundo score finito; sin segundo, puntuación comparable o texto, no dar
   por alta la confianza. Los porcentajes son hipótesis previas de dominancia
   y soporte léxico, **no probabilidades calibradas de corrección**. Consumir
   solo lecturas de base congeladas, sin ajustar pesos, reordenar ni sustituir
   nada. R90 no entra en este banco; el límite total sigue siendo cuatro.

## Medición, elección y parada

Por brazo y escenario publicar aciertos retenidos / aciertos de Actual,
errores evitados y nuevos / negativos, tasas absolutas y tablas 2×2 de cada
métrica. Medir deriva contra la base sin rutas: IDs, orden, campos de la
página, y profundidad/paginación para los controles fijados. Informar si la
puerta bloquea aciertos pese a una base segura pero equivocada. Mostrar curvas
por fracción de cobertura y confianza base, no solo el total. Reportar
conteos y denominadores; las proporciones del banco son de diseño.

Elegir **solo en desarrollo**. Mantener **≥90 % de los aciertos de Actual**,
al menos 25 % de reducción relativa de errores, sin errores nuevos ni deriva
base y con al menos diez errores y diez aciertos de Actual para comparar.
Entre los que pasan, elegir el que más errores pareados quite; desempate
fijo C50, C67, puerta. No compensar pérdida de aciertos con aciertos nuevos.
Con candidato, abrir la división sellada una vez y aplicar los mismos
criterios a ese candidato, sin sustitución ni ajuste. Con información
insuficiente o fallos de preflight: no concluyente, parar. Si ninguno pasa,
o el elegido falla en sellado, registrar **«no activable todavía»**: la
ruta experimental permanece apagada por defecto para cualquier despliegue
nuevo. Este prerregistro no cambia los defaults existentes de la rama ni
aprueba publicarla. Con éxito tampoco se activa automáticamente: se requerirá
validación nueva con datos reales. No repetir para favorecer una regla.
