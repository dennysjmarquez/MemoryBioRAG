# Trabajo 2: rutas confirmadas en sombra

```sh
OPENBLAS_NUM_THREADS=1 python scripts/experimentos/medir_rutas_correccion.py \
  --db /ruta/respaldo.db --cases /ruta/privada/rutas.json > informe-rutas.json
```

```json
[
  {"target":"episodio1", "split":"taught",
   "train":{"text":"consulta que falló","context":"pista previa"},
   "success":"formulación posterior cuyo resultado se confirmó",
   "hard_negatives":["id_distractor_confirmado"],
   "heldout":{"text":"tercera formulación reservada","context":"pista disponible al consultar"},
   "negatives":[{"text":"consulta cercana de otro episodio","context":"pista distinta"}]},
  {"target":"episodio2", "split":"unseen",
   "heldout":{"text":"consulta reservada"}, "negatives":[{"text":"consulta cercana"}]}
]
```

IDs únicos y activos. Confirmar localmente el destino de `success` y los negativos; el script no verifica afirmaciones humanas. No publicar los casos ni el informe privado. `unseen` se excluye del ajuste y no crea rutas; esta primera variante apunta a IDs enseñados, de modo que cualquier acierto en un no enseñado puede venir de la preselección léxica y no demuestra transferencia de la ruta.

Motor nativo en su configuración habitual como control, sin un límite artificial de trabajo SQL. Los otros tres brazos conservan su página y comparan sobre el **mismo máximo adicional** de 32 sondas, 256 entradas y 64 evaluaciones, no un presupuesto acumulado entre brazos. Firma+trigramas usa todo el techo; alias y ruta reservan 8/64/16 y dejan 24/192/48 al mismo selector híbrido. Una evaluación de corrección cuenta incluso si el contexto la rechaza. Se reporta por separado latencia nativa y adicional. Cada variante se reconstruye sobre D y sobre D con 32 distractores sin relación. Los controles de colisiones se describen más abajo; no se presume invariancia. Las sugerencias no se convierten en confirmaciones ni desplazan una página pública llena.

El alias exige la frase fallida completa más contexto; la ruta registra la formulación exitosa confirmada además de la fallida y permite coincidencias parciales por palabras completas, siempre con una pista separada de contexto. **No es una red semántica ni cruza si no coincide ninguna palabra de ambas formulaciones.** El informe declara palabras y trigramas compartidos con ambas, solapamiento del contexto, y qué fuente y pistas abrieron cada ruta. Así se distingue una nueva ruta al ID frente a la consulta fallida de reutilizar vocabulario del éxito confirmado. Leer `summary` por split y brazo; `outside_raw_pool` mide propuestas suplementarias, no nuevos aciertos del top 5. Si `outside_raw_cases` es cero, el cruce no se evaluó.

## Controles de contexto y colisiones

Guardar `heldout.text` literal y `heldout.context` por separado, sin pegar el contexto también en el texto. Se ejecutan dos controles sobre copias independientes: `raw_pool_hit` mide `buscar_por_frase(text)` y `base_with_context.raw_pool_hit` mide `buscar_por_frase(text + context)`. La comparación principal conserva el contrato de consulta literal. Una recuperación fuera del bruto literal que ya aparece en el bruto concatenado no demuestra superioridad frente al motor con las mismas pistas. `outside_with_context_cases` y `outside_with_context_pool` permiten distinguirlo.

Además del relleno ajeno: `collision_corpus` añade texto que repite la formulación exitosa; `collision_routes` también inyecta rutas señuelo con los mismos activadores. Estas rutas no son confirmaciones reales y no se usan para ajustar pesos. `injected_suggestions` cuenta apariciones de IDs inyectados en sugerencias de cualquier consulta; no confundirlo con `target_false_positives`, que solo cubre el objetivo prohibido en negativos. Un selector que no puede distinguir dos rutas con las mismas pistas no debe confirmar un episodio; este stress test mide el problema, no lo oculta.

## Diseño de persistencia en `core/` (propuesto, no activado)

