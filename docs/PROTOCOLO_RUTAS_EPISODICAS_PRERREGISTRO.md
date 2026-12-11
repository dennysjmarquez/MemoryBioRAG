# Prerregistro: transferencia de rutas episódicas v1

Fijado antes de seleccionar el banco nuevo o ver sus resultados. Desarrollo en
Arena; este protocolo no autoriza merge, release, activación ni acceso a la DB viva.

## Banco y congelación

- Fijar **8 episodios nuevos** de corrección. Si no se reúnen ocho, no iniciar el
  examen confirmatorio. Cada episodio declara un ID objetivo activo distinto,
  intento fallido o pobre, reformulación exitosa, pista de contexto independiente,
  tercera consulta reservada y al menos un negativo plausible. Una sola tercera
  consulta por episodio es primaria; no se elige la que mejor salga.
- Seleccionar por evidencia histórica y sin ejecutar el candidato sobre las
  consultas reservadas. Excluir objetivos y formulaciones normalizadas de los
  bancos expuestos (`--exclude-exposed`) y revisar manualmente que no sean
  versiones del mismo episodio. Si hay más de ocho elegibles, escoger los ocho
  primeros por orden cronológico del episodio; no escoger por resultado. No
  usar el banco para cambiar reglas, umbrales o pesos.
- Crear una copia consistente reciente de la base operativa mediante SQLite
  Backup, hacer `quick_check`, y congelarla junto con el banco privado. Registrar
  commit limpio, fecha de copia y huellas SHA-256 de los archivos antes de correr.
  Ejecutar solo sobre derivados descartables de esa copia. No usar el snapshot
  oficial como sustituto del corpus operativo ni abrir la base viva en el auditor.

## Comparación emparejada

1. Cada episodio empieza sin rutas en su derivado. Reproducir el fallo y la
   reformulación, registrar la vinculación prevista y ejecutar `sueno`. No
   confirmar a mano ni forzar una admisión. Registrar admitido, acción observada
   y promovido. Los controles sin acción, con reformulación posterior y con
   revocación previa arrancan de derivados independientes del mismo origen.
2. Congelar el estado **posterior al mismo `sueno`**, incluido el mismo grafo y
   contenido. Para la tercera consulta hacer tres derivados: **sin rutas**
   (quitar las filas de rutas solamente en el derivado), **activa** (conservar la
   promoción), y **revocada** (revocar con `CorrectionStore`). No comparar contra
   una página anterior a `sueno`: también habrían cambiado las asociaciones.
3. Usar `--routes-only`: mismo código, consulta, pistas, orden y límite en los
   tres brazos; sin índice cortical ni reutilización de una copia ya consultada.
   Ejecutar también cada negativo en copia fresca del brazo activo. No buscar
   por ID artificial ni abrir manualmente el objetivo para mejorar el resultado.
4. Comparar IDs y orden de `resultados` y registrar diferencias de campos por
   separado, sin volcar datos privados. Si un campo depende del reloj, fijar el
   reloj de evaluación para las tres llamadas, no descartar el delta después.

## Métricas y decisión fijadas antes de medir

| Métrica | Numerador / denominador fijado |
|---|---|
| Aprendizaje | Rutas promovidas con acción / 8 intentos |
| Transferencia exclusiva | Objetivos ausentes en `resultados` y en las sugerencias del brazo sin rutas, presentes solo en la salida suplementaria con ruta activa / 8 intentos. Reportar además sobre rutas promovidas. |
| Revocación limpia | Rescates exclusivos cuyo aporte desaparece en revocado / rescates exclusivos. Si el denominador es cero: no evaluable, no aprobado. |
| Base intacta | Comparaciones de páginas idénticas / comparaciones realizadas, reportando IDs, orden y campos por separado. |
| Negativos y controles | Objetivos prohibidos sugeridos / negativos; cualquier sugerencia en negativos se informa aparte. Promociones indebidas / controles admitidos por brazo. |

**Éxito:** al menos **4/8** rutas promovidas y **3/8** rescates exclusivos; todos
los rescates exclusivos revocan limpiamente; **cero** diferencias en la página
base, objetivos prohibidos o promociones sin acción, tras reformular o tras
revocación previa. Cada brazo de control debe tener al menos un episodio admitido
que llegue a `sueno`. Umbrales para este banco de desarrollo, no una garantía de
recall general ni autorización de producción.

**Fracaso:** una corrida válida por debajo de esos mínimos o que rompa una
invariante. Reportar todos los ocho episodios en el denominador; que una ruta
no se admita o no ayude no permite reemplazar el caso. Si falla el entorno o
no se ejecuta un control requerido, el dictamen es **no concluyente** y se
conservan los datos; solo se repite con el mismo banco y protocolo al corregir
el fallo de ejecución. No se cambian criterios con el resultado a la vista.

