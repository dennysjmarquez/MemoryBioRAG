# Bitácora de decisiones de memoria asociativa

Este índice permite retomar el trabajo sin el historial del chat. Enlaza la decisión, su evidencia y sus límites. Una observación de laboratorio no es una autorización de despliegue.

## Tres piezas que no se deben confundir

| Pieza | Qué decide y por qué se conectó ahí | Evidencia y límite |
|---|---|---|
| **Fuerza de vínculo** | Solo escoge el peso inicial de nuevas aristas `co_ocurrencia` durante consolidación. Las reglas existentes deciden si nacen; peso inicial, refuerzo y poda son decisiones separadas. No se extendió el juez al guardado inmediato, a otros tipos ni a aristas existentes. Se conserva el peso histórico si el juez no puede decidir, no por el mero hecho de ver pocas señales. | [Contrato vigente y sonda previa](PROTOCOLO_COMPARACION_MEMORIA_ASOCIATIVA.md#peso-de-nacimiento-prueba-en-sombra-desarrollo), [cierre v36.3](CIERRE_VERSION_36_3.md#2-fuerza-de-vínculo-y-comunicaciones) y [piloto MCP](PILOTO_FUERZA_VINCULO_MCP.md): hubo rescates y una pérdida protegida. Dos aristas al tope en la prueba de cableado no demuestran saturación general. En `3fafc52`, el modelo con cinco señales nulas da aproximadamente 0,634; es un cálculo, no una frecuencia medida. [Comparación emparejada del peso de nacimiento](PRERREGISTRO_PESO_NACIMIENTO.md): diseñada, no ejecutada. |
| **Selector cortical** | Propone recuerdos en un suplemento, separado de las rutas confirmadas y de la página base. La consulta no reconstruye la caché; al detectar una versión distinta de la base, el canal se abstiene en vez de usar un índice viejo. | [Diseño en sombra](NEURONA_CORTICAL_SOMBRA.md), [márgenes y calibración](MARGEN_CORTICAL_DESARROLLO.md), [QA previa a publicación](QA_CORTICAL_PREPUBLICACION.md). El rescate fuera de candidatos brutos no quedó evaluado: un denominador vacío no significa cero errores ni mejora demostrada. |
| **Rutas de corrección** | Aprenden del par fallo → éxito con evidencia de una acción explícita. Son revocables y no reordenan la base. El suplemento y su diagnóstico no son otro motor de ranking. `error_lectura` distingue fallo interno de búsqueda sin coincidencias. | [Contrato y controles](RUTAS_CORRECCION.md#trazabilidad-de-rutas-confirmadas-en-mcp-local), [prerregistro v1](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md) y [cierre de v1](ESTADO_Y_SIGUIENTE_PASO.md). No se reutiliza v1 para ajustar umbrales. |

## Rutas: qué se descartó, qué está abierto

- **Captura natural:** [v2.1](PROTOCOLO_RUTAS_EPISODICAS_V2_1.md) quedó suspendida tras la [sonda de viabilidad](SONDA_VIABILIDAD_RUTAS_V2_1.md). El [diseño ulterior de observación](DISENO_CAPTURA_REAL_RUTAS.md) no implica activación: el último inventario informado fue cero confirmadas no revocadas y cero utilizables. No crear rutas artificiales para pasar esa puerta.
- **Exploración sintética:** el [primer banco](PRERREGISTRO_BANCO_DESARROLLO_RUTAS.md) no permitió distinguir las coberturas requeridas; [cobertura y confianza](PRERREGISTRO_RUTAS_COBERTURA_Y_CONFIANZA.md) no pasó en los escenarios exigidos; la [competencia final](PRERREGISTRO_PUERTA_COMPETENCIA_RUTAS.md) tuvo cero oportunidades de veto en ambos escenarios obligatorios. No hubo puntuación comparativa final ni apertura de sello. No extender esos resultados a utilidad real.
- **Banco real provocado, separado de lo natural:** sonda informada de 18/20 admitidas entre 1.359 elegibles. Se fijaron mínimos de admisión de 54/81 y mínimos con contexto de 45/68 para desarrollo/sello (80/120 casos). El desarrollo se lanzó una vez sobre copias desechables según el reporte del operador; aquí no se ha recibido un resultado final y el sello no está autorizado para apertura por este registro. El embudo es descriptivo y no cambia las puertas. El material local, el manifiesto, las huellas privadas, los identificadores, las consultas y la base no se incorporan al repositorio. No es una estimación de uso diario.

## Cómo dejar una decisión reproducible

1. **Antes de ejecutar:** registrar pregunta, hipótesis, versión y entorno, insumos y controles, alternativas descartadas y por qué, métricas con denominadores, puertas y condición de parada. Si un insumo es privado, publicar su descripción y conservar su referencia detallada solo en el equipo autorizado.
2. **Al cerrar:** añadir qué se ejecutó realmente, resultados agregados, fallos técnicos o desviaciones, qué no se pudo medir y qué decisión se tomó. Distinguir *fracaso* de *no evaluable*. No reescribir el criterio original para acomodar el resultado: enlazar una enmienda fechada.
3. **Al cablear o proponer publicación:** enlazar implementación, tests, alcance y forma de desactivar o revocar; separar prueba de funcionamiento de evidencia de utilidad. Para distribución, verificar privacidad del árbol y de los paquetes finales. El manifiesto de Stable excluye bases y snapshots, pero eso no certifica el origen del snapshot QA versionado en el repositorio de desarrollo.

## Comparación con otros sistemas neuro-inspirados

**Decisión:** usar la auditoría comparativa como mapa de preguntas, no como lista
de partes por implementar. No adoptar la hoja de ruta de seis fases como bloque.
La arquitectura combina recuperación léxica, grafo sináptico y señales locales
(PPMI+SVD y SDM); no necesita una base vectorial de embeddings preentrenados.
Propagación asociativa, olvido y consolidación ya resuelven parte de los problemas
que otros trabajos atacan con mecanismos distintos. Eso no implica equivalencia
ni superioridad en benchmarks no comparables.

- **Diagnóstico condicional:** si aparecen fallos reales de vigencia o conflicto,
  empezar por las fechas, procedencia y correcciones explícitas ya existentes;
  probar un caso con fuente verificable antes de proponer versionado general,
  extracción de gist o propagación de contradicciones.
- **No adoptar por ahora:** PPR como ruta principal (existe antecedente de
  descarte interno), recuperación densa aprendida, resúmenes globales de
  comunidades, prospección generativa, replay entrenable o memoria embodied.
  Son mecanismos distintos, no obligaciones de una memoria asociativa local.
- **Alternativa propia si se demuestra un hueco:** seguir una conexión acotada
  con procedencia hasta un original verificable, como suplemento, sin sustituir
  la página base. No añadirla antes de mostrar qué caso falla con la vía actual.

Sin implementación ni cambio de pruebas en curso. Los nombres de artículos no
son evidencia de utilidad para BioRAG. Ver la regla contra la sobreingeniería
en [AGENTS.md](../AGENTS.md).

- Diseño posterior al sello (no implementado): [confirmación explícita de candidatas en MCP](DISENO_CONFIRMAR_RUTA_MCP.md).

### Idea para después del sello: vecindad por consenso de rasgos

**Hipótesis, no tarea aprobada:** recuperar sin consulta textual por una combinación de rasgos compartidos —dimensiones, sustantivos clave y sinónimos— podría formar vecindades útiles y explicar qué pistas sostienen cada una. No es copiar el coseno: es buscar la misma capacidad de encontrar vecinos por otro camino. El modo actual sin texto admite dimensiones; no presupone que ya combine los tres tipos de señal. Revisar también islas, *concept hubs* y PPMI+SVD antes de inventar otra pieza.

**Diagnóstico mínimo:** en una copia aislada, fijar de antemano ejemplos y vecinos pertinentes, incluidos vecinos engañosos. Comparar dimensiones solas contra coincidencia de familias de rasgos con etiquetas existentes, fuera del motor y sin índices nuevos. Medir vecinos pertinentes en Top 5 y rescates exclusivos sin pérdidas; solapamiento con islas y PPMI+SVD como diagnóstico, no como verdad. No contar un mismo término repetido entre campos como varias pruebas independientes.

**Invariancia y parada:** congelar versión, ejemplos, configuración y conjunto irrelevante; comparar mismos vecinos y orden al añadir nodos irrelevantes, informando N antes/después. Presupuesto propuesto: hasta 20 casos pareados, CPU local, dos tamaños de corpus, sin barrer pesos ni umbrales; medir latencia y candidatos inspeccionados. Si falta evidencia de pertinencia, queda no evaluable; si no aporta vecinos útiles exclusivos, pierde vecinos pertinentes o cambia ante datos irrelevantes, no pasar a implementación. Una comparación con embeddings solo tendría sentido si se quiere sostener una ventaja frente a ellos; instrumento aislado, fuera del motor y con autorización previa. No correr nada durante el sello.

#### Ampliación: apertura de la vecindad y reconstrucción del hilo

La meta de explorar por rasgos sin `query` no exige un recuerdo ancla: se pueden elegir directamente dimensiones, sinónimos o sustantivos clave. El ancla sería un atajo para obtener rasgos. Con una selección amplia se espera un vecindario diverso; al exigir una combinación más específica se busca un núcleo más congruente, no solo menos resultados. Mostrar qué rasgos cumple o no cada vecino, distinguir coincidencias completas de pistas parciales y no rellenar artificialmente el núcleo. El modo dimensional existente abre la puerta; halo y aristas recorren vínculos, las islas muestran grupos detectados y `mapear` es un inventario. Ninguno de esos hechos demuestra ya la combinación propuesta.

La analogía del LEGO describe aquí **reconstruir un hilo a partir de señales y de varios nodos originales**, no fragmentar ni reconstruir el contenido de un nodo. BioRAG conserva los recuerdos originales; el agente puede reunir fragmentos de evidencia de varios recuerdos, conservar su procedencia y señalar los huecos sin inventar. Una memoria que almacene fragmentos y reconstruya el recuerdo mismo queda fuera de este proyecto. Antes de cablear algo nuevo, observar si dimensiones y asociaciones existentes ya permiten hilar casos y dónde se pierde el hilo.

Observaciones informales: por MCP sin `query` ni dimensiones, los sustantivos clave solos no cambiaron la salida cronológica probada; con dimensión técnica, una paráfrasis cambió la lista ordenada. En un desempate fuera del motor, los sinónimos raros cambiaron la pertenencia al Top 5 en 8/15 anclas y los sustantivos raros en 0/15; cambio no implica pertinencia. El snapshot QA contiene 575 filas `manual` y 13 `manual_v7` (390 pares no dirigidos sin autoenlaces, antes de filtros de elegibilidad). Tras excluir dominios personales y espirituales, los vínculos elegibles podrían servir como referencia de hilos conocidos, nunca como entrada al puntaje ni como lista exhaustiva de relaciones pertinentes. Diagnóstico futuro: probar aperturas de una misma selección y comprobar si el núcleo gana congruencia, conservando pistas útiles y procedencia. El prerregistro formal sigue en pausa; esto no aprueba un cambio del motor ni altera el sello.

#### Ejercicios informales por MCP: lecciones de reformulación

Sesiones con `recordar` sobre una copia privada, búsqueda profunda y rutas desactivadas. Sin material privado ni IDs en el repo. No son un benchmark ni aíslan el aporte del grafo, el peso o la profundidad.

- **Pista textual → hallazgo a ciegas:** en dos llamadas se pasó de un recuerdo vecino al episodio exacto (puesto 2). La pista salió del texto, no del halo. Leer los vecinos temáticos antes de descartarlos.
- **Vecindario correcto ≠ hecho exacto:** cinco llamadas a ciegas encontraron el programa y operaciones relacionadas, pero no el ajuste pedido. Tras revelar el objetivo, la descripción dirigida lo trajo cuarto y la búsqueda por nombre primero. Al identificar la entidad, reformular por el efecto o cambio concreto; no sustituir el hecho por un ejemplo parecido. Separar rescate ciego de recuperación asistida.
- **Política general ≠ cambio específico:** tres llamadas a ciegas; un resultado intermedio dio la distinción entre fecha y relevancia. La siguiente formulación trajo, en puesto 2, el recuerdo con el cambio concreto en un mecanismo retroactivo. Cuando un nodo conserva texto anterior y una corrección posterior, citar el cambio y su alcance, no generalizarlo a todo el motor.
- **Pista del halo → hallazgo a ciegas:** una pregunta general sobre confusión de identidad no identificó el incidente. En un segundo ejercicio, acotado a la restauración de un archivo de reglas, un resultado genérico mostró en su halo el nombre del agente y su perfil de desarrollo. Cruzar esas pistas con la acción de restaurar llevó al nodo exacto en el puesto 5 de la tercera llamada. El nodo documentaba la ausencia y restauración del archivo, no que una actualización lo hubiera borrado. Lección: mirar texto y halo como fuentes distintas de pistas; conservar el hecho buscado al reformular y comprobar por separado las premisas de la pregunta. Evidencia de un caso, no ablación ni garantía de mejora general.

### Punto de reanudación: sello del banco provocado

**Pendiente: JSON agregado final del sello o código de salida.** El operador informó que lanzó una sola corrida de sello (120 casos) tras verificar el manifiesto, el plan, los scripts, la copia y la puerta de desarrollo. Último progreso comunicado: 18/120 puntos de control, no resultado. No inspeccionar episodios, cambiar el banco, código del ejecutor o criterios, ni lanzar otra corrida. Si se interrumpe, solo seguir el procedimiento congelado de recuperación con el operador, sin borrar puntos de control. No versionar archivos privados.

**Desarrollo cerrado:** 80 sorteados, 71 admitidos y evaluables con contexto (mínimos 54 y 45), 47 promociones (mínimo 36), 47 rescates exclusivos (mínimo 27) y 47 revocaciones limpias. Cero errores técnicos, deriva, negativos prohibidos o promociones indebidas en controles. `guardas_rechazan: 24` significa acción y sueño sin promoción observada, no atribución a una guarda concreta.

**Al recibir el sello:** comprobar validez (81 admitidos, 68 evaluables con contexto como mínimos; hasta 3 casos técnicos según protocolo), controles y umbrales congelados sobre C evaluables con contexto: promociones ≥ ceil(C/2), rescates exclusivos ≥ ceil(3C/8), revocación limpia de todos los rescates y ausencia de deriva o violaciones. Distinguir aprobado, válido sin superar criterios e inconcluso. Reportar solo conteos agregados y alcance en banco provocado; no inferir uso natural o superioridad frente a embeddings. No publicar Stable ni fusionar el PR sin autorización.

**No mezclar líneas:** el sello evalúa nueva vinculación explícita seguida de `sueno`, no la futura herramienta [confirmar_ruta](DISENO_CONFIRMAR_RUTA_MCP.md). Los ejercicios informales por MCP fueron en otra copia, sin enseñar rutas. La vecindad por rasgos y el peso de nacimiento siguen en pausa. Al cierre actualizar README y documentación técnica con flujo, figuras, resultados y límites, sin reescribir el protocolo original.