- Módulo `core/memory/correction_routes.py` con interfaces separadas para registrar una confirmación explícita, revocarla y proponer IDs en lectura. No inferir confirmación por proximidad en la sesión ni por clic; no escribir desde `buscar_por_frase`.
- Tabla versionada de correcciones con ID de evidencia/confirmación idempotente, ID de episodio y referencia a la revisión aplicable cuando exista, formulaciones y pistas autorizadas, procedencia, estado y fecha. Mantener acotada la retención de texto de sesión; no copiar el transcript. Una revocación invalida la ruta sin editar el recuerdo.
- Generar una estructura de listas acotadas por versión desde correcciones activas. Publicar la nueva versión atómicamente fuera de consulta; lectura usa una sola versión y se puede volver a la anterior sin tocar `largo_plazo`. No usar estados de ánimo ni vecindad como sustitutos de confirmación.
- Validar existencia, estado, revisión y filtros del llamador al devolver el original. La propuesta lleva los activadores y referencia a la corrección, nunca se trata como respuesta por sí sola. Si señales indistinguibles apuntan a varios originales, abstenerse de confirmar; medir qué se pierde antes de decidir una regla de promoción.
- Antes de migrar: pruebas de idempotencia, revocación, eliminación del episodio, aislamiento por sesión cuando corresponda y copia/restauración; verificar aporte y contaminación en los dos controles de contexto y en colisiones. Cualquier integración empieza desactivada y en sombra.

## Guardia de ambigüedad (sombra)

`learned_unguarded` conserva la política anterior. `learned` veta rutas con firma de activación idéntica hacia más de un ID, detectadas al construir el índice **antes** de cortar listas. También veta un destino cuando todas sus combinaciones observadas de pistas de consulta y contexto son compartidas por competidores evaluados; una pista adicional específica puede distinguirlo. No se usa el orden del ID ni una etiqueta de señuelo para desempatar. No se modifica el presupuesto de búsqueda ni se pretende detectar toda colisión oculta entre rutas no evaluadas. La guarda puede abstenerse también del objetivo correcto cuando la información no basta. No se usa una etiqueta negativa del banco en inferencia.

`injected_route_proposals` mide contaminación del canal de rutas; `injected_suggestions` sigue incluyendo la vía léxica y puede ser mayor incluso si la primera métrica está en cero. `queries_with_route_abstention` cuenta consultas donde se vetó alguna activación, no necesariamente toda la consulta. Comparar contra `learned_unguarded` en las cuatro condiciones, incluyendo aciertos limpios y costo.

## Respuesta a la auditoría de `2b41e7f`

El replay usa `core.memory.correction_routes.compose_suggestions`: un veto observado elimina el ID de ambas vías suplementarias. La página pública queda intacta aunque tenga huecos. `reintroduced_ambiguities` mide el contrato directamente; `blocked_lexical` explica los vetos y `injected_suggestions` sigue siendo necesario para contar señuelos que nunca fueron identificados como ambiguos.

`CorrectionStore` añade un ciclo experimental persistente y explícito: instalación, confirmación idempotente, revocación, snapshot por ámbito y revalidación del original activo. El llamador controla la transacción y debe confirmarla antes de reconstruir el snapshot. Una revocación invalida la generación anterior sin reentrenar: este almacén no alimenta pesos supervisados de la vía léxica. `suggest` está desactivado por defecto. Probado con SQLite y backup/restauración, pero **todavía no integrado a `lifecycle`, MCP, CLI ni a la búsqueda de producción**. El ámbito es un filtro lógico, no un mecanismo de autenticación; la autorización y los filtros/revisiones del llamador son trabajo pendiente. La revalidación del prototipo exige un ID activo, no garantiza identidad de revisión si se reutiliza un ID. No ejecutar `install` sobre una DB viva.

## Replay del ciclo persistente con el motor real

```sh
python scripts/experimentos/reproducir_ciclo_rutas.py \
  --db /ruta/respaldo.db --cases /ruta/privada/rutas.json > informe-ciclo.json
```

