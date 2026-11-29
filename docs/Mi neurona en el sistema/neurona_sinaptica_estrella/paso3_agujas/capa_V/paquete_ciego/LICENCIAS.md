# Licencias y atribución del paquete del escritor ciego

Los archivos `recuerdos_es.jsonl`, `recuerdos_zh.jsonl`, `recuerdos_en.jsonl` y `recuerdos_ja.jsonl` son **fragmentos de textos públicos**, preparados para la
capa V del Paso 3 de BioRAG (`../corpus_v.py`, `../laboratorio_capa_V.py exportar`).

- **Cambios hechos a los originales:**
  - el texto se partió en fragmentos de párrafos consecutivos (como mucho 8 por documento);
  - se barajó el orden;
  - se sustituyeron los identificadores por hashes opacos;
  - en zh se quitaron las llamadas a notas editoriales 〔n〕 y las notas.
  - en ja se quitaron las lecturas ruby 《》, los marcadores ｜ y ［＃…］, la cabecera y el pie (底本).
- La huella de cada corpus está en `../resultados/manifiesto_corpus.json`.

## recuerdos_es.jsonl — UD Spanish AnCora

- Fuente: Universal Dependencies, `UD_Spanish-AnCora`, https://github.com/UniversalDependencies/UD_Spanish-AnCora
  (commit `3ea1f747220979d91787a6d04b85734a42bf22a4`).
- Origen: el corpus AnCora (Taulé, Martí y Recasens, 2008, *AnCora: Multilevel Annotated Corpora for Catalan and
  Spanish*, LREC), en su conversión a UD.
- **Licencia: CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Se permite redistribuir y adaptar citando
  la fuente e indicando los cambios, como se hace en este archivo.

## recuerdos_zh.jsonl — Obras de Lu Xun (鲁迅全集)

- Fuente: https://github.com/Ac-heron/luxun (commit `b859e5043211b9ead7417ba3f5776e81eaf9213c`), carpeta `全集`.
- **Dominio público:** Lu Xun murió en 1936. El repositorio de origen no declara licencia propia. Se usa solo el texto
  del autor, sin las notas editoriales de las ediciones modernas.

## recuerdos_en.jsonl — UD English EWT

- Fuente: Universal Dependencies, `UD_English-EWT`, https://github.com/UniversalDependencies/UD_English-EWT
  (commit `491be069d36e378f67c29f183699eea88308ea42`).
- Origen: el English Web Treebank del LDC (blogs, grupos de noticias, correos, reseñas y preguntas y respuestas), en
  su conversión a UD (Silveira y col., 2014, *A Gold Standard Dependency Corpus for English*, LREC). Anotaciones UD
  © 2013–2021 The Board of Trustees of The Leland Stanford Junior University.
- **Licencia: CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). Este archivo se distribuye bajo la
  misma licencia (ShareAlike), con los cambios indicados arriba.
- **Aviso del propio corpus:** el README de UD indica que los textos subyacentes vienen de varias fuentes reunidas
  para el LDC English Web Treebank; algunas partes son de dominio público y otras pueden ser © 2012 Google Inc.,
  © 2011 Yahoo! Inc., © 2012 Trustees of the University of Pennsylvania u otros autores. Se usan aquí como en la
  distribución pública de UD: fragmentos para investigación, con atribución.

## recuerdos_ja.jsonl — Aozora Bunko

- Fuente: https://github.com/aozorahack/aozorabunko_text (commit `0984f7dc18a2270bdfd2ff99bf14fd1b3ebb4f65`),
  carpetas `cards/000879` (Akutagawa Ryūnosuke, †1927), `cards/000081` (Miyazawa Kenji, †1933) y `cards/000042`
  (Terada Torahiko, †1935). Subconjunto verificado contra git (`corpus_v.py`, `verificar_fuente`).
- **Dominio público:** Aozora Bunko publica obras con los derechos vencidos; el espejo no declara licencia propia. Se
  usa solo el texto de los autores, sin los datos de edición del pie (底本).
