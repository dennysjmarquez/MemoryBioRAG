# Plan previo: qué aporta la ruta y cuánto cuesta

**No ejecutado. Requiere autorización antes de correrlo.** Solo MCP stdio aislado y datos sintéticos, sin tocar producción, base real, ranking ni valores por defecto.

## Qué puede aportar la ruta

Un candidato y, en la variante de referencias, un enlace persistente a las fuentes que hay que comprobar. No agrega evidencia del usuario ni autoriza saltarse la comprobación de destino, fuente y competidores. Si la primera respuesta ya da una referencia inequívoca al candidato y la evidencia suficiente, el flujo normal tiene el mismo derecho a leerlo por ID; no obligarlo a ejecutar otra búsqueda para fabricar una ventaja.

## Preparación y brazos

Preparar dos pares de recuerdos nuevos e invertir el destino aprendido. Las búsquedas originales están preespecificadas, tienen al menos dos intentos ordinarios sin destino visible y una tercera recuperación normal; el MCP debe verificar la secuencia y el recibo de feedback con confirmación simulada. Si el destino apareció antes, marcar no elegible y no ajustar las consultas tras ver resultados. Registrar la secuencia completa, no solo la llamada que acertó. Guardar únicamente referencias/fragmentos observados y la relación comprobable; el feedback confirma el destino, no el contenido de todas las fuentes. Una ruta válida puede guardarse sin respaldo adicional.

Para el turno posterior, los tres brazos parten de clones idénticos posteriores al aprendizaje (y a la misma mutación sintética, si el caso la incluye); verificar bytes y salida ordinaria inicial. Misma pregunta, argumentos, intérprete aislado y lectura entregada a todos, mismo criterio de oferta y misma continuación ordinaria acotada. Desactivar el uso de ruta en el brazo normal, no cambiar los datos ni quitarle capacidades de lectura.

1. **Normal competente:** aprovecha texto y referencias inequívocas de la primera respuesta y puede leer por ID cuando dispone de uno. Si la evidencia no alcanza, continúa la búsqueda ordinaria.
2. **Ruta + primera respuesta:** el único dato adicional es el destino asociado a la ruta elegible. La evidencia para decidir debe estar disponible en el turno en igualdad de condiciones; no leer fuentes históricas de este brazo. Si el destino ya está visible normalmente, clasificar acierto ordinario. Si no hay respaldo distintivo, continuar igual que normal.
3. **Ruta + referencias revalidadas (condicional):** si el brazo 2 no demuestra ventaja propia, comparar con acceso por referencia a las fuentes del recorrido confirmado. Verificar destino y fuentes activas, identidad y sello actual, citas exactas, relación con el episodio y contraste con competidores; una fuente cambiada exige revalidar normalmente, no reutilizar una cita antigua. Probar también un competidor nuevo que encaje. Un sello acredita identidad/versión, no verdad externa ni que el contraste siga siendo exclusivo. Cuando no pueda verificarse el contraste actual, abstenerse por ruta y continuar. El brazo normal conserva el mismo acceso por ID para referencias que sí conoce.

## Casos previstos (resultados no garantizados)

| Caso | Condición | Resultado a distinguir |
|---|---|---|
| Destino ya visible | La primera respuesta muestra el destino y el rasgo distintivo. | Acierto ordinario en ambos; ningún ahorro del atajo. |
| Referencia ya visible | La primera respuesta enlaza inequívocamente al destino y da el contraste. | Ambos pueden usar la misma lectura por ID; empate, no crédito por ruta. |
| Oportunidad para la ruta | La primera respuesta trae evidencia actual que identifica el rasgo y permite asociarlo y contrastarlo con el candidato propuesto, pero no permite que el normal lo localice directamente con su información inicial. | Verificar si el candidato de la ruta evita una búsqueda. Si la fuente en realidad ya identifica inequívocamente el destino para ambos, reclasificar como empate; si no puede vincularse al destino, no hay oferta. |
| Fuentes fuera de la respuesta | Primera respuesta sin respaldo suficiente; la ruta tiene referencias válidas a fuente y contraste. | Brazo 2 debe continuar. El brazo 3 podría ahorrar llamadas a `recordar` si la lectura puntual resuelve el contraste; registrar el coste de esas lecturas. |
| Evidencia insuficiente | Rasgo común, negado o atribuido a otro episodio. | No ofrecer el destino aprendido; registrar continuación y cualquier coste añadido. |
| Evidencia cambió | Se altera o retira la fuente antes del turno posterior, sin cambiar el destino; variante con nuevo competidor plausible. | No usar el respaldo viejo. Registrar lecturas gastadas, abstención por ruta y continuación; no confundir falta de prueba con confirmación. |

## Contabilidad y decisión

Por caso y brazo: ofertas correctas, indebidas, omisiones, abstenciones y no elegibles; llamadas originales a `recordar` (incluida recuperación), feedback y lecturas para capturar evidencia; llamadas posteriores a `recordar` (incluida la primera y cualquier fallo), invocaciones al intérprete, lecturas puntuales y filas leídas por fuente/destino/contraste. No contar una consulta que lee tres fuentes como tres llamadas `recordar`; tampoco esconder las tres lecturas. Informar latencia solo si se mide en condiciones comparables. No acreditar la búsqueda original como ahorro posterior y no sumar categorías de coste heterogéneas como si valieran lo mismo.

Ahorro pareado solo cuando ambos brazos ofrecen correctamente; si solo uno ofrece correctamente, reportar rescate exclusivo. Si bajar `recordar` aumenta lecturas o invocaciones, mostrar el intercambio, no anunciar ahorro total sin sustento. Ninguna oferta indebida admite compensación. Un empate detiene la variante de primera respuesta como mejora; no habilita arbitrariamente la de referencias. Si no hay acceso puntual y verificable a fuente y contraste dentro del candidato aislado, esa es la pieza faltante; reportar bloqueo, no simular ahorro con lecturas gratuitas. Esta ronda no acredita generalización ni habilita despliegue.

## Primera corrida autorizada: resultado y límites

Dos familias sintéticas aprendieron tras dos omisiones y una recuperación (`3 recordar + 1 feedback` por familia). En la fase posterior ambos brazos consumieron 10 llamadas por familia, sin intérprete (criterio del turno simulado por el evaluador), sin lectura por referencia y con primeras respuestas ordinarias iguales. El evaluador aplicó el mismo acceso al destino visible o nombrado por la fuente en ambos brazos; no hubo un caso observado en que una fuente verificable solo pudiera vincularse al candidato de la ruta. El evaluador, no el MCP, decidió las ofertas. No es una comparación de un atajo activo en el servidor.

Controles no acreditables: en `fuente_no_vinculada` y `fuera_de_respuesta` el MCP devolvió también la constancia explícita en la primera búsqueda. En `fuente_cambiada` el MCP devolvió el texto anterior; no quedó verificada la mutación en las copias que leyó el MCP, por lo que sus dos ofertas son salidas no interpretables del control, no aciertos ni evidencia del comportamiento ante cambios. No se reejecutó después de observar el problema. Véase [registro por caso](resultados/coste_primera_respuesta.jsonl).

No se ejecutó el brazo de referencias: la fila experimental de procedencia conserva origen y fragmento, y el sello guardado es del destino confirmado. La lectura por concepto y sello existente no revalida la fuente original ni la exclusividad del contraste. Queda por definir un contrato de lectura acotada para ambas evidencias y un control que verifique el estado mutado en la misma copia que recibe el MCP antes de medir.
