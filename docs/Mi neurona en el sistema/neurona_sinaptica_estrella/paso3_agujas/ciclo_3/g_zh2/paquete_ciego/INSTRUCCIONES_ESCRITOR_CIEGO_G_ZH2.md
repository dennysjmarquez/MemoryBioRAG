# Instrucciones para el escritor ciego (G_zh2, Ciclo 3b, solo chino)

> Mismo contrato que G_nueva y que el paquete de la capa V del Paso 3: las declaraciones de G_zh2 tienen que
> escribirse **igual** que las de E y V, que ya están en la base. Cambian el archivo, la entrega, el volumen y una
> **precisión sobre `syn` en chino** (ver «Qué escribir por recuerdo»).

Este documento se le entrega a una **sesión aislada**: un agente que no participó en el diseño del protocolo, no
conoce el corpus y no ha visto este repositorio. Es lo más parecido a cómo un agente guarda recuerdos en BioRAG en
el uso real.

## Qué hay que hacer

Para cada recuerdo de `recuerdos_gn_zh2.jsonl` (cada línea trae `{"id": ..., "contenido": ...}`), escribir las
declaraciones que pondrías al guardarlo con la herramienta `aprender` de BioRAG. **No llames a `aprender`** ni a
ninguna otra herramienta que escriba en la memoria: solo se escribe un archivo.

## Reglas de aislamiento (son lo que hace válida la medición)

1. **Un recuerdo cada vez.** Decláralo mirando solo su `contenido`. No busques, compares ni enlaces con otros
   recuerdos del archivo, ni con recuerdos anteriores del lote.
2. **Lotes cortos en contexto limpio.** Si puedes, abre una conversación nueva cada 20 o 30 recuerdos, para que el
   contexto no acumule los anteriores.
3. **No intentes adivinar de qué texto o autor viene** el recuerdo, ni qué otros recuerdos son «del mismo».
4. No uses `vincular_con` ni busques en BioRAG (`busqueda_previa` no aplica: no hay base).
5. No cambies el orden ni el `id`.

## Qué escribir por recuerdo (una línea JSON por recuerdo)

```json
{"id": "zh1a2b3c4d",
 "concepto": "nombre_descriptivo_en_snake_case",
 "categoria": "Lesson",
 "dimensiones": {"emocion": ["preocupacion"], "entidad": ["identidad_organizacional"], "dominio": ["dominio_social"]},
 "syn": "palabra1,palabra2,palabra3,palabra4,palabra5,palabra6,palabra7,palabra8",
 "sustantivos_clave": "nucleo1,nucleo2,nucleo3",
 "bridges": [{"text": "...", "angle": "sinonimo"}, {"text": "...", "angle": "problema"},
             {"text": "...", "angle": "solucion"}, {"text": "...", "angle": "situacion"},
             {"text": "...", "angle": "ingenuo"}]}
```

Sigue el contrato de `aprender` tal como lo describe la herramienta:

- **`concepto`:** nombre único y descriptivo del recuerdo (se le añade el `id` después, para que no choque).
- **`categoria`:** System | Architecture | Project | Lesson | Profile | Personal | Principle | Protocol | Cognition
  | Relation | General.
- **`dimensiones`:** los 13 ejes de la herramienta (emocion, entidad, accion, cualidad, coordenada, intencion,
  dominio, cualia, epistemia, escala_abstraccion, centralidad_identitaria, textura_experiencial, modalidad), con los
  **valores curados** del catálogo. Solo los que se sostengan en una frase del texto. No inventes valores salvo como
  último recurso.
