# Prueba sellada sobre la Guardia: protocolo (BORRADOR para revisión, 30-11)

**Estado: BORRADOR. La Guardia sigue cerrada.** Nada de lo que describe este archivo se ejecuta hasta que Dennys lo
apruebe por escrito, con la lista definitiva de agujas. Todo lo que se fija aquí queda fijado **antes** de ver un solo
dato de la Guardia.

## 1. Para qué sirve

Las agujas candidatas se eligieron mirando Estudio (E) y Validación (V) en los cuatro idiomas. Elegir mirando los datos
infla los resultados aunque cada medida sea honesta. La Guardia (G, el 20 % de los documentos de cada idioma, por
sha256 del documento) no ha entrado en ninguna base, ajuste, lista, verdad ni estadística: es el examen que confirma, o
no, que las agujas aportan en datos nuevos.

**Un solo intento.** Después de abrirla, la Guardia queda gastada: cualquier ciclo posterior que quiera volver a
confirmar algo necesita datos sellados nuevos.

## 2. Qué se admite si pasa

- **Candidatas propuestas: S_tem, X_min y X_contenido.**
- X_max queda fuera por redundante: en los cuatro idiomas ≥ 98 % de sus valores son idénticos a los de X_contenido y
  ninguna aporta sobre la otra (`resultados/correlacion_X.json`, §13 de `RESULTADOS_CAPA_V.md`). Se elige
  X_contenido por tener el mejor IC inferior en el idioma más débil (en: 0,019 frente a 0,014). Si Dennys prefiere
  X_max, se cambia aquí **antes** de aprobar; después no.
- **Combinación final:** el modelo [piso + las agujas admitidas] es lo que usaría la neurona.
- Fuera, por lo ya medido: S_sk, X_sk, X_concepto y las B (fallan en en), S_tono y Cat (fallan en varios idiomas), R
  (referencia, no se admite por esta vía).

## 3. Datos

- Mismos corpus, mismas declaraciones ciegas (`declaraciones_ciegas/ciego_{es,en,zh,ja}.jsonl`, que ya incluyen los
  recuerdos de G, escritos a ciegas como el resto) y mismo `validar` (ya pasado en los cuatro idiomas).
- Recuerdos de G por idioma: es 289, en 379, zh 346, ja 296.

## 4. Base sellada

- Una base nueva por idioma con **los 1690 recuerdos (E ∪ V ∪ G)**, como en el uso real: mismo orden barajado (semilla
  2711), mismo reloj simulado también en SQLite, mismos sueños cada 50 recuerdos, mismo escritor ciego, motor real.
- Verificación en la tabla antes de medir: conjunto exacto de conceptos = E ∪ V ∪ G, sin filas repetidas.
- Script aparte, `admision/prueba_sellada.py`. Reutiliza las funciones del laboratorio sin modificarlas; la única
  diferencia de construcción es que no filtra G. No toca `core/`, `tests/`, la DB viva, los snapshots ni el QA oficial.

## 5. Pesos congelados

- Por idioma, un modelo logístico [piso, aguja] por cada aguja candidata y uno [piso, agujas admitidas] para la
  combinación, ajustados con **todos** los pares E–E y V–V de las bases ya publicadas (`v_ciego_*`, sin G), con la
  misma estandarización y regularización que el laboratorio.
- Los coeficientes (medias, desviaciones y pesos) se guardan en `admision/pesos_congelados.json` y se suben en un
  commit **anterior** a construir ninguna base sellada. En la prueba no se reajusta nada.
- El piso se calcula igual que siempre: prioridad de tipo, luego peso; peso ≥ 0,5; vecino activo.

## 6. Qué se mide (en G)

- **Primario, por idioma:** nodos A de G con lista del canal 2 restringida a vecinos de G, con al menos un positivo
  (mismo documento) y un negativo. RR del primer vecino verdadero con el modelo congelado frente al piso, empates al
  azar. Diferencia de MRR con IC95 por bootstrap de documentos (2000 réplicas, semilla 2711).
- **Potencia:** como en §11 del protocolo del Paso 3, «no medible» si hay menos de 30 nodos o menos de 10 documentos.
  Un «no medible» no cuenta como «pasa».
- **Informativo:** lista ampliada (vecinos de E ∪ V ∪ G; los de E ∪ V siempre son negativos), AUC con arista en los
  pares G–G (mínimo 0,60) y con negativos duros, ρ con el grado.

## 7. Criterio (fijado ahora)

- **Una aguja pasa** si, con su modelo congelado [piso, aguja], el IC95 inferior de la diferencia es > 0 **en cada uno
  de los cuatro idiomas** y su AUC en G–G es ≥ 0,60 en los cuatro.
- **La combinación pasa** si el IC95 inferior es > 0 en los cuatro idiomas.
- **Se admiten** las agujas que pasan. Si la combinación de las que pasan no se midió tal cual (porque alguna cayó), se
  informa la combinación medida y la neurona usará solo las que pasaron, sin reajustar contra G.
- Varias comparaciones (3 agujas × 4 idiomas): se acepta el riesgo; no se corrige el IC ni se cambia el umbral después.

## 8. Controles antes de abrir (en seco, sin datos de G)

1. **Seco con V haciendo de Guardia:** se construye la base sellada con E ∪ V, se etiqueta V como si fuera G y se
   corre todo el camino (pesos congelados ajustados solo con E, evaluación en V). Comprueba el código sin tocar G.
2. **Reproducción del ajuste:** el mismo código de congelado, ajustado solo con los pares E–E y evaluado en V,
   reproduce exactamente los Δ MRR E→V publicados en `v_ciego_*` (comprueba que congelar no cambia el modelo).
3. El script se sube y se revisa antes de la corrida real.

## 9. Después de abrir

- Se publican todos los resultados, pasen o no, en `admision/RESULTADOS_PRUEBA_SELLADA.md` y en
  `admision/resultados/sellada_{idioma}.json`, con las huellas de las bases y de los archivos ciegos.
- No se repite la prueba con otros parámetros. Si algo falla por un error de código (no por el resultado), se
  documenta, se corrige con su commit y se vuelve a correr una sola vez; el resultado previo se publica igual.
- La admisión en el motor (escribir la neurona) es otro paso, con su propio OK.

## 10. Tiempo estimado

Base completa y medición por idioma: ~2,5 h en es y en, ~20 min en zh y ja; unas 6 h en total, en dos procesos.
