# Ciclo B en CJK: protocolo fijado antes de medir (27-11)

Autorizado por Dennys el 27-11 («ábrelo como ciclo aparte ahora, fijando la hipótesis y el umbral nuevo ANTES de
medir»). Este archivo se sube en un commit **anterior** a cualquier medición del ciclo.

## 1. Qué se vio (y es lo único que se ha visto)

En la capa V con el escritor ciego (`RESULTADOS_CAPA_V.md` §8), en zh las tres agujas B dan valores idénticos:
Δ MRR +0,025 [0,006; 0,049] y AUC 0,525 (falla C3.3). En es, las mismas agujas dan +0,097 a +0,177 y AUC 0,73–0,81.

Causa verificada en el código (`capa_L/laboratorio_capa_L.py`, `Agujas._b`): un bridge de b «toca» a A si al menos
el **50 %** de las unidades del bridge están en las unidades de A (concepto + contenido + sustantivos clave + bridges).
En CJK la unidad es el **bigrama de caracteres** (`lab.unidades`). Un bridge parafraseado de 12–15 caracteres tiene
11–14 bigramas; que la mitad aparezca literalmente en otro recuerdo casi nunca ocurre. En es, la unidad es la palabra.

## 2. Hipótesis

**H-B:** la debilidad de B en zh se debe al criterio de cobertura, no a los bridges del escritor. Con un criterio
equivalente al de es, B lleva señal de documento en zh.

## 3. Criterio nuevo (único, fijado ahora)

- Se aplica **solo** a los bridges CJK: aquellos en los que al menos la mitad de sus unidades son CJK (Han, hiragana,
  katakana). Los demás bridges usan el criterio actual sin cambios; por construcción, es y en no cambian.
- Un bridge CJK de b toca a A si comparte con las unidades de A **al menos 3 bigramas** y **al menos el 25 %** de
  los bigramas del bridge.
- **Por qué esos números (sin mirar datos):** en es, un bridge de 5–6 palabras toca con el 50 %, es decir, con unas 3
  palabras compartidas. En CJK, una palabra de 2 caracteres es 1 bigrama y los bigramas que cruzan palabras no se
  comparten al parafrasear; 3 palabras compartidas en un bridge de 11–14 bigramas son ~3 bigramas, ~25 %.
- B_flag, B_weight y B_angulos se calculan igual que ahora a partir de esos aciertos.
- **Un solo intento.** Si no cumple, no se prueba otro umbral en este ciclo; B queda fuera en CJK y se reporta.

## 4. Qué se mide

- zh con el `ciego_zh.jsonl` actual (`f88363b`). La base se reconstruye en un directorio aparte
  (`/tmp/capa_V/ciclo_B/zh`), con las **mismas huellas** que `resultados/v_ciego_zh.json` (corpus, archivo ciego y
  configuración); el resultado de §8 no se toca.
- Mismo análisis que la capa V (`laboratorio_capa_V.analizar`): C3.5 por ajuste cruzado E↔V con IC95 por documento
  (2000 réplicas, semilla 2711), C3.3 (AUC con arista, duros y al azar), C3.7 (ρ con el grado), potencia.
- ja se medirá con este mismo criterio cuando tenga su archivo ciego.

## 5. Controles (si alguno falla, el ciclo no vale)

1. **Reproducción:** con el criterio original, el análisis de la base reconstruida debe dar los mismos números que
   `v_ciego_zh.json` para las 13 agujas (Δ MRR, IC95 y AUC).
2. **Aislamiento:** con el criterio nuevo, todas las agujas que no son B dan exactamente lo mismo que con el
   original.
3. **es intacto:** ningún bridge de `ciego_es.jsonl` cumple la condición de bridge CJK, así que es no cambia.

## 6. Criterio de éxito (por aguja B, en zh)

- C3.5 cruzado: IC95 inferior de la diferencia > 0; y
- C3.3: AUC ≥ 0,60; y
- C3.7: |ρ con el grado| como el resto de agujas (se informa).

Se informa además la fracción de pares V con B_flag = 1 antes y después, y el AUC con negativos duros.

## 7. Qué no hace este ciclo

No toca `core/`, `tests/`, la DB viva, los snapshots ni el QA oficial; no abre la Guardia; no modifica
`laboratorio_capa_V.py` ni `laboratorio_capa_L.py` (sus huellas y resultados quedan como están); no admite agujas.