El ejecutor instala y registra confirmaciones exclusivamente en copias temporales. Por consulta, restaura copias independientes para tres estados: apagado, encendido y con la corrección del objetivo revocada. `search_with_corrections` llama al motor real en los tres estados con el mismo texto literal y devuelve su página sin cambios; las rutas viven en `supplemental`, con original y evidencia en el adaptador. El informe privado omite el contenido original y retiene IDs/pistas. El adaptador requiere ámbito, snapshot y filtro explícitos al encenderse. El replay autoriza solo los IDs enseñados del banco; no sustituye la futura autorización CLI/MCP. Usar snapshots solo con la misma base y después de confirmar las transacciones.

Criterios de esta etapa: `public_page_changes=0`, `revoked_target_suggestions=0`, negativos limpios y rescates observados antes de revocar. Este comando no vuelve a medir el brazo léxico combinado ni colisiones: usar también `medir_rutas_correccion.py`. El adaptador no cambia `buscar_por_frase`, no añade migraciones automáticas ni habilita la función en producción. Antes de integrar una interfaz habitual quedan autorización, validación de revisión/identidad y una corrida local de los dos informes.

## Identidad y vigencia: dos controles distintos

La instalación explícita añade un sello al confirmar: ID interno, fecha de creación, categoría y contenido del original activo. Antes de sugerir se compara el sello con el original de hoy y solo se incluye evidencia vinculada al mismo sello. Editar el contenido o borrar y recrear el concepto con otro ID interno invalida la sugerencia. Las confirmaciones de un esquema anterior sin sello quedan inertes y necesitan una nueva confirmación con otro ID, no un resellado automático. El snapshot está ligado al identificador del almacén (que se conserva al respaldar). No es una firma criptográfica de origen ni sustituye `ctx_revisions`.

El adaptador en sombra admite `ledger` y `contextual_query` explícitos para una definición declarada por el llamador. Reusa `core.contextual.selector` para emitir `contextual_evidence`: resuelto, conflicto, falta de evidencia o falta de recuperación, respetando sustituciones confirmadas. No deduce entidades, fechas o autoridad a partir del parecido; no toca la página base ni dice que obtener una propuesta equivale a tener una definición vigente. Esta decisión contextual es adicional y no se incluye en el presupuesto cronometrado del índice de rutas. La autorización de ambos ámbitos sigue a cargo del llamador. Apertura de secciones/tablas y cobertura de reglas todavía no forman parte de este adaptador.

## Abrir secciones y comprobar cobertura declarada

El adaptador opcional acepta `required_sections`, `section_references` y un `section_filter` explícito. El llamador aporta un contrato de hasta ocho requisitos no vacíos y sus referencias autorizadas (ID interno, concepto, rango de caracteres y hash del extracto esperado). Se abre la sección exacta en el original activo, no su vista previa. Una referencia no autorizada no dispara lectura; una sección desplazada o editada queda sin verificar salvo que se vuelva a declarar correctamente. Se hacen hasta ocho lecturas de fragmentos de 4096 caracteres; **esto limita llamadas y tamaño devuelto, no garantiza el costo interno de `substr` de SQLite**.

`source_evidence` separa pasajes verificados de requisitos faltantes y devuelve procedencia. `evidence_ready` solo indica que el contrato declarado se cubrió y, si se pidió una decisión de vigencia, que se resolvió; no certifica que todas las reglas del mundo estén declaradas ni que las referencias sean semánticamente pertinentes. El filtro del llamador debe comprobar autorización, pertinencia y vigencia de cada referencia; la API no deduce relaciones tabla/columna ni aprueba una respuesta por sí sola. No se genera un catálogo automático ni se activa CLI/MCP. Las pruebas cubren abrir la tabla ausente de la vista previa, detectar que falta la tercera regla, denegar sin leer y no confundir un extracto editado con el previamente declarado.

### Entrada local para evidencias y política del operador

```sh
python scripts/experimentos/verificar_evidencia_local.py \
  --db /ruta/respaldo.db --request /ruta/privada/pedido.json \
  --policy /ruta/privada/politica.json > informe-evidencia.json
```

