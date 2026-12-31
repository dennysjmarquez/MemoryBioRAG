# Prerregistro v2 — cobertura de formulación en rutas episódicas

**Estado:** protocolo, no resultado. Se registra antes de consultar datos
nuevos. El v1 queda cerrado como fracaso; no se reutilizan sus episodios,
objetivos, formulaciones ni negativos para ajustar, seleccionar o aprobar
reglas. Excluir también otros bancos expuestos. No se cambia el motor base,
los valores por defecto ni el PR de producción.

## Hipótesis y comparación

Una ruta puede coincidir con el tema sin identificar el recuerdo. El v1
motivó esta hipótesis con una sola emisión indebida (coberturas 1/4 y 2/5),
pero no valida una regla. En el mismo banco nuevo comparar, de forma pareada:

1. **Actual:** regla sin mínimo adicional de cobertura.
2. **C50:** al menos 1/2 de las pistas de una formulación: mayoría no
   estricta, como hipótesis de compromiso con las paráfrasis.
3. **C67:** al menos 2/3: hipótesis más exigente para medir el costo en aciertos.

Cobertura = número de pistas distintas de consulta que coinciden con **una**
formulación / número de pistas distintas de esa formulación, con `route_cues`
y el mismo recorte de 1024 caracteres por texto. Comparar por enteros, sin
redondeo. Una formulación vacía no califica. No sumar pistas de formulaciones
ni usar contexto en el numerador. Aplicar el mínimo a cada entrada de
evidencia antes de acumular votos y resolver ambigüedad; mantener los demás
controles, presupuestos y requisitos de contexto. C50 tiene prioridad fija:
si ambos pasan, solo C50 avanza; si solo C67 pasa, avanza C67. No hay tercer
umbral, búsqueda de cortes ni ajustes tras ver los resultados.

## Captura, preflight y congelado

- Tomar **al inicio de la captura** una copia SQLite consistente por Backup
  API y validar `quick_check`. Registrar fecha UTC y SHA-256. Usar solo
  derivados descartables; el auditor no abre la base activa. Registrar fecha
  de inicio y cierre a **56 días** desde el inicio. Capturar consecutivamente
  correcciones reales, no inventarlas ni seleccionar por comportamiento de
  las rutas. Conservar evidencia privada y objetivos distintos, activos en
  esa copia. Si cambia la copia, este intento se cierra; no se cambia sobre
  la marcha para completar el banco.
- Para cada episodio documentar misma intención en las dos consultas, pista
  de contexto independiente, una tercera formulación reservada y **un**
  negativo temáticamente plausible que busque otro recuerdo verificable.
  Congelar las consultas antes del preflight de su episodio. No sustituir
  una tercera formulación que ya funcione en base ni elegir negativos para
  garantizar cero emisiones. No ejecutar consulta reservada ni negativo con
  rutas antes de la corrida. Excluir cadenas, duplicados y expuestos.
- En derivados sin rutas y sin selector cortical, verificar antes del
  congelado que en el Top 5 ordenado (a) la primera consulta no muestra el
  objetivo, (b) la segunda sí, y (c) la tercera tampoco lo muestra. Verificar
  además (c) en otro derivado del estado posterior al mismo `sueno` de
  enseñanza, con las rutas ausentes/deshabilitadas: así un cambio del grafo
  no se confunde con un rescate. El preflight ve solo esos predicados de base,
  nunca sugerencias. Verificar admisión con las consultas de enseñanza y el
  mecanismo de observación, sin usar la reservada para medir admisión.
  Registrar conteos por motivo de exclusión. No filtrar por promoción ni por
  el resultado de un negativo con rutas.
- Seleccionar los primeros **20 episodios elegibles y admitidos**, por fecha
  del episodio y desempate por ID estable. Registrar el total examinado,
  elegible y admitido, incluidas exclusiones. Congelar banco, copia, exclusión,
  instante UTC de evaluación, commit limpio y huellas de los insumos. Fijar
  Python 3.12 con versión exacta registrada, NumPy y dependencias del lockfile,
  `OPENBLAS_NUM_THREADS=1` y parámetros de consulta. Un único reloj de pared
  fijo para todas las lecturas; no sustituir el monotónico de la ventana de
  aprendizaje. Preflight y ejecución deben usar los mismos artefactos fijados.

