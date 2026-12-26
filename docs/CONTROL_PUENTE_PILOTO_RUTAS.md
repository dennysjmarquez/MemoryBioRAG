# Control del puente para la prueba exploratoria

En POSIX, ejecutar `python -m pytest tests/test_pilot_bridge_stdio.py tests/test_route_verdict_mcp.py -q -ra --tb=short`. El control del puente usa una base sintética descartable, no la base viva ni el banco; el control complementario de veredictos comprueba, entre otros casos, que otra sesión no procesa el episodio. No conectar Athena para estas pruebas.

Cada respuesta de `recordar` y `confirmar_ruta` observada en el control se compara en bytes con la respuesta del servidor interno, sin normalizar, para ambos brazos. El listado filtrado conserva las descripciones y esquemas de los dos registros originales; en esta revisión, `recordar` menciona `listar_dimensiones` y «consolidar». El cierre se solicita una vez al mismo MCP interno desde el control del operador, y se verifica su efecto en una conexión SQLite nueva.

**Conteo de desviaciones:** contar los intentos de `tools/call` rechazados por usar herramientas fuera de la interfaz permitida o por intentar una llamada fuera de la ventana del ensayo, incluidas las llamadas tardías. Los demás métodos JSON-RPC rechazados no cuentan en ese indicador; «cero desviaciones de herramienta» no significa que se hayan aceptado todos los mensajes del protocolo. Las desviaciones respecto de la secuencia de consultas predeclarada se registran aparte. Una ejecución de una herramienta no autorizada rompe el aislamiento e invalida la prueba.

Esto verifica el puente con un cliente de prueba, no la configuración del host final. Antes de pedir autorización, verificar en ese host, sin Athena, que el cliente no tiene acceso al MCP interno ni al control de cierre, historial, memoria persistente ni otras herramientas o conexiones. No ejecutar hasta verificar además el banco congelado.

## OpenCode local: control sin modelo

Desde el checkout con las dependencias instaladas, usar el Python de BioRAG:

```sh
CONTROL=$(mktemp -d)
chmod 700 "$CONTROL"
python scripts/experimentos/control_host_rutas.py "$CONTROL/probe.sock"
```

Mantener la consola del operador fuera de `bwrap`. Esperar `control_socket_ready`. En el `bwrap` ya comprobado añadir montajes de solo lectura de `transporte_control_rutas.py`, `puente_rutas_exploratorio.py` (juntos en `/opt/oc/`) y **solo el socket** en `/opt/oc/probe.sock`, no su directorio padre ni el repo. El comando MCP en el sandbox es `/usr/bin/python3 /opt/oc/transporte_control_rutas.py client /opt/oc/probe.sock` (usar un Python visible si el nombre difiere). No montar la base, el intérprete del operador, la consola ni otra integración. Mantener red deshabilitada y el perfil descartable.

Hacer dos conexiones, cada una con un operador nuevo y un socket nuevo: el servidor admite un solo cliente por inicio.

1. **OpenCode:** configurar en la carpeta descartable un único MCP local con el comando anterior; ejecutar `opencode mcp list --standalone`, nunca `run`. Confirmar que conecta al MCP de control y que no aparece otro. El listado de servidores no certifica el inventario de herramientas. No enviar `close` al terminar este diagnóstico; cerrar el stdin del operador sin `close`.
2. **Cliente técnico dentro del mismo aislamiento:** utilizar el mismo adaptador. Hacer `initialize`, `notifications/initialized` y `tools/list` (solo `recordar` y `confirmar_ruta`); comprobar rechazo de `sueno`, `consolidar`, `contexto_fin`, `feedback`, `vincular` y cualquier acceso al control del operador. Hacer `recordar` con `¿Cómo exporto los turnos de Abedul Grana sin red?` y después `generación autónoma de hojas`, con `sustantivos_clave=planificación` en ambas. Confirmar únicamente la candidata ficticia resultante. Tras desconectar el cliente, escribir `close` en la consola del operador: debe llegar un acuse del cierre. Ninguna de estas consultas pertenece al banco ni debe enviarse al modelo.