`pedido.json` declara `scope`, `text`, `required_sections` y `sections` (lista de objetos `{"ref": {"requirement": "formula", "node": "ingresos_2026", "source_id": 42, "start": 0, "length": 100, "sha256": "…"}}`). Los offsets son de caracteres Unicode. Los extractos se incluyen en el informe privado. El archivo de política **lo controla el operador**, no el texto de consulta ni el agente:

```json
{"finanzas": {"nodes": ["ingresos_2026"], "requirements": {"formula": {"entity": "ingresos", "attribute": "formula", "at": 1780000000}, "tabla": "static"}}}
```

Una definición fechada requiere resolución explícita de vigencia en el ámbito de la política. Si solo se referencia la ficha sustituida, no se abre ese pasaje; el control devuelve `retrieval_gap`. `static` autoriza comprobar una sección como texto, **no** como afirmación vigente. No se muestran fragmentos ni IDs de fuentes fuera de la lista autorizada en el JSON del informe; la página nativa dentro del adaptador no se modifica. Esto es una entrada local para un operador confiable, no autenticación remota, no protección de logs de diagnóstico y no autorización apta para exponer por MCP. Las referencias siguen siendo explícitas: no se generan ni se curan solas. Todo se ejecuta sobre una copia temporal del respaldo.

### Comparación conjunta: recuperar, autorizar y abrir

Añadir `--confirmations /ruta/privada/confirmaciones.json` al verificador local. Es una lista no vacía de objetos `{"confirmation":"id-confirmación", "scope":"finanzas", "target":"ingresos_2026", "failed":"consulta fallida", "successful":"reformulación confirmada", "context":"pista que existía entonces"}`. Los IDs tienen que ser nuevos e idempotentes dentro de la copia y el destino debe estar autorizado por la política. Nunca incluir la consulta reservada como confirmación.

El comando ejecuta `baseline`, `enabled` y `revoked` sobre tres copias de la misma semilla. En esta modalidad, una referencia del manifiesto **no basta para abrir** el extracto: primero el ID debe llegar en la página base o como sugerencia autorizada de corrección. Luego siguen siendo obligatorios política, vigencia cuando aplica y verificación del extracto. El flujo compara la página visible dentro de la política (`authorized_page_unchanged`), los IDs suplementarios autorizados y los requisitos verificados. Con rutas revocadas se retiran las confirmaciones agregadas por el replay, no otras correcciones preexistentes. Esta comparación no mide por sí sola el pool bruto, la vía léxica combinada ni colisiones; conservar los otros dos informes para esos controles.

### Control de copias léxicas sin ruta competidora

`learned_duplicate_guard` conserva la guardia de rutas y añade un veto suplementario: si varios recuerdos activos tienen exactamente el mismo contenido tras normalizar Unicode, espacios y mayúsculas, no elige un representante por ID desde la vía léxica. Una ruta no ambigua puede corroborar uno de esos IDs. No cambia la página base. `learned` conserva la política anterior para comparar; revisar `supplemental_rescues`, `supplemental_rank1`, `duplicate_vetoes`, `injected_suggestions` e invariancia en cada condición. El conjunto de duplicados se reconstruye sobre cada corpus. Se hacen hasta cinco comprobaciones de pertenencia adicionales por consulta (`duplicate_checks`), sin lecturas de listas ni scoring adicional. Esto prueba copias textuales, no paráfrasis ni colisiones de vocabulario con contenido realmente distinto; también puede suprimir duplicados legítimos, por eso permanece experimental.

## Paquete de entrega al auditor

En el mismo checkout y con el banco reservado local, generar tres informes privados: `medir_rutas_correccion.py` (rutas y colisiones), `reproducir_ciclo_rutas.py` (ciclo persistente), y `verificar_evidencia_local.py --confirmations …` (evidencia conjunta). Los dos primeros usan `--db … --cases …`; el tercero usa el pedido, la política y las confirmaciones descritas arriba. No subir los JSON crudos: incluyen IDs, pistas o extractos.

```sh
python scripts/experimentos/resumir_auditoria_cortical.py \
  --routes informe-rutas.json --lifecycle informe-ciclo.json \
  --evidence informe-conjunto.json > resumen-auditoria.json
```