- **`syn`:** al menos 8 palabras con las que alguien buscaría este recuerdo y que **no** estén ya en el texto.
  **Precisión para chino (Ciclo 3b):**
  - cada `syn` es una **palabra o término léxico real** del chino, de los que alguien escribiría en un buscador:
    sustantivos, verbos o conceptos de **2 o 3 caracteres** (ejemplos neutros, ajenos a este corpus: 天气, 医院, 价格, 火车站);
  - una palabra o un **成语 de 4 caracteres** solo si es una expresión léxica establecida (que está en un
    diccionario, p. ej. 半途而废), no una combinación nueva;
  - **no** inventes frases descriptivas de 4–6 hanzi hechas para esta oración (ejemplo neutro: 雨天堵车烦躁 no;
    堵车 sí): una frase acuñada solo coincide consigo misma y no sirve para buscar;
  - separa los términos con la **coma ASCII `,`**, nunca con `，` ni `、`: el motor corta por `,` antes de normalizar,
    y con `，` todo quedaría como un único término.
- **`sustantivos_clave`:** de 2 a 10 palabras núcleo: de qué **trata** el recuerdo.
- **`bridges`:** exactamente 5, uno por ángulo (sinonimo, problema, solucion, situacion, ingenuo). Cada uno con 2 o
  más palabras de contenido y sin repetir el nombre del concepto.
- **Idioma:** escribe las declaraciones en chino, el idioma del recuerdo. Los valores de las dimensiones
  son los del catálogo, tal cual.

- **Cada recuerdo se lee y se declara por separado.** Nada de plantillas ni de rellenar con frases genéricas: el
  validador rechaza el archivo si un mismo texto de bridge aparece en más del 2 % de los recuerdos, si se repite un
  juego de 5 bridges, si un mismo `syn` aparece en más del 10 % o si el concepto copia el comienzo del texto en más
  del 10 %.
- **Controles de `syn` del Ciclo 3b** (los mira el validador sobre el archivo entero, tras normalizar como el motor):
  (a) al menos el 50 % de los términos `syn` tienen 2 o 3 caracteres; (b) los `syn` que coinciden entre recuerdos
  suman al menos 250 pares; (c) ningún término aparece en más del 8 % de los recuerdos (nada de comodines).
  **No intentes cumplir (b) comparando recuerdos ni repitiendo términos a propósito:** la regla 1 de aislamiento
  sigue valiendo. Las coincidencias salen solas cuando cada recuerdo usa las palabras corrientes con las que alguien
  lo buscaría.

## Entrega

Un solo archivo, `ciego_gn_zh2.jsonl`, con una línea por recuerdo y los 400 `id` del archivo de entrada. Se guarda en
`paso3_agujas/ciclo_3/g_zh2/declaraciones_ciegas/` (o se le pasa al auditor). La sesión aislada **no** debe leer nada
más de este repositorio.

- **Volumen:** 400 recuerdos. La prueba necesita **todas** las declaraciones.
- **Una sesión distinta** de la que diseñó el Ciclo 3 y de la que escribió `ciego_gn_zh.jsonl`.

## Cómo se genera y se valida (lo hace Dennys o el auditor, no la sesión aislada)

```bash
cd "docs/Mi neurona en el sistema/neurona_sinaptica_estrella/paso3_agujas"
python capa_V/corpus_v.py                 # corpus del Paso 3
python ciclo_3/g_nueva/corpus_g_nueva.py  # G_nueva (solo para los controles de solapamiento; está gastada)
python ciclo_3/g_zh2/corpus_g_zh2.py      # G_zh2 → paquete_ciego/recuerdos_gn_zh2.jsonl
python ciclo_3/g_zh2/prueba_zh2.py validar_gn_zh2   # tras recibir ciego_gn_zh2.jsonl; código 1 si algo falla
```

`validar_gn_zh2` = el `validar` de siempre (ids, JSON, campos, 5 bridges aceptados, ejes, 2–10 sustantivos clave y
control contra plantillas) + los controles (a), (b) y (c) de `syn`. Solo lee las declaraciones y el texto de los
recuerdos (id + contenido): nunca el documento de origen ni nada del modelo.

A la sesión aislada se le entrega **solo la carpeta `paquete_ciego/`**.