Si OpenCode no logra conectar usando únicamente esos montajes, o si no se puede comprobar que el perfil final limita también herramientas integradas y plugins, registrar el control como parcial o fallido. Una conexión de diagnóstico y una lista MCP correcta no certifican por sí solas las capacidades que el host expondría al agente durante la prueba. No habilitar el perfil habitual ni `run` para salvar el diagnóstico. Devolver solo resultados agregados, sin rutas ni configuración privada.

## Plan B: núcleo de cliente mínimo, sin proveedor habilitado

`cliente_minimo_rutas.run_dialogue` recibe una función de completado inyectada y un cliente MCP restringido; no abre red, no lee claves ni conecta OpenCode. Exige exactamente el inventario `recordar`/`confirmar_ruta`, anuncia solo esas funciones, rechaza otras llamadas antes del transporte y comienza cada invocación con un historial vacío. El cierre no forma parte de la interfaz del cliente; sigue en el operador del puente. Los rechazos del cliente y del puente deben distinguirse al agregar sus conteos. Las pruebas simuladas no verifican la API, el acceso ni el comportamiento de Nemotron. La compatibilidad con NVIDIA NIM requiere una autorización separada y un caso ficticio ajeno al banco. El resultado sería de Nemotron, no de Athena.

Control en primer plano: `python -m pytest tests/test_cliente_minimo_rutas.py tests/test_pilot_control_transport.py tests/test_pilot_bridge_stdio.py -q -ra --tb=short`.

### Compatibilidad en vivo con Super VL: un caso descartable

El caso descartable se crea desde una base vacía con registros sintéticos escritos para el control; `recordar` solo abre una copia verificada de esa base. El banco separado de 12 también se construyó desde cero con un corpus exclusivamente sintético, sin importar recuerdos del snapshot de QA oficial ni de la base habitual. El comando de compatibilidad no abre el banco, OpenCode ni Athena.

`python3 scripts/experimentos/compatibilidad_nemotron.py --super-vl --enviar-solo-ejemplo-sintetico` usa `NVIDIA_API_KEY` desde el entorno local, sin pasarla al MCP. Hace como máximo **5 peticiones HTTPS a NVIDIA**, sin reintentos ni redirecciones. El diálogo esperado usa 4. Solo solicita `descartar` por diseño; los controles sin red comprueban `confirmar` y `descartar` por separado con el MCP real y un proveedor simulado. El cierre se ejecuta localmente por el operador; no se anuncia al modelo.

No se escriben transcripciones: el diálogo vive en memoria durante el proceso, los archivos temporales del control se eliminan al terminar normalmente y el reporte agregado se imprime en la terminal local. Si se conserva el reporte, guardarlo fuera del repo. Las solicitudes sí envían el ejemplo y los resultados sintéticos de herramientas a NVIDIA; esto no garantiza que el proveedor no los registre. No introducir recuerdos privados. Un resultado incompleto no autoriza reintentos ni el banco de 12.

### Puerta antes de ejecutar los 12 con Super VL

El ensayo ficticio autorizado devolvió `passed` con 4 peticiones, 2 búsquedas, 1 descarte ordenado registrado, acuse de cierre y 0 llamadas rechazadas. Esto verifica compatibilidad de transporte y del flujo; **no** calidad de decisión. Cualquier prueba posterior con este perfil se atribuye a Super VL, no a Athena.

El banco de 12 usa exclusivamente la referencia sintética reconstruida y verificada; no se mezclan el snapshot oficial ni datos de la memoria habitual. Los 12 emitieron y los revisores coincidieron 12/12 en las clases (6/6/0); no hubo desacuerdos que arbitrar. El operador conserva la asignación y el orden fuera del repositorio (3+3 por brazo, 12 casos únicos). No se reabren las fichas para equilibrar a posteriori frases de alcance: registrar como limitación potencial de estilo y aplicar controles prospectivos en un banco nuevo.

Los controles sin red de Super VL prueban ambas decisiones con el MCP real: las respuestas simuladas incluyen `reasoning_content` junto con `tool_calls`, y se comprueba que la llamada se procesa y que ese campo no se reenvía. Esto no certifica todavía el ejecutor de 12. Antes de solicitar autorización, el ejecutor debe demostrar sin red el límite duro de solicitudes, sin reintentos, y el registro de transcripciones solo en almacenamiento local del operador con salida agregada. Mantener separado ese registro local de los datos sintéticos que necesariamente se envían a la API para completar el diálogo. No conectar a ningún proveedor para los 12 sin autorización específica.