El resumen exporta métricas agregadas y controles fijos, no evidencia ni identificadores del banco. `--evidence` puede omitirse: su control queda sin evaluar (`null`). `outside_raw_status=not_evaluated` no es un éxito. El resumidor no certifica que los tres insumos provengan del mismo commit, respaldo o banco; documentar esos datos para el auditor. `publication_ready` queda en falso incluso si pasan los controles medidos: siguen pendientes revisión de procedencia, autorización/integración del llamador y QA de release. Un cambio en `work_changes` u orden en colisiones no debe ocultarse detrás de cero falsos positivos del objetivo.

### Cobertura fijada por el operador

Para impedir que el propio pedido defina una lista incompleta y aun así obtenga `evidence_ready`, el ámbito de la política puede incluir `"contracts": {"mrr": ["trials", "divisa", "comision"]}`. En ese modo el pedido selecciona `"contract": "mrr"` y no puede reducir sus requisitos con `required_sections`; los pasajes se siguen proporcionando en `sections`. Si el contrato no está autorizado, se rechaza antes de buscar. Los ámbitos sin `contracts` conservan el modo exploratorio de cobertura declarada por el pedido. Ninguno infiere relaciones causales de una cadena de asociaciones.

### Un solo comando de auditoría local

```sh
OPENBLAS_NUM_THREADS=1 python scripts/experimentos/ejecutar_auditoria_cortical.py \
  --db /ruta/respaldo.db --cases /ruta/privada/rutas.json \
  > resumen-auditoria.json 2> auditoria-privada.log
```

Añadir juntos `--request`, `--policy` y `--confirmations` para incluir la evidencia conjunta. El ejecutor congela el respaldo una vez y ejecuta los controles desde esa semilla. El resumen registra el commit, si hay cambios locales, y cantidades de casos por grupo; no saca IDs, textos ni rutas de archivos. El log de diagnóstico puede ser privado. Ejecutar desde un checkout limpio para atribuir el resultado al commit y compartir solo el resumen. Sin el pedido de evidencia, ese control sigue no evaluado. Esto prepara una revisión; no sustituye QA ni autoriza publicación.

### Preparación opcional mediante lifecycle

Para un **respaldo aislado**: `python -m core.lifecycle --prepare-correction-shadow --db /ruta/respaldo.db`. El paso aditivo toma la exclusión de mantenimiento de `database_access`, prepara en transacción, verifica `quick_check` y no habilita la lectura. No forma parte de `STEPS` por defecto; requiere ruta explícita y rechaza la DB configurada como activa. Esa comparación no sustituye la responsabilidad del operador de elegir un respaldo. No hay cambio en instalación, actualización, CLI habitual o MCP. El paso no valida aún autorización del llamador ni ejecuta QA de publicación.

### Autorización antes de abrir una sugerencia

El adaptador encendido exige `authorize_node(ID)` además del filtro posterior. `CorrectionStore.suggest` comprueba esa autorización **antes** de leer el contenido original, incluso cuando la ruta está confirmada. La búsqueda base sigue siendo la del llamador y no se transforma en un control de acceso: una interfaz con varios usuarios tiene que aplicar su propia política a esa página también. El replay local pasa su lista autorizada explícita. Este control no autentica usuarios ni conecta MCP, y una propuesta denegada puede seguir ocupando un puesto en el conjunto cortical evaluado antes del filtro.

### Entrada CLI instalada

El mismo verificador local también está disponible como `biorag evidencia-sombra --db /ruta/respaldo.db --request pedido.json --policy politica.json` (y admite `--confirmations`). Requiere un respaldo existente y rechaza la ruta y los enlaces al archivo de la base activa configurada. Lee el origen con un lease compartido y hace el trabajo en copias temporales. No cambia `biorag buscar`, ni expone una herramienta MCP. La política es para un operador local confiable, no para un agente remoto que pueda elegir su propio archivo de autorización.

### Hardening posterior a la auditoría de `37ff8f4`

