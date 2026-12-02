# Instrucciones para el escritor ciego (G_nueva, prueba final del Ciclo 3)

> Mismo contrato que el paquete de la capa V del Paso 3 (`capa_V/INSTRUCCIONES_ESCRITOR_CIEGO.md`): las
> declaraciones de G_nueva tienen que escribirse **igual** que las de E y V, que ya están en la base. Solo cambian
> los nombres de los archivos, la entrega y el volumen.

Este documento se le entrega a una **sesión aislada**: un agente que no participó en el diseño del protocolo, no
conoce el corpus y no ha visto este repositorio. Es lo más parecido a cómo un agente guarda recuerdos en BioRAG en
el uso real.

## Qué hay que hacer

Para cada recuerdo de `recuerdos_gn_{idioma}.jsonl` (cada línea trae `{"id": ..., "contenido": ...}`), escribir las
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
{"id": "es1a2b3c4d",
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
- **`sustantivos_clave`:** de 2 a 10 palabras núcleo: de qué **trata** el recuerdo.
- **`bridges`:** exactamente 5, uno por ángulo (sinonimo, problema, solucion, situacion, ingenuo). Cada uno con 2 o
  más palabras de contenido y sin repetir el nombre del concepto.
- **Idioma:** escribe las declaraciones en el idioma del recuerdo (es, en, zh o ja). Los valores de las dimensiones
  son los del catálogo, tal cual.

- **Cada recuerdo se lee y se declara por separado.** Nada de plantillas ni de rellenar con frases genéricas: el
  validador rechaza el archivo si un mismo texto de bridge aparece en más del 2 % de los recuerdos, si se repite un
  juego de 5 bridges, si un mismo `syn` aparece en más del 10 % o si el concepto copia el comienzo del texto en más
  del 10 %.

## Entrega

## Entrega

Un archivo por idioma, `ciego_gn_{idioma}.jsonl`, con una línea por recuerdo y todos los `id` del archivo de entrada.
Se guarda en `paso3_agujas/ciclo_3/g_nueva/declaraciones_ciegas/` (o se le pasa al auditor). La sesión aislada **no**
debe leer nada más de este repositorio.

- **Ejemplo de `id`:** los de G_nueva tienen la misma forma que los del Paso 3 (`es1a2b3c4d`), pero son otros.
- **Volumen:** 350 recuerdos por idioma (1400 en total). La prueba de cada idioma necesita **todas** sus
  declaraciones.
- **Una sesión distinta** de la que diseñó el Ciclo 3, igual que en el Paso 3.

## Cómo se genera y se valida (lo hace Dennys o el auditor, no la sesión aislada)

```bash
cd "docs/Mi neurona en el sistema/neurona_sinaptica_estrella/paso3_agujas"
python capa_V/corpus_v.py                     # corpus del Paso 3 (para los controles de solapamiento)
python ciclo_3/g_nueva/corpus_g_nueva.py      # G_nueva → paquete_ciego/recuerdos_gn_{es,en,zh,ja}.jsonl
python ciclo_3/prueba_final.py validar_gn es en zh ja   # tras recibir los ciego_gn_*.jsonl; código 1 si algo falla
```

`validar_gn` es el mismo `validar` del laboratorio (ids completos, únicos y del corpus; JSON y campos válidos; 5
bridges aceptados por el motor sin rechazos; ejes conocidos; 2–10 sustantivos clave) con el mismo control contra
plantillas (un bridge en más del 2 % de los recuerdos, un juego de 5 bridges repetido, un `syn` en más del 10 % o el
concepto copiando el comienzo del texto en más del 10 % → falla).

A la sesión aislada se le entrega **solo la carpeta `paquete_ciego/`** (o el archivo del idioma que toque y estas
instrucciones).