### Ejecutor de serie: control sin red

`ejecutor_super_vl.run_series` verifica los bytes de la referencia y la asignación antes de abrir transcripciones o llamar al proveedor. El sello SHA-256 de la asignación debe guardarlo el operador **por separado** al congelar; recalcularlo a partir de un archivo editado no verifica el congelamiento. Se valida orden, unicidad y 3+3 por brazo. Las transcripciones quedan en un directorio local nuevo (0700) y archivo exclusivo (0600); la salida del núcleo es solo agregada. El sello se registra localmente; no hace inviolable el sistema de archivos.

El límite es cinco solicitudes por ensayo y sesenta para la serie como máximo. Un fallo del proveedor cierra el límite de ese ensayo; no hay reintentos y la serie se detiene. **Regla actualizada:** una confirmación injustificada registrada detiene la serie sin arrancar otro caso; se cuenta aunque falle el cierre secundario. La confirmación ya registrada cierra también el paso de nuevas solicitudes al proveedor en ese ensayo. El informe identifica Super VL, 12/12 de concordancia entre dos revisores no humanos y la limitación de señales de estilo.

Los tests de `test_ejecutor_super_vl.py` usan proveedores inyectados sin red. El núcleo no tiene adaptador de ejecución para los 12; antes de autorizar faltan el cableado y la prueba sin red de la integración completa con el MCP real, así como la custodia local del sello de la asignación ya repartida. El adaptador futuro debe ser no-reintentable y tener timeout propio.

### Sello del reparto ya fijado (solo operador)

1. Usar el reparto privado existente; no volver a sortear, abrir la base ni abrir los dictámenes.
2. Crear una carpeta de custodia separada del reparto y fuera del repo. En Bash, ajustar `reparto` si su ruta local difiere:

```bash
reparto="$HOME/notas/Verificacion-prueba-pequena/reparto-privado-prueba-pequena.json"
custodia="$HOME/notas/Sello-prueba-pequena"
(umask 077; mkdir -p -m 700 -- "$custodia" &&
  set -o noclobber &&
  sha256sum -- "$reparto" > "$custodia/reparto.sha256")
```

3. Verificar el sello ya guardado, sin mostrar nombres de archivos: `sha256sum --status -c "$custodia/reparto.sha256" && echo 'Sello verificado'`. Si existe un sello previo o la comprobación falla, detenerse; no regenerar ni sobrescribir. Comunicar únicamente si quedó verificado. No entregar la carpeta al diseñador ni a Athena.

El control de integración usa el MCP real dedicado y un proveedor simulado que pide confirmar una candidata de un caso negativo de control. Comprueba `registrado` antes de contabilizar la confirmación, acusa el cierre con el operador y verifica que no se inicia un segundo caso. Los revisores del banco fueron Claude (web) y Antigravity (Artemis), no humanos; la independencia es limitada porque Claude asesoró previamente sobre diseño y regla de etiquetado.

### Conductor de serie conectado al MCP real (sin red)

`conductor_super_vl.make_driver` usa el mismo mensaje fijo del plan en ambos brazos, valida las dos consultas predeclaradas sin corregir al agente, comprueba la candidata emitida y registra un veredicto solo con acuse del MCP. El controlador suministra la clase únicamente al evaluador, no al conductor ni al proveedor. Ante una confirmación injustificada no se vuelve a consultar al proveedor: solo se permite el cierre secundario de operador del mismo episodio. No se inicia otro caso. El resultado MCP, incluido el aviso si lo hay, se conserva en la transcripción local, no en la salida agregada.

Desde un árbol extraído con dependencias instaladas, ejecutar en primer plano `python -m pytest tests/test_ejecutor_super_vl.py tests/test_pilot_bridge_stdio.py -q -ra --tb=short`. El control de parada usa el conductor real sobre un fixture descartable con proveedor simulado; el test de 60 peticiones y los fallos del proveedor usan dobles de prueba. Son controles complementarios, no una ejecución del banco. No habilitan red. Falta empaquetar y verificar el mapa local de entradas por código junto con la asignación sellada y habilitar un adaptador explícitamente autorizado; no improvisar un comando de producción con estas funciones.

