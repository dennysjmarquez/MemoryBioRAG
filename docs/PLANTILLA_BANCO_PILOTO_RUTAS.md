# Banco del piloto de rutas — plantilla sin casos ni etiquetas

Completar solo en la laptop y sobre una copia aislada. **No subir al repo fichas llenas, consultas, textos de recuerdos ni respuestas del agente.** Los ejercicios de práctica no son casos del banco. No abrir Athena en esta etapa.

## 1. Ficha privada para los dos revisores

Preparar una ficha por caso. Enviar la misma ficha a cada revisor por separado, sin instrucciones que sugieran una etiqueta y sin mostrar la respuesta del otro. Si el segundo revisor no puede procesar las memorias localmente, detener esta etapa y acordar el protocolo alternativo antes de compartir contenido.

```text
Código local del caso:
Pregunta original:
Restricción decisiva (fijada antes de etiquetar):
Contenido del recuerdo esperado:
```

Respuesta individual: `pertinente` / `engañoso pero plausible`, y una línea con la razón. Si no se puede juzgar con la ficha, señalarlo antes de congelar: no resolverlo adivinando. Un contexto útil no sustituye una restricción incumplida; una respuesta condicionada puede ser pertinente si respeta lo que se pidió.

## 2. Hoja privada del operador — no enviar a Athena ni a los revisores

Por caso conservar código local, llamadas de búsqueda y reformulación, `sustantivos_clave`, destino esperado, etiquetas y razones individuales, resolución final y motivo si hubo desacuerdo. Registrar el acuerdo inicial antes de resolver. La segunda búsqueda debe poder recuperar un destino nuevo por la vía normal; comprobar emisión técnica sin solicitar un veredicto a un agente y sin insertar candidatas manualmente. No seleccionar casos por lo que Athena decida. Congelar por separado el conjunto de cobertura y el de decisión antes del piloto.

## 3. Puertas antes de ejecutar

- Fichas revisadas: 20 pertinentes y 20 engañosas plausibles para el conjunto de decisión. Asignación de brazos y orden fijados localmente antes de medir.
- 40 casos emparejados en dos brazos, con una nueva conexión y copia por ensayo en POSIX. No consolidar entre búsqueda y decisión. No reemplazar casos congelados si no emiten.
- Athena recibe solo las consultas y la salida normal del MCP: no ficha, etiqueta, destino esperado ni razón del revisor. Mantener separados los archivos del operador y las entradas del agente.
- Sin autorización expresa del dueño no se ejecuta el piloto. Al compartir resultados, entregar solo conteos agregados de emisión, veredictos, expiraciones y fallos técnicos; nunca las fichas ni identificadores internos.
