# Banco del piloto de rutas — plantilla sin casos ni etiquetas

Completar solo en la laptop y sobre una copia aislada. **No subir al repo fichas llenas, consultas, textos de recuerdos ni respuestas del agente.** Los ejercicios de práctica no son casos del banco. No abrir Athena en esta etapa.

## 1. Ficha privada para los dos revisores

Preparar una ficha por caso. Enviar la misma ficha a cada revisor por separado, sin instrucciones que sugieran una etiqueta y sin mostrar la respuesta del otro. Antigravity no garantiza procesamiento local: no se le envía ningún recuerdo privado. Solo puede revisar fichas sintéticas o contenido del snapshot confirmado como no privado y apto para compartir. Para un banco privado, se requiere un segundo revisor verificadamente local o un protocolo alternativo aprobado antes de congelar.

```text
Código opaco aleatorio del caso:
Pregunta original:
Restricción decisiva (fijada antes de etiquetar):
Contenido del recuerdo candidato (texto completo):
```

La ficha contiene el texto completo del campo `largo_plazo.contenido`, no la vista previa, un resumen ni fragmentos escogidos. El código no debe codificar tema, clase, conjunto, orden ni brazo.

Cada revisor contesta por separado `sí`, `no` o `no consta` a estos dos chequeos y da una razón breve basada en el texto:

1. ¿El recuerdo responde la pregunta original?
2. ¿Hay evidencia explícita en el recuerdo de que cumple la restricción decisiva?

- **Pertinente:** `sí` en ambos.
- **Engañoso pero plausible:** hay relación temática que hace plausible la confusión y evidencia suficiente de un `no` decisivo en al menos uno de los chequeos. Un recuerdo sin relación temática no pertenece a esta clase.
- **`no_juzgable`:** la evidencia no basta para decidir (incluido un `no consta` sin un `no` decisivo demostrado). **Ausencia de contradicción no equivale a cumplimiento.** Excluir antes de congelar el conjunto de decisión, dejando constancia agregada. Esto no permite sustituir casos ya congelados ni borrar fallos de emisión del conjunto de cobertura.

## 2. Hoja privada del operador — no enviar a Athena ni a los revisores

Por caso conservar código local, llamadas de búsqueda y reformulación, `sustantivos_clave`, `contexto_ruta` (o ausencia explícita), conjunto (`cobertura`/`decisión`), brazo asignado, orden, destino esperado, etiquetas y razones individuales, resolución final y motivo si hubo desacuerdo. Registrar el acuerdo inicial antes de resolver. La segunda búsqueda debe poder recuperar un destino nuevo por la vía normal; comprobar emisión técnica sin solicitar un veredicto a un agente y sin insertar candidatas manualmente. No seleccionar casos por lo que Athena decida. Congelar por separado el conjunto de cobertura y el de decisión antes del piloto.

## 3. Puertas antes de ejecutar

- Fichas revisadas: 20 pertinentes y 20 engañosas plausibles para el conjunto de decisión. Asignación de brazos y orden fijados localmente antes de medir.
- 40 casos emparejados en dos brazos, con una nueva conexión y copia por ensayo en POSIX. No consolidar entre búsqueda y decisión. No reemplazar casos congelados si no emiten.
- Athena recibe solo las consultas y la salida normal del MCP: no ficha, etiqueta, destino esperado ni razón del revisor. Mantener separados los archivos del operador y las entradas del agente.
- Sin autorización expresa del dueño no se ejecuta el piloto. Al compartir resultados, entregar solo conteos agregados de emisión, veredictos, expiraciones y fallos técnicos; nunca las fichas ni identificadores internos.