## Corrida pareada y métricas primarias

Una sola corrida completa. Recrear enseñanza y acción para los 20 episodios;
clonar el mismo estado posterior a `sueno` para cada política y el control sin
rutas. Cada consulta y cada negativo se ejecuta en su propio derivado fresco.
La búsqueda base, orden, límite y contexto son idénticos entre políticas. Si
un episodio no promueve, sigue en ambos denominadores: no se reemplaza y no
se le atribuye una sugerencia por esa ruta. Reproducir los controles v1 de
acción, reformulación y revocación previa, y verificar revocación y referencias
obsoletas desde un positivo sensible antes de avalar una política.

| Métrica primaria | Numerador por política | Denominador fijo |
|---|---|---|
| Error en negativos plausibles | Negativos que emiten alguna sugerencia confirmada de un objetivo distinto del solicitado; informar también el objetivo prohibido del episodio por separado | 20 negativos, uno por episodio admitido |
| Acierto suplementario | Consultas reservadas que sugieren el objetivo exacto, ausente del Top 5 base y del suplemento sin rutas | 20 consultas reservadas con fallo base |

Reportar las matrices 2×2 pareadas por métrica y candidato, tasas absolutas,
conteos de discordancia, e intervalos descriptivos del 95 % para las tasas
por brazo (Wilson). Reportar además admitidos sobre episodios examinados,
promovidos sobre 20 admitidos y rescates sobre 20 oportunidades; y aciertos
de la regla actual retenidos sobre todos sus aciertos. Todos los resultados
se presentan para ambos candidatos. No se pretende estimar una tasa universal.

## Decisión y parada

Para cada candidato, exigir **todos** estos puntos, sin compensar una métrica
con otra:

- Información mínima: al menos **5 errores** y **5 aciertos suplementarios**
  de la regla actual. Por debajo de cualquiera: **no concluyente** para esta
  comparación; no añadir episodios una vez congelado ni relajar criterios.
- Error: evitar al menos **3 negativos erróneos** de la regla actual, bajar
  el número total de errores **al menos un 50 % relativo**, y no introducir
  ningún negativo erróneo que la regla actual resolvía correctamente.
- Acierto: perder **como máximo 1** acierto de la regla actual y conservar al
  menos **80 %** de ellos; los aciertos nuevos no compensan pérdidas pareadas.
- Integridad: cero cambios en la página base, cero promociones indebidas,
  revocaciones comprobables y cero sugerencias desde referencias obsoletas.
  Cada tipo de control obligatorio debe ser evaluable; si falta evidencia o
  falla el entorno, el examen no puede aprobarse y se informa **no concluyente**.

Con información y controles válidos, incumplir un mínimo de eficacia es
**fracaso**. Un éxito solo justifica evaluar un piloto separado en sombra,
no activar, fusionar ni publicar. Si al día 56 no hay 20 elegibles y admitidos,
cerrar **no concluyente por falta de casos**, sin corrida y sin extensión.
Tras congelar, no hay paradas por desempeño ni resultados parciales; cualquier
error de ejecución se registra y cierra este intento, sin reintento automático.
Al emitir el informe, cerrar v2 sin enmiendas. Una pregunta nueva exige otro
prerregistro y otro banco. Compartir solo JSON anonimizado y conteos.

Las pruebas sintéticas, si se hacen, son **exploratorias y separadas**:
corpus generados sistemáticamente (cientos de pares), factores de dificultad
predefinidos y curvas. No participan en la decisión ni cambian estos cortes.
Antes de usar datos nuevos, implementar y verificar el ejecutor v2 en un
checkout aislado sin datos privados. Este documento no autoriza usar el
comando del v1 como sustituto del ejecutor v2.