## Integridad de la referencia

La ruta guarda formulaciones, contexto, ID y sello; no guarda el contenido del
recuerdo. Antes de sugerir, resuelve el nodo activo y verifica el sello (ID,
creación, categoría y contenido). Cambio, eliminación o estado dormido lo hacen
inelegible; el flujo de lectura no lo revive. Diferenciar **fila persistida** de
**ruta utilizable**: puede quedar una fila histórica inerte, no un recuerdo
duplicado. No purgar automáticamente las revocaciones que el guard necesita.
El próximo ensayo debe verificar también cambio de contenido y borrado en
copias; una referencia obsoleta que emita una sugerencia invalida el examen.

## Estado del ejecutor al prerregistrar

`118db6a` ya mide activa/revocada, transferencia y página base, pero aún se
debe añadir el tercer derivado explícito sin rutas, negativos para la vía
latente y los controles de ciclo de vida antes del examen confirmatorio.
No usar una salida anterior como cumplimiento de este protocolo. Publicar solo
conteos agregados; banco, huellas privadas si no se autorizan, y logs se quedan
locales.

## Adenda de proceso (antes de correr; mismos criterios)

1. **Selección ciega y reproducible.** Quien selecciona no recibe resultados
   de rutas. Un script ordena los elegibles por fecha histórica del episodio,
   con desempate por identificador local estable, y congela los primeros ocho.
   Después de seleccionar y antes de correr, valida en la copia congelada que
   los ocho objetivos existen y están activos, y registra SHA-256 del banco y
   de la copia. Si alguno no está activo o falta, se declara inválido en el
   preflight: no se inicia el examen confirmatorio ni se reemplaza el caso tras
   ver resultados. La independencia semántica de los episodios se comprueba
   sin ejecutar la búsqueda reservada. Fechas, IDs y huellas se quedan locales.
2. **Entorno congelado.** Registrar commit limpio, versión exacta de Python y
   NumPy, `OPENBLAS_NUM_THREADS=1` y un instante UTC fijado antes del replay.
   Usar el mismo reloj de evaluación para las salidas de los tres brazos;
   mantener el reloj monotónico de la ventana del episodio independiente.
   Ejecutar los ocho completos, sin inspección parcial de métricas, stop
   anticipado por desempeño ni ajuste del banco. El avance puede mostrar
   conteos de casos procesados, no sus resultados.
3. **Matriz obligatoria, además de los agregados.** Entregar exactamente ocho
   filas pseudonimizadas `E01` a `E08`, en orden congelado, con: aprendida,
   objetivo sugerido sin rutas / activa / revocada, rescate exclusivo,
   revocación limpia y página base intacta. Mostrar `no evaluable` con el motivo
   si falta una observación; no convertirla en `no`. No incluir consultas,
   contenido, fechas, IDs ni correspondencias. Reportar las ocho filas y
   los tres brazos incluso si el veredicto es fracaso.
4. **Discordancia pareada.** Contar `activa sí / sin rutas sí`, `activa sí /
   sin rutas no`, `activa no / sin rutas sí`, `activa no / sin rutas no`, más
   `no evaluable`. El evento es que se sugirió el objetivo en ese brazo; la
   métrica primaria de rescate exclusivo exige además que el objetivo esté
   ausente de los resultados base. La tabla no sustituye esa métrica.
5. **Referencias obsoletas.** Desde el mismo estado con ruta activa, ejecutar
   tres controles independientes en copias: cambiar el contenido, borrar el
   nodo y pasar el nodo a dormido. Comparar con el brazo activo sin mutación
   para distinguir un control sensible de un cero no informativo. Cualquier
   sugerencia atribuible a una referencia obsoleta invalida el examen; si un
   control requerido no es evaluable, el dictamen no puede ser aprobado.

El selector ciego y el ejecutor de estos controles deben quedar probados antes
de aplicar el protocolo al respaldo real. No se ejecutó el banco nuevo al
registrar esta adenda.

## Ejecución local

Desde un checkout limpio, con las dependencias del proyecto instaladas,
verificar primero la herramienta sin datos privados:

```bash
python scripts/experimentos/humo_rutas_confirmatorio.py
```

El humo exige un rescate exclusivo que desaparezca al revocar, tres controles
obsoletos sin emisión, base intacta y ocho filas con tabla pareada. El resultado
«fracaso» es esperado en este juguete: verifica que el informe no lo oculta.

