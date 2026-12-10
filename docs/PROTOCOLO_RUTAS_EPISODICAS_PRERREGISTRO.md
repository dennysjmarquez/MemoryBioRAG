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