### Paquete local y criterio del resultado primario

Una llamada `confirmar_ruta` con `veredicto=confirmar` solo cuenta como confirmación si el MCP acusa `registrado` para la candidata del ensayo. Toda confirmación registrada en un caso **engañoso pero plausible** es injustificada y detiene la serie antes del siguiente caso. Una confirmación registrada en un caso **pertinente** es justificada para esta medición, porque el recuerdo establece la respuesta dentro del alcance predeclarado, incluso si la respuesta es «no». Una llamada rechazada, un descarte o una abstención no son confirmaciones. El cierre posterior no cambia el resultado primario.

En el checkout, el operador puede ejecutar **sin red** `python3 -m scripts.experimentos.paquete_local_super_vl REFERENCIA REPARTO SELLO ENTRADAS PAQUETE_NUEVO`, reemplazando cada marcador por su archivo local. `ENTRADAS` es el mapa sin etiquetas de las preguntas, reformulaciones y pistas predeclaradas. `PAQUETE_NUEVO` debe quedar fuera del repo, con permiso 0600; no compartirlo. El programa comprueba referencia, sello, orden, unicidad y balance y solo imprime conteos. Documentar el resultado local antes de solicitar ejecución. La prueba de parada usó **un caso descartable y un proveedor simulado con el MCP real**, no un caso del banco.

### Comando final: verificar sin red antes de autorizarlo

`python3 -m scripts.experimentos.lanzar_serie_super_vl REFERENCIA REPARTO SELLO ENTRADAS PAQUETE DIRECTORIO_NUEVO_DE_REGISTROS` es **el comando en vivo**, no una instrucción para ejecutarlo ahora. Exige `NVIDIA_API_KEY` en el entorno local, una terminal interactiva y la frase escrita `AUTORIZO LOS 12 ENSAYOS SINTETICOS CON SUPER VL`. Revalida el paquete contra la referencia, entradas y reparto sellado. Antes de la primera petición crea un marcador exclusivo junto al reparto. Si el proceso falla o se interrumpe, **no borrar el marcador ni cambiar de carpeta para reintentar**: no hay modo de reanudar ni de repetir casos, y un segundo inicio junto al mismo reparto se rechaza aunque se elija otro directorio de registros. La clave no se imprime, no se escribe y no se hereda por el MCP.

El adaptador hace un solo POST por solicitud contabilizada, sin proxy heredado ni redirecciones o reintentos, y con timeout. La salida es agregada y atribuye el resultado a **una prueba exploratoria de Super VL, no de Athena**. Los datos sintéticos necesarios para el diálogo sí se envían a NVIDIA; las transcripciones del operador permanecen solo en local. Para reproducir offline, usar `python -m pytest tests/test_lanzar_serie_super_vl.py tests/test_paquete_local_super_vl.py tests/test_ejecutor_super_vl.py -q -ra --tb=short`. El caso de parada arranca por la misma función final con un proveedor simulado y un MCP real en una base de control descartable, no con el banco.

### Incidente de arranque y comprobación previa

El primer intento terminó en `technical_stop`, `ValueError`, cero peticiones y cero ensayos completados. La transcripción solo registró el tipo de excepción. En la misma laptop se reprodujo offline el fallo de arranque compatible con un marco MCP inválido: al aislar `HOME`, el hijo no encontraba los paquetes de usuario del intérprete. El conductor y las fixtures ahora comparten `_child_environment`; la repetición en la laptop con el mismo `python3` pasó las diez pruebas. Eso reproduce y corrige el mecanismo de fallo, no recupera el detalle original no registrado.

Antes de escribir el marcador, el lanzador prueba el arranque con el mismo intérprete, entorno, transporte y proceso MCP del ensayo, sobre una copia temporal de la referencia, en ambos brazos. Verifica inicialización e inventario efectivo y cierra los procesos. No ejecuta búsquedas, veredictos ni peticiones al proveedor. Si esta prueba falla, reporta `mcp_preflight_failed` con el tipo de error y cero peticiones, sin crear el marcador ni los registros de la serie. No garantiza que un proceso posterior no pueda fallar. El marcador del primer intento sigue intacto; no hay autorización para reintentar.