Para el examen, usar solo una **copia SQLite consistente y cerrada**, distinta
de la base operacional. Preparar localmente el conjunto histórico de candidatos
(una lista en el formato del auditor con `episode_at` ISO 8601 con zona y
`episode_id` estable por fila) y el banco de exclusión. Verificar independencia
de episodios, reserva de la tercera consulta y plausibilidad de negativos sin
consultar resultados. Fijar el instante UTC y mantener los tres archivos de
entrada inmutables entre ambos pasos.

```bash
export OPENBLAS_NUM_THREADS=1
args=(--routes-only --db "$COPIA_CONSISTENTE" --cases "$CANDIDATOS" \
      --exclude-exposed "$EXPUESTOS" --clock-utc "$INSTANTE_UTC")
python scripts/experimentos/auditar_cortical_mcp.py "${args[@]}" --freeze "$MANIFIESTO_PRIVADO" &&
python scripts/experimentos/auditar_cortical_mcp.py "${args[@]}" --frozen-manifest "$MANIFIESTO_PRIVADO" \
  > "$INFORME_JSON" 2> "$LOG_PRIVADO"
```

Compartir solo el informe JSON; no enviar candidatos, copia, manifiesto o log.

## Enmienda 2026-12-11 — reglas de captura fijadas antes de cualquier corrida

Fijada el 2026-12-11 (UTC), **sin resultados del examen a la vista**: el examen
confirmatorio no se ejecutó, y el banco del primer preflight quedó declarado no
conforme (registro en [la guía de captura](CAPTURA_PROSPECTIVA_RUTAS.md)). Esta
enmienda **no cambia** métricas, umbrales, mínimos ni el flujo de la v1; añade
las reglas de captura, selección y anclaje que hasta ahora estaban solo en el
script local, y deja sin efecto ese primer banco y su manifiesto (se conservan
en privado, sin sobrescribirlos). No contiene consultas, identificadores de
recuerdo ni rutas: solo reglas y conteos. Se congela con su commit.

### Desviaciones declaradas respecto a v1

La v1 dice, en *Banco y congelación*: «No usar el banco para cambiar reglas,
umbrales o pesos», y en *Fracaso*: «No se cambian criterios con el resultado a
la vista». Este documento declara, para que quede antes de cualquier corrida:

1. **Los criterios de misma intención (A y B) y el cortador de cadenas se
   fijaron después de ver el primer banco**, al detectar falsos emparejamientos
   en él. No se fijaron sobre resultados de replay —el examen nunca se ejecutó—
   pero sí sobre este conjunto, así que no son previos al pool: son una
   corrección de captura hecha a ciegas respecto al examen y con la vista en
   la evidencia histórica.
2. **El umbral de genericidad de N4 también se fijó después de ver el primer
   banco** y se evaluó sobre este mismo conjunto. Por eso **no es un requisito
   de la v1**: queda como diagnóstico (N4), no como filtro de elegibilidad.
3. **La definición de negativo se rediseñó después de revisar los ocho
   negativos del primer banco** (2/8 plausibles). Ese rediseño (N1) es el
   motivo de esta enmienda; tampoco es previo al pool.
4. Ninguna de estas desviaciones cambia métricas, umbrales de éxito, mínimos ni
   el flujo de la v1, y ninguna se tomó con resultados del examen a la vista
   porque **no los hay**: el examen no se ejecutó.

### N1. Negativo plausible — regla mecánica

**Campos de `R` que se usan.** `R.text` es la consulta tal cual como la escribió
la persona (`query` de la llamada). `R.context` es el contexto que esa misma
llamada declaró: `contexto_ruta` explícito o, si no, `sustantivos_clave` +
`parafrasis` (la función `contexto_de` del pipeline). Nunca se inventa ni se
reconstruye a posteriori: es el contexto real de ese registro.

Un registro `R` del historial local sirve de negativo del episodio `E` solo si
se cumplen, en este orden:

1. `R` tiene consulta y salida parseables, y su objetivo es **distinto** del
   objetivo de `E`.
2. `R` no es consulta, reformulación ni tercera consulta de ningún episodio
   aceptado (comparación por `words()`), ni figura en el banco expuesto.
3. **Proximidad temática:** `route_cues(R.text) ∩ route_cues(E.train.context)`
   no vacío. El negativo habla del mismo terreno que el episodio, pero busca
   **otro** recuerdo: esa es la confusión plausible que el examen debe poder
   resistir. Compartir esa pista **localiza** candidatos; no basta por sí sola,
   y la distinción entre «tema cercano» y «mismo recuerdo» la garantizan los
   puntos 1 y 4, no la genericidad del token (ver justificación en N4).