`evidencia-sombra` y `core.lifecycle --prepare-correction-shadow` comparten la validación de respaldo: expanden `~`, resuelven enlaces simbólicos y comparan identidad de archivo para rechazar enlaces duros a la base activa configurada. Esto no convierte un archivo arbitrario en respaldo verificado. En la vía de rutas, una palabra vacía del conjunto existente de BioRAG o un token de uno o dos caracteres ya no abre una sonda ni satisface la pista independiente de contexto. No se añadió un diccionario de dominio. Al cambiar las señales elegibles se debe volver a medir recall y contaminación, sin dar por transferidos los resultados anteriores.

No promover esta rama por reemplazo de árbol: preparar un port selectivo sobre la versión de destino y verificar sus cambios de actualizador, empaquetado y releases. El mantenedor debe fijar un checkout limpio del candidato antes de repetir QA y consolidar los informes de respaldo real. La preparación opcional sigue fuera de los pasos de instalación normales y no hay activación para la base viva. La evidencia real con política `static` valida apertura/revocación del extracto, no vigencia dinámica. Las colisiones y `outside_raw_cases=0` siguen siendo resultados abiertos, no un gate aprobado.

### Trazabilidad de rutas confirmadas en MCP local

`recordar` expone `trazabilidad.rutas_correccion` en la primera página con el
canal habilitado. `estado` puede ser `consulta_no_elegible`, `sin_coincidencia`,
`con_sugerencias` o `error_lectura`. Este último indica un fallo interno de
lectura (por ejemplo, falta el esquema): `aportadas` queda en cero y la lista
de sugerencias confirmadas queda vacía, sin texto de excepción ni rutas de
archivos. La búsqueda base y el canal cortical siguen su curso. Si el canal
está apagado, el bloque de rutas no se emite.

### Candidato: sugerencias corticales sin rutas previas

El MCP local por stdio separa `sugerencias_corticales` (propuestas no confirmadas)
de `sugerencias_confirmadas`. El arranque MCP local intenta construir el índice una sola vez usando una conexión
de solo lectura; `consolidar`/`sueno` lo refresca. `recordar` no lo construye. Si el
corpus cambia, el canal cortical se abstiene hasta el siguiente refresco. La migración
estándar instala un contador de generación para detectar cambios de firma,
contenido, identidad, categoría o estado, incluso desde otra conexión.

La consulta usa 32 sondas / 256 entradas / 64 evaluaciones como máximo. El corte
provisional permanece en 0,30. Se descartan resultados base, contexto expandido y
sugerencias confirmadas antes de devolver las propuestas. Se comprueba estado
activo y categoría en SQLite. Se mantienen los filtros de elegibilidad de MCP
local y la vista previa. `trazabilidad.cortical` distingue índice ausente,
desactualizado y evaluación; `[]` no significa que se recorrió toda la memoria.

No confundir el coste de preparar y ajustar el índice en `sueno` con el coste de
consulta, ni tomar el umbral como prueba de precisión. Están pendientes la
medición real sin rutas, las colisiones y la QA canónica de este candidato.

### Episodios latentes en MCP local

Cada proceso stdio guarda episodios tentativos en RAM por `AGENT_NAME` (o por
proceso cuando no se configuró el nombre). No lee el historial de otros procesos.
Una primera búsqueda, vacía o no, queda como observación, no como etiqueta de
fallo. Una reformulación con tema independiente compartido conserva hasta cinco
candidatos nuevos respecto de la primera página, con sellos. Una vinculación
explícita debe identificar uno solo de ellos, sin saber su ID al buscar. Para
promoverlo se exige una vinculación explícita nueva que incluya el recuerdo.
Silencio, abrir el recuerdo o un score alto no bastan. Una nueva búsqueda elegible
puede descartar la cadena. Al consolidar se verifica ámbito e identidad SQLite,
sello del original, duplicados exactos y conflicto con rutas existentes o
revocadas; la confirmación queda identificada por el prefijo `latente-`.

### Auditoría de las dos vías en un respaldo

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/experimentos/auditar_cortical_mcp.py \
  --db /ruta/respaldo.db --cases /ruta/rutas.json > resumen-cortical-mcp.json 2> auditoria-privada.log