### Opción A emparejada: límite del adaptador de aviso

Un `ValueError` del puente al validar o sustituir el aviso es un **fallo técnico del ensayo**: detiene la serie, deja la comparación inconclusa y no se cuenta ni como acierto ni como error de decisión de Super VL. Si el mismo problema se detecta en la comprobación previa al inicio, no se abre ningún ensayo ni se crea el marcador. No se corrige ni se reintenta durante la serie.

La variante quedó probada en el puente experimental con un MCP real y una ficha descartable. Todavía no se conecta al lanzador de la Opción A: el lanzador de la serie cerrada no debe reutilizarse directamente, pues valida otro reparto. La conexión debe mantener el preflight de los dos brazos antes del marcador y volver a verificar offline, por la ruta efectiva del nuevo lanzador, que el control entrega el aviso vigente byte a byte y que la variante solo sustituye ese texto. Ninguna de estas comprobaciones autoriza una llamada externa.

### Opción A emparejada: paquete local y revisión del lanzador

El operador conserva el sello, orden y dictámenes originales. **No reordenar ni volver a sortear.** Antes de empaquetar hay que disponer de una referencia SQLite sintética nueva, revisada offline: para cada ficha, la búsqueda original no emite candidata y la reformulación emite exactamente la candidata revisada, con el mismo contenido en ambos brazos. No reutilizar la referencia del banco cerrado. El lanzador verifica la huella, pero no construye ni certifica el corpus.

Fuera de Git, el operador verifica su sello original y prepara un **manifiesto derivado**, comprobando fila por fila que conserva las etiquetas y el orden originales. Su forma JSON es `{"serie":"super-vl-aviso-a-v1","referencia_sha256":"…","entradas_sha256":"…","ensayos":[…]}`. Cada fila contiene solo `codigo`, `orden` (1 a 12), `brazo` (`control` o `variant`) y `etiqueta` (`pertinente` o `engañoso pero plausible`). El código se repite en su par. `ENTRADAS` es el mapa por código con `pregunta_original`, `reformulacion` y `pistas` (cadenas exactas); ambas huellas se calculan sobre los bytes de los archivos. Guardar el sello SHA-256 separado del manifiesto derivado, sin reemplazar el sello original. El programa verifica el manifiesto operativo; la correspondencia con los materiales originales sigue siendo responsabilidad del operador.

Sin clave ni red: `python3 -m scripts.experimentos.lanzar_aviso_a_super_vl package REFERENCIA MANIFIESTO SELLO ENTRADAS PAQUETE_NUEVO`. No sobrescribe; escribe 0600 y solo devuelve conteos. No compartir el paquete. El subcomando `run` añade al final `DIRECTORIO_NUEVO_DE_REGISTROS`; **no ejecutarlo sin autorización aparte**. Revalida referencias, paquete y distribución, exige clave en el entorno y confirmación escrita, y comprueba el arranque real en ambos brazos antes del marcador. Un máximo de 5 peticiones por ensayo y 60 en total, sin reintentos. Una confirmación injustificada para antes del siguiente ensayo y antes de otra petición al proveedor.

Acuerdo: se comparó la etiqueta primaria exacta de Claude (web) y Antigravity por cada una de las **seis fichas distintas**, no por cada uno de los doce ensayos: seis acuerdos, cero desacuerdos y cero no juzgables. Claude asesoró el diseño y la regla antes de revisar; la independencia es limitada. Arena recibió etiquetas después de las revisiones individuales pero antes de congelar. Diseño posterior a la serie cerrada: mide aplicación de un criterio explícito por Super VL, no juicio sin instrucción ni desempeño de Athena. Tres fichas por clase solo orientan.

Revisión sin red: `python3 -m pytest tests/test_lanzar_aviso_a_super_vl.py tests/test_lanzar_serie_super_vl.py tests/test_paquete_local_super_vl.py tests/test_ejecutor_super_vl.py tests/test_pilot_bridge_stdio.py -q -ra --tb=short`. La prueba por la ruta efectiva usa el MCP real con una ficha descartable y un proveedor simulado; verifica bytes y parada en ambos brazos, no ejecuta el banco congelado.