4. Su objetivo existe y está **activo** en la copia congelada, con el mismo
   control que para los objetivos de los episodios.
5. **Gate de `local_suggestions` sobre el negativo:** `route_cues(R.context) −
   route_cues(R.text)` no vacío. Sin esa pista el gate no puede emitir nada y
   el control no mide nada.
6. **Pistas del auditor presentes antes de congelar:** `clues(R.text)` y
   `clues(R.context)` no vacíos. Esto es un **filtro de elegibilidad previo al
   freeze**, no un veredicto: un registro sin las pistas que el auditor
   necesita se descarta aquí, antes de congelar. Si un control obligatorio
   falta **después** de congelar, no se reemplaza el caso para salvar la
   corrida: se reporta como el veredicto que corresponda (N2 y v1).
7. **Desempate cronológico:** entre los que cumplen 1–6 se asigna el de **menor
   distancia temporal** con `E.episode_at`; si hay empate, el de fecha más
   antigua. Nunca se elige por calidad ni por el resultado de ninguna búsqueda.

Se asigna **un** negativo por episodio (el primero en el orden del punto 7).
Si se añadieran más, se hará por el mismo orden y sin mirar resultados.

**Si un episodio no tiene ningún registro que cumpla 1–7, ese episodio no
entra al banco y se pasa a captura nueva.** No se relaja esta regla, no se
redefine el punto 3 y no se redacta otra enmienda para salvar el conteo: si el
resultado es menos de ocho elegibles, no se reúnen ocho y no se inicia el
examen.

### N2. La comprobación de cero sugerencias es resultado, no filtro

La verificación de que ningún negativo emite sugerencia —y en particular la del
objetivo prohibido— se ejecuta **después**, sobre el brazo activo, y se
**reporta como resultado** del examen. En ningún caso se usa para aceptar,
rechazar o sustituir un negativo: si un negativo produce una sugerencia, se
informa y cuenta en su métrica; el episodio no se reemplaza, el negativo no se
reescribe y el banco no se vuelve a congelar para eliminar un caso desfavorable.

### N3. Misma intención — criterios A y B

Un episodio es elegible solo si la misma intención está demostrada en la
evidencia, no supuesta. Ambos criterios se evalúan con `route_cues` (tokens de
3 o más caracteres, sin palabras vacías):

- **A:** `route_cues(train.text) ∩ route_cues(success)` no vacío. La consulta
  fallida y la reformulación comparten terreno temático y se enuncian distinto.
- **B:** `route_cues(train.context) ∩ route_cues(target)` no vacío. El contexto
  declarado en el intento fallido apunta al recuerdo que después se encontró.

Si alguno de los dos queda vacío, la misma intención no está demostrada y el
episodio no entra al pool. La **genericidad** del cue compartido no es
requisito: se mide y se reporta como diagnóstico en N4.

### N4. Anclas genéricas — diagnóstico, no requisito de elegibilidad

**Condición declarada en «Desviaciones»:** este umbral se fijó después de ver
el primer banco y se evaluó sobre este mismo conjunto, así que **no se incorpora
como requisito de la v1**. Se conserva medido y reportado, para que la
solidez de las anclas sea visible, pero **no descarta episodios** en este
examen.

Definición del diagnóstico (dos condiciones):

1. **No es puramente numérica** (años y cifras no anclan un tema);
2. **Frecuencia documental < 5 %** entre las consultas parseadas del historial:
   aparece en menos de 1 de cada 20. Umbral elegido antes de cualquier corrida
   de replay; comprobado que entre 5 % y 10 % el resultado sobre este conjunto
   no cambia (a 15 % sí cambiaría).

El problema de una ancla de un solo token no es su longitud —`route_cues` ya
exige 3 caracteres— sino su **genericidad**: un token presente en una fracción
grande de las consultas no demuestra que ambas formulaciones buscaran lo mismo.

Efecto medido sobre el primer banco, solo en conteos: aplicado como filtro
habría descartado **3 de los 11** elegibles (2 sostenidos en un ancla con
frecuencia ≥ 14 % y 1 en un ancla puramente numérica), dejando 8 exactos. Al
no ser requisito, el pool de este preflight son los **11**, y el conteo final
lo decide N1.

**Por qué no se aplica este diagnóstico a N1.3.** En N1.3 el cue compartido
solo sirve para localizar candidatos dentro del mismo terreno temático; la
distinción entre «tema cercano» y «mismo recuerdo» la dan N1.1 (objetivo
distinto) y N1.4 (objetivo activo y verificado en la copia). Excluir por
genericidad no impediría ninguna confusión real —un cue genérico compartido
puede ser exactamente el terreno común que hace plausible la confusión— y
añadiría un corte evaluado sobre este mismo conjunto. Se mide, no se filtra.

