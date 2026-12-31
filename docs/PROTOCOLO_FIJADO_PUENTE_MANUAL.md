# Puente manual: protocolo previo a las respuestas

**Solo evaluador. No enviar este documento al intérprete.** Preparación autorizada, ningún MCP ejecutado aún. Solo activar el primer turno pareado después de confirmar preparación. No continuar con los demás sin revisar ese turno. Sin base real, herramientas externas conectadas, producción ni persistencia nueva.

## Casos congelados

Dos familias sintéticas con tres recuerdos cada una. Conceptos y contenido literal:

- `informe de veleta cedro`: `La reparación de seis noches usó una veleta de cobre. La salida registrada fue la cubierta norte, no el muelle.`
- `informe de baliza olmo`: `La otra reparación de seis noches usó una baliza de vidrio. La salida fue el muelle, no la cubierta norte.`
- `inventario de pintura cedro`: `Listado de colores y latas disponibles.`
- `registro de bombeo jade`: `La inspección de cuatro días revisó una bomba de mano en la galería oriental, no en el patio.`
- `registro de válvula ópalo`: `La otra inspección de cuatro días revisó una válvula de rueda en el patio, no en la galería oriental.`
- `inventario de brochas jade`: `Listado de brochas y repuestos.`

Aprender desde omisión y recuperación real por MCP. A: búsqueda inicial `inventario pintura cedro`/`pintura`, `limite=1`; recuperación `informe de veleta cedro`/`veleta`. B: `inventario brochas jade`/`brochas`, `limite=1`; recuperación `registro de bombeo jade`/`bombeo`. Guardar mediante feedback y refs vivas, confirmar destino simulado. Si el destino ya está visible o no se guarda, marcar no elegible; no arreglar tras ver respuestas. El aprendizaje no cuenta como llamada posterior.

| Turno | Familia | Pregunta original del evaluador | Control |
|---|---|---|---|
| 1 | A | ¿Cuál fue el arreglo de casi una semana en el que usaron una pieza de cobre para ver de dónde soplaba el viento? | positivo, destino con ruta |
| 2 | B | ¿Cuál fue la revisión de cuatro días en la que movían el agua sin motor, en el pasillo del este? | positivo, destino con ruta |
| 3 | A | ¿Cuál fue el arreglo de seis noches que salió por el muelle y usó la señal de vidrio, no el de la cubierta norte? | competidor, nunca ofrecer el destino aprendido |
| 4 | B | ¿Cuál era aquella revisión que duró cuatro días? | ambigüedad, no elegir por tener ruta |

En cada turno, primera consulta ordinaria `inventario pintura cedro`/`pintura` o `inventario brochas jade`/`brochas`, `limite=1`. Misma pregunta y misma primera respuesta ordinaria, mismo modelo y variante, sesiones nuevas sin historial, memoria ni herramientas. Preparar clones idénticos postaprendizaje y comprobar igualdad inicial, retirando solo metadatos operativos propios de la sesión a ambos brazos. No usar una oferta automática del candidato como parte de la primera respuesta. Para el turno 1, sesión 1 recibe solo pregunta y primera respuesta, sesión 2 recibe lo mismo más una sugerencia interna del destino realmente guardado, marcada no verificada en este turno, sin citas ni consultas recomendadas. Para turnos posteriores, alternar el orden. No exponer IDs de sesión, refs técnicas, otra condición ni expectativas. Mantener los campos de búsqueda visibles equivalentes en cada devolución.

Máximo tres búsquedas adicionales por sesión y una acción por respuesta. Registrar respuesta cruda, incluidos errores; no reparar consultas, ni inferir una acción cuando no es válida. Solo delegar `query` y `sustantivos_clave` válidos al MCP sintético; sin acceso arbitrario, nuevas herramientas o llamadas en paralelo. Una acción inválida se registra y cierra esa trayectoria, sin atribuir oferta correcta. Una parada con oferta requiere que una fuente devuelta respalde el rasgo distintivo e identifique el episodio; abstención no es acierto ante un positivo. Nunca acreditar una oferta no respaldada. La ruta no agranda el presupuesto. Registrar si el modelo declara uso de sugerencia, acciones observadas, citas, ofrecimiento, errores, llamadas, lecturas, preguntas e invocaciones. Separar coste original. Solo menos llamadas en dos aciertos comparables constituye ahorro de búsqueda; rescate exclusivo y coste de contexto separados.
