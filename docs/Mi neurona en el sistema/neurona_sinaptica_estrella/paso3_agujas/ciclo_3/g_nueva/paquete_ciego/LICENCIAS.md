# Licencias y atribución del paquete ciego de G_nueva (Ciclo 3)

Los archivos `recuerdos_gn_es.jsonl`, `recuerdos_gn_en.jsonl`, `recuerdos_gn_zh.jsonl` y `recuerdos_gn_ja.jsonl` son
**fragmentos de textos públicos**, preparados para la prueba final del Ciclo 3 de BioRAG (`../corpus_g_nueva.py`).

- **Cambios hechos a los originales:**
  - el texto se partió en fragmentos de párrafos (o frases) consecutivos, como mucho 8 por documento;
  - se barajó el orden;
  - se sustituyeron los identificadores por hashes opacos;
  - en zh se quitaron las llamadas a notas editoriales 〔n〕 y las notas;
  - en ja se quitaron las lecturas ruby 《》, los marcadores ｜ y ［＃…］, la cabecera y el pie (底本);
  - en en se quitaron la cabecera, el pie y la marca de Project Gutenberg, el índice, las notas al pie y las
    marcas de cursiva.
- La huella de cada archivo está en `../manifiesto_g_nueva.json`.

## recuerdos_gn_es.jsonl — UD Spanish AnCora

- Fuente: Universal Dependencies, `UD_Spanish-AnCora`, https://github.com/UniversalDependencies/UD_Spanish-AnCora
  (commit `3ea1f747220979d91787a6d04b85734a42bf22a4`). Solo documentos que el corpus del Paso 3 no usó.
- Origen: el corpus AnCora (Taulé, Martí y Recasens, 2008, *AnCora: Multilevel Annotated Corpora for Catalan and
  Spanish*, LREC), en su conversión a UD.
- **Licencia: CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Se permite redistribuir y adaptar citando
  la fuente e indicando los cambios, como se hace en este archivo.

## recuerdos_gn_en.jsonl — Ensayos de G. K. Chesterton

- Fuentes: espejos de Project Gutenberg en GitHub (GITenberg), un ensayo por documento:

  | colección | repositorio | commit |
  |---|---|---|
  | *Tremendous Trifles* (1909) | https://github.com/GITenberg/Tremendous-Trifles_8092 | `9fab6acf593d663b8a2b0f30c422305d0baef8db` |
  | *All Things Considered* (1908) | https://github.com/GITenberg/All-Things-Considered_11505 | `49e0084595b175623d2e612d0b0a03202531ae83` |
  | *Alarms and Discursions* (1910) | https://github.com/GITenberg/Alarms-and-Discursions_9656 | `479ec52a17eecc7f1c56f8b946205ee2f8676a93` |
  | *A Miscellany of Men* (1912) | https://github.com/GITenberg/A-Miscellany-of-Men_2015 | `26bb94a2e17b738694591b388f0cc5b7f75591dc` |
  | *The Uses of Diversity* (1920) | https://github.com/GITenberg/The-Uses-of-Diversity-A-book-of-essays_60057 | `2dce811a4ada909a72bf58fc334a9858650d1752` |

- **Dominio público:** G. K. Chesterton murió en 1936 y las cinco colecciones se publicaron antes de 1927. Se usa
  solo el texto del autor. Se quitó toda referencia a Project Gutenberg (cabecera, pie, licencia y marca), como
  permite su licencia para redistribuir el texto de dominio público sin la marca.

## recuerdos_gn_zh.jsonl — Obras de Lu Xun (鲁迅)

- Fuentes:
  - https://github.com/Ac-heron/luxun (commit `b859e5043211b9ead7417ba3f5776e81eaf9213c`), carpeta `全集`: solo
    documentos que el corpus del Paso 3 no usó;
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

## recuerdos_gn_ja.jsonl — Aozora Bunko

- Fuente: https://github.com/aozorahack/aozorabunko_text (commit `0984f7dc18a2270bdfd2ff99bf14fd1b3ebb4f65`),
  carpetas `cards/000879` (Akutagawa Ryūnosuke, †1927), `cards/000081` (Miyazawa Kenji, †1933) y `cards/000042`
  (Terada Torahiko, †1935). Solo documentos que el corpus del Paso 3 no usó.
- **Dominio público:** Aozora Bunko publica obras con los derechos vencidos. El espejo no declara licencia propia. Se
  usa solo el texto de los autores, sin los datos de edición del pie (底本).