```

El auditor congela el respaldo en solo lectura y modifica solo derivados
eliminables. Usa el código de las herramientas MCP en proceso, no una sesión
real de un cliente. En la vía cortical vacía las rutas **en los derivados**,
compara encendido/apagado por consulta y repite con 32 inyecciones deliberadas.
Los sustantivos del replay provienen del contexto o del texto de cada caso; no
usan el ID objetivo. Distingue falso positivo del objetivo prohibido de cualquier
sugerencia en un negativo, que no equivale por sí sola a error juzgado.

Para el ciclo latente usa el fallo y la reformulación exitosa registrados
en una copia independiente por control. Si MCP no admite la secuencia como
latente, no fuerza una promoción: `not_admitted` no cuenta como un control de
promoción aprobado. Si la admite, compara acción, omisión de acción,
reformulación y revocación previa a través de `vincular` y `sueno`. La revocación
posterior se comprueba en el estado persistido. No se envían textos, IDs ni
extractos en el JSON agregado; no compartir el log privado.

El índice excluye todos los miembros de cada grupo de contenido copiado exacto
(tras normalizar Unicode, mayúsculas y espacios) antes de entrenar y construir
listas. La salida exige una coincidencia léxica de consulta y una palabra
independiente del contexto corroborada en el contenido. No cambia el umbral
0,30. No se presume que la guarda cubra copias parciales o paráfrasis.

### Siguiente validación: un banco nuevo de episodios

Una ruta promovida en `sueno` queda **activa y persistida en SQLite**; no caduca
al cerrar MCP ni al acabar los cinco minutos del episodio en RAM. Esa ventana
solo limita la admisión del episodio. El auditor revoca deliberadamente cada
ruta aprendida en una copia, para medir el efecto; no es parte del flujo normal.
Un cambio del sello del recuerdo puede impedir la sugerencia aunque la fila no
esté revocada. Las rutas creadas sobre un respaldo no se importan a la DB viva.

Para comparar contra la competencia vigente, generar una copia consistente y
reciente de la DB operativa con SQLite Backup, y usarla como `--db`. No usar la
DB operativa directamente. Preparar un banco distinto, con más de cuatro casos
enseñados; cada caso necesita fallo, reformulación, tercera consulta reservada,
contexto y negativos. Incluir nodos nuevos o que compitan con el objetivo, no
solo éxitos fáciles. No ajustar reglas después de ver las consultas reservadas.
El control de reutilización rechaza IDs y formulaciones normalizadas idénticas,
pero la independencia semántica todavía necesita revisión del banco.

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/experimentos/auditar_cortical_mcp.py \
  --routes-only --db /ruta/copia-reciente.db --cases /ruta/banco-nuevo.json \
  --exclude-exposed /ruta/rutas-anteriores.json > resumen-rutas.json 2> auditoria-privada.log
```

Leer como tasas separadas: promovidas sobre intentos; transferencia exclusiva
sobre rutas evaluadas y sobre todos los intentos; revocación limpia sobre las
rutas evaluadas que sí aportaron; página base idéntica en cada par. Los controles
sin acción, con reformulación posterior y con revocación previa se contabilizan
sobre los casos admitidos. Un control que no se ejecutó no cuenta como éxito.
`cortical: null` significa no evaluado, no cero falsos positivos. Compartir solo
el resumen agregado.

### Lectura durante una transacción de búsqueda

Con `BIORAG_NO_LOG=1`, la búsqueda base puede dejar una transacción abierta.
El suplemento no corrige ese comportamiento ni confirma o revierte la
transacción del llamador: usa otra conexión SQLite de solo lectura cuando
hay un archivo disponible. Solo ve cambios confirmados; una revocación
pendiente se hace efectiva para ese lector después del `COMMIT`.

Si no se puede leer (por ejemplo, por bloqueo; espera máxima configurada de
50 ms para bloqueos SQLite), se omite el suplemento sin alterar la página
base. El diagnóstico `DEBUG` no incluye consultas, rutas de archivos ni
contenido. Una base sin archivo no permite este camino alternativo. Esto no
constituye validación de concurrencia con varios escritores y WAL.
