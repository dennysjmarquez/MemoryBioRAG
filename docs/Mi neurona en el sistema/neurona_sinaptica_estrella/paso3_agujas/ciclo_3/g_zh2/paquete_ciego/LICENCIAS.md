# Licencias y atribución del paquete ciego de G_zh2 (Ciclo 3b, solo chino)

`recuerdos_gn_zh2.jsonl` son **fragmentos de textos públicos de Lu Xun**, preparados para el suplemento de potencia
del Ciclo 3 (`../corpus_g_zh2.py`).

- **Cambios hechos a los originales:**
  - el texto se partió en fragmentos de 160 a 350 caracteres, como mucho 8 por documento: párrafos consecutivos en
    Ac-heron y frases consecutivas en LuXunWorks (esa fuente no conserva los párrafos);
  - se barajó el orden y se sustituyeron los identificadores por hashes opacos;
  - se quitaron las notas editoriales (注释) y sus llamadas 〔n〕.
- La huella del archivo está en `../manifiesto_g_zh2.json`.

## recuerdos_gn_zh2.jsonl — Obras de Lu Xun (鲁迅)

- Fuentes:
  - https://github.com/Ac-heron/luxun (commit `b859e5043211b9ead7417ba3f5776e81eaf9213c`), carpeta `全集`: solo
    documentos que no usaron ni el corpus del Paso 3 ni G_nueva;
  - https://github.com/BushJiang/LuXunWorks (commit `e5670a2167f524639f8c572b9094bb2780fd3543`),
    `data/LuXunWorks.json_*.json`, solo los libros 伪自由书, 准风月谈, 花边文学, 南腔北调集, 且介亭杂文,
    且介亭杂文二集 y 且介亭杂文末编, que Ac-heron no tiene.
- **Dominio público:** Lu Xun murió en 1936. Ac-heron no declara licencia propia. Se usa solo el texto del autor,
  sin las notas editoriales de las ediciones modernas.
- El repositorio LuXunWorks se distribuye con esta licencia, que se reproduce como pide:

  ```
  MIT License

  Copyright (c) 2024 Bush

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.

  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  SOFTWARE.
  ```