### N5. Cortador de cadenas

Una consulta ya usada como `train.text` o `success` de un episodio aceptado no
puede reutilizarse en **ningún rol** (consulta, reformulación, tercera consulta
o negativo) de otro episodio: son versiones del mismo intento. Sobrevive el
episodio **más antiguo** (`episode_at` menor); si coincide la fecha, el de
identificador menor. Los negativos tampoco pueden coincidir con consulta,
reformulación ni tercera consulta de un episodio aceptado.

### N6. Desglose de las salidas no parseables del historial

**Desglose corregido.** El primer informe de cierre circuló con una
repartición informal (45 truncadas / 18 array / 47 respuestas de error = 110)
que **no reproducía el criterio de los lectores** y estaba incompleta. Queda
sustituida en su totalidad por la tabla siguiente, obtenida reclasificando cada
registro con el mismo código que descartó los registros. El desglose viejo no
debe usarse.

Los candidatos se extrajeron del historial local en solo lectura, con dos
lectores (una tabla por esquema). Al generar las cachés quedaron **201**
registros descartados por no ser parseables:

| Esquema | Registrado | Causa |
|---|---|---|
| `part` (2026-05-28 → 2026-11-01) | **138** | Salida en texto plano **sin cuerpo JSON** (sin una sola llave; longitudes 303–1705 caracteres). No hay `resultados` que parsear. |
| `session_part` (2026-11-23 → 2026-12-10) | **63** | Ver desglose siguiente. |

Reclasificación de `session_part` con el mismo código, sobre la DB actual: **64**
(cuerpos mutuamente exclusivos):

| Causa | Conteo |
|---|---|
| Cuerpo con llaves **sin** la marca `{"total"}` (la salida del bloque no es el resultado de la búsqueda, o viene envuelto en otro texto) | 42 |
| Cuerpo con la marca `{"total"}` pero JSON incompleto (cortado) | 15 |
| Cuerpo cuyo contenido es un array, no un objeto | 3 |
| Respuesta de error sin JSON | 2 |
| Texto sin JSON | 1 |
| Respuesta de error de formato de sustantivos clave | 1 |

Solo 16 de los 64 llevan la marca `{"total"}`; el resto no contiene el cuerpo
JSON de la búsqueda en absoluto, así que no hay nada que parsear aunque la
salida no esté cortada.

**Delta declarado:** la caché registra 63 y la reclasificación de hoy da 64.
Ninguna fila tiene `time_updated` posterior a la escritura de la caché, así que
el delta queda declarado y no resuelto; el informe usa el conteo vivo (202) y
conserva el registrado (201). Ninguno de estos registros se forzó ni se imputó:
quedaron **fuera del pool**, por lo que el pool no es el universo del
historial.

### N7. Selección y congelación del banco nuevo

1. **Una sola extracción identificada.** El banco nuevo se construye con **un
   solo origen** de historial, declarado en el manifiesto y en el registro
   local (cuál alimentó el banco); no se mezclan filas de dos esquemas en el
   mismo pool ni en los conteos. Los dos esquemas se siguen leyendo solo para
   el desglose de N6.
2. **Misma regla para todo el conjunto.** N1–N5 se aplican por igual a todos
   los candidatos de esa extracción, sin ejecutar búsquedas y sin usar el
   corte de genericidad de N4 como filtro.
3. **Selección ciega.** Ordenar por fecha histórica del episodio con desempate
   por identificador estable y congelar los **primeros ocho** con objetivos
   distintos.
4. **Conteo antes que congelado.** Si al aplicar N1 quedan **al menos ocho**
   elegibles, se congelan los ocho primeros. Si quedan **menos de ocho**, se
   informa el conteo, **no se congelan menos de ocho, no se relaja N1 y no se
   redacta otra enmienda**: se pasa a captura nueva (N1) y el examen no se
   inicia.
5. **Manifiesto nuevo.** Se genera con **nombre distinto**, sin sobrescribir
   el manifiesto anterior, con commit limpio, Python y NumPy registrados,
   `OPENBLAS_NUM_THREADS=1` e instante UTC fijado antes del replay, y los tres
   archivos de entrada inmutables entre `--freeze` y `--frozen-manifest`.
6. Los mínimos de la v1 y la prohibición de elegir por resultado no cambian.
   El examen **no se ejecuta** en este preflight.
