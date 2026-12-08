# Capa V del Paso 3: primera medición (escritor mecánico) — 27-11

[V] = verificado con datos o código; [D] = deducción o propuesta.
Protocolo: `../PROTOCOLO_PASO3.md` §4, §5 y §10 (reglas fijadas antes de medir). Tablas completas:
`resultados/tablas_mecanico.md`. Datos por idioma: `resultados/v_mecanico_{es,en,zh,ja}.json`.

## 1. Qué se midió

- **Pregunta:** ¿alguna de las 12 agujas limpias de la capa L ordena el canal 2 del motor mejor que el orden a mano
  (prioridad de tipo, luego peso)? Es el criterio C3.5.
- **Corpus públicos reales**, 1690 recuerdos por idioma: es (AnCora), en (EWT), zh (Lu Xun) y ja (Aozora). Las
  licencias están en `resultados/manifiesto_corpus.json`.
- **Verdad:** dos recuerdos son vecinos verdaderos si vienen del mismo documento.
- **Partición por documento:** Estudio 60 %, Validación 20 % y Guardia 20 %. La Guardia se ingirió, pero nadie la
  leyó.
- **Escritor:** el **mecánico**. Es el control sin conocimiento: palabras más repetidas del propio texto, sin
  dimensiones, sin categoría y sin syn. **No es el escritor que decide** (§10). El escritor ciego (sesión aislada)
  todavía no existe.
- **Motor real** sin tocar, reloj simulado también en SQLite y medición con Neurona 1, PPMI y síntesis DMN apagados.
  Tiempo: 2 h 24 min para los 4 idiomas. La base original quedó intacta tras medir (huella de tablas igual) en los
  4 idiomas.
- **Bridges rechazados por el motor** (regla mecánica): es 247, en 1, zh 89 y ja 17, de 1690. Esos recuerdos se
  guardan sin hub, como en el uso real.

## 2. Resultado principal [V]: el diseño no tiene potencia con este escritor

| idioma | aristas del canal 2 en V | positivos con arista en V | nodos evaluables (documentos) | MRR del piso |
|---|---|---|---|---|
| es | 626 | 28 | 22 (10) | 0,623 |
| en | 1168 | 18 | 17 (9) | 0,404 |
| zh | 152 | 4 | **4 (1)** | 0,794 |
| ja | 212 | 8 | **6 (3)** | 0,872 |

- **zh y ja no se pueden medir.** En zh los 4 nodos son de un solo documento, y por eso los IC95 salen degenerados
  ([0,062; 0,062]). Las ✓ de zh en `tablas_mecanico.md` son un **artefacto**, no un resultado.
- **es y en (C3.5 primario):**
  - pasan S_sk y X_sk en en, y B_angulos en en;
  - en es no pasa ninguna;
  - S+X y las 12 juntas no pasan en ninguno de los dos (IC inferior < 0).
- **Secundario «lista ampliada»** (A en V, vecinos en E ∪ V; declarado antes de ver resultados): S+X y las 12 juntas
  pasan en es y en (es: +0,267 [0,029; 0,523]; en: +0,386 [0,047; 0,717]), igual que X_min, X_max, X_contenido y
  B_angulos en es. Son los **mismos 22 y 17 nodos**, con listas más largas: no gana potencia, solo cambia la
  dificultad.
- **Regla de parada:** ninguna de las 12 cumple C3.5 en los 4 idiomas. Según §10, el escritor mecánico por sí solo no
  la dispara, porque decide el ciego. Aun así **me detengo aquí**: no invento agujas ni cambio criterios, y reporto.

## 3. Por qué hay tan pocos positivos [V]: el canal 2 casi no une recuerdos del mismo documento

Aristas entre recuerdos de E ∪ V, por tipo, y qué fracción une recuerdos del mismo documento:

| idioma | azar (pares del mismo documento) | `pmi_hebbiano` | `co_ocurrencia` | `co_nombre` |
|---|---|---|---|---|
| es | 0,35 % | 16 799 · **0,4 %** | 2534 · 2,2 % | 1276 · 8,2 % (75 % con peso < 0,5) |
| en | 0,24 % | 16 087 · **0,5 %** | 14 730 · 0,4 % | 740 · 15 % (79 % con peso < 0,5) |
| zh | 0,45 % | no nace | 4578 · 0,9 % | no nace |
| ja | 0,49 % | no nace | 4150 · 1,1 % | no nace |

- `pmi_hebbiano` une recuerdos del mismo documento **al ritmo del azar** en texto real.
- `co_ocurrencia` sale de `auto_vincular` (`sinapsis.py` ~L112–186: similitud de tokens ≥ 0,4 sin IDF,
  `idf_map=None`). Sin dimensiones compartidas nunca es `co_semantica`. Une sobre todo por palabras frecuentes: entre
  1,6 y 6 veces el azar, pero con precisión de 0,4–2,2 %.
- En zh y ja solo nace `co_ocurrencia`: ni `pmi_hebbiano` ni `co_nombre`, como ya anticipaba PLAN §9.3.
- **Consecuencia [D]:** casi ningún vecino verdadero llega a estar en el canal 2. Reordenar una lista que no lo contiene
  no puede ayudar mucho. El cuello de botella, con este escritor, es **qué candidatos entran**, no en qué orden
  quedan.

## 4. Las agujas sí llevan señal de documento [V] (C3.3, informativo)

AUC sobre **pares al azar** de Validación (todos los positivos y el mismo número de negativos al azar):

| aguja | es | en | zh | ja |
|---|---|---|---|---|
| X_max = X_contenido | 0,717 | 0,765 | 0,716 | 0,790 |
| X_min | 0,622 | 0,716 | 0,657 | 0,769 |
| B_angulos | 0,763 | 0,739 | 0,615 | 0,743 |
| S_sk | 0,603 | 0,635 | 0,594 | 0,678 |
| R (referencia) | 0,513 | 0,613 | 0,587 | 0,553 |

- Hasta el escritor mecánico deja agujas con señal en los 4 idiomas.
- C3.7 (hubs): ρ con el grado ≤ 0,21 en todas.
- C3.3 **con arista** (el primario) pasa en es y en para S_sk, las X y las B, pero en zh y ja hay 4 y 8 positivos:
  no es medible.
- S_tem, S_tono y Cat quedan «no medibles» (C3.8) con este escritor, como estaba previsto.

## 5. Qué propongo [D] (nada se ejecuta sin OK)

1. **El escritor ciego es el paso decisivo**, y además puede cambiar el canal 2.
   - Con dimensiones, `auto_vincular` crea `co_semantica` (prioridad 2).
   - Con syn, `vincular_por_sinonimos` crea `sinonimo_explicito` (prioridad 1).
   - Las dos deberían unir más recuerdos del mismo documento.
   - El paquete y las instrucciones están listos (`INSTRUCCIONES_ESCRITOR_CIEGO.md`, `laboratorio_capa_V.py
     exportar`): 1690 recuerdos por idioma.
   - Para no gastar 6760 declaraciones a ciegas, propongo **empezar por es y zh** (una escritura latina y una CJK) y
     comprobar la potencia antes de seguir.
2. **Regla de potencia antes del ciego** (enmienda; requiere OK): C3.5 es «no medible por potencia» si hay menos de
   30 nodos evaluables o menos de 10 documentos. Así no se repite el artefacto de zh.
   Dos formas de ganar potencia sin tocar la Guardia:
   - **ajuste cruzado E↔V**: se ajusta con E y se evalúa en V, y al revés. Usa los nodos de las dos particiones y
     duplica los evaluables;
   - **más N** en es, zh y ja. Hay más documentos disponibles (AnCora 1635, Aozora 981, Lu Xun ~2400 recuerdos). En
     inglés el límite es EWT (1697), salvo que se acepte GUM (CC BY-NC-SA) u otra fuente.
3. **Verdad ampliada**, ya prevista en §4: documentos distintos enlazados por una entidad común poco frecuente
   también cuentan como positivos. Añade positivos reales, sin inventar agujas.
4. **Para el Paso 4 y los tickets del motor** (anotado, sin tocar el motor):
   - `pmi_hebbiano` no distingue documentos en texto real;
   - `auto_vincular` sin IDF une por palabras frecuentes;
   - en CJK, el canal 2 es casi solo `co_ocurrencia`.
   - Si con el escritor ciego tampoco entran los vecinos verdaderos, la ganancia de una neurona que solo **ordena** el
     canal 2 tiene un techo bajo. La pregunta pasaría a ser si se le permite **proponer candidatos**, cosa que hoy
     las normas no contemplan (piso, sin borrar, ordena el canal 2). Eso lo decide Dennys.

## 6. Incidentes [V]

- El primer `subir()` del idioma es falló al hacer rebase, porque había cambios sin commit en el árbol. El resultado
  quedó en un commit local y se subió en el siguiente push. Los demás idiomas subieron solos.
- La «lista ampliada» se añadió durante la corrida. Solo cambia el análisis, que se recalculó desde las mediciones
  guardadas (`laboratorio_capa_V.py analizar mecanico`). Las bases no se reconstruyeron.


## 7. Escritor ciego en español (27-11) [V]

**Qué se midió.** `ciego_es.jsonl` de `956cc9b`: 1690 declaraciones escritas en una sesión aislada que solo vio
`paquete_ciego/` (id + contenido, en orden barajado). Pasa `validar`, incluido el control contra plantillas de §11.2
del protocolo. Motor real, reloj simulado también en SQLite, **Guardia fuera de la base** (verificado en la tabla: 1401
filas = E ∪ V exacto, cero de G). Resultado: `resultados/v_ciego_es.json` (commit automático `6ecaf23`); tablas:
`resultados/tablas_ciego.md`. Tiempo: 1 h 56 min (construcción ~26 min, medición ~90 min).

**Antes de mirar los números se comprobó que no hay fuga por orden:** en el paquete y en el archivo ciego los recuerdos
del mismo documento quedan contiguos 3 veces (azar 4,8 ± 2,2) y a 253 posiciones de media. El escritor solo pudo
relacionarlos por el contenido.

| | mecánico (`b416888`, con Guardia en la base) | **ciego** |
|---|---|---|
| pares V · positivos V | 626 · 28 | **766 · 80** |
| nodos evaluables (cruzado E+V) · documentos | 22 en V (10 doc.), solo E→V | **252 · 95** (potencia ✓, mínimo 30 · 10) |
| MRR del piso | 0,623 | **0,821** |
| bridges rechazados | 247 | **0** |

**C3.5 primario (ajuste cruzado E↔V, IC95 por documento, 2000 réplicas):**

| aguja | Δ MRR [IC95] | | aguja | Δ MRR [IC95] |
|---|---|---|---|---|
| S_tem | +0,070 [0,035; 0,107] ✓ | | X_contenido | +0,243 [0,194; 0,293] ✓ |
| S_tono | −0,002 [−0,019; 0,018] ✗ | | B_flag | +0,097 [0,060; 0,134] ✓ |
| S_sk | +0,164 [0,121; 0,209] ✓ | | B_weight | +0,097 [0,060; 0,134] ✓ |
| X_min | +0,210 [0,165; 0,254] ✓ | | B_angulos | +0,177 [0,131; 0,226] ✓ |
| X_max | **+0,247 [0,198; 0,296] ✓** | | Cat | −0,003 [−0,020; 0,014] ✗ |
| X_concepto | +0,206 [0,157; 0,254] ✓ | | *S+X* | +0,219 [0,166; 0,274] ✓ |
| X_sk | +0,220 [0,172; 0,268] ✓ | | *12 limpias* | +0,217 [0,162; 0,272] ✓ |
| R (referencia) | +0,105 [0,066; 0,146] ✓ | | *12 + R* | +0,231 [0,178; 0,283] ✓ |

- **10 de las 12 limpias cumplen en es**; no cumplen S_tono ni Cat. Cat casi no varía: una categoría cubre el 95,4 %.
- La lista ampliada y la verdad con puente dan lo mismo, con algo más de margen (secundarias, no admiten).
- C3.3: AUC de X_max 0,903 y X_contenido 0,902; los negativos duros apenas lo bajan (0,838–0,836). ρ con el grado
  entre −0,24 y −0,01 (C3.7 ✓). R: AUC 0,613, la más baja de las que cumplen.

**Qué significa y qué no.**
- [V] Con un escritor que lee de verdad, las agujas S, X y B ordenan el canal 2 mejor que el piso, en español, con
  margen y con potencia. Con el mecánico no se podía saber: no había nodos.
- [D] La mejora es grande (+0,25 de MRR sobre un piso de 0,82), pero es un solo idioma. **La regla de parada y la
  admisión se deciden por idioma**: falta zh. Su archivo ciego actual es una plantilla y no pasa `validar`.
- No se admite ninguna aguja todavía (C3.5 debe cumplirse en cada idioma; además C3.1, C3.2, C3.7 y C3.8).


## 8. Escritor ciego en chino y regla de parada en es + zh (27-11) [V]

**Qué se midió.** `ciego_zh.jsonl` de `f88363b` (1690, pasa `validar` y el control contra plantillas; una sola
categoría, «General», en el 100 %). Antes de medir se revisó a mano: conceptos, sustantivos clave y bridges propios de
cada texto, 8751 syn distintos, 63 de 8450 bridges literales. Orden sin fuga: recuerdos del mismo documento contiguos 9
veces (azar 6,3 ± 2,5). Motor real, Guardia fuera de la base (1344 filas = E ∪ V exacto, cero de G), 0 bridges
rechazados. Resultado: `resultados/v_ciego_zh.json` (commit automático `4f242fa`), 868 s.

| | es | zh |
|---|---|---|
| pares V · positivos V | 766 · 80 | 1032 · 80 |
| nodos del cruzado · documentos | 252 · 95 | 227 · 81 |
| MRR del piso | 0,821 | 0,673 |
| tipos de arista en V | sobre todo `pmi_hebbiano` | solo `co_ocurrencia` y `sinonimo_explicito` |

**C3.5 primario (cruzado E↔V) y C3.3 (AUC con arista, mínimo 0,60):**

| aguja | es Δ MRR | zh Δ MRR | AUC es · zh | lectura |
|---|---|---|---|---|
| S_tem | +0,070 ✓ | +0,065 ✓ | 0,851 · 0,703 | cumple en los dos |
| S_tono | −0,002 ✗ | +0,047 ✓ | 0,559 · 0,623 | solo zh |
| S_sk | +0,164 ✓ | +0,176 ✓ | 0,774 · 0,771 | cumple en los dos |
| X_min | +0,210 ✓ | +0,182 ✓ | 0,769 · 0,785 | cumple en los dos |
| X_max | +0,247 ✓ | +0,260 ✓ | 0,903 · 0,839 | cumple en los dos |
| X_concepto | +0,206 ✓ | +0,150 ✓ | 0,838 · 0,697 | cumple en los dos |
| X_sk | +0,220 ✓ | +0,195 ✓ | 0,812 · 0,792 | cumple en los dos |
| X_contenido | +0,243 ✓ | +0,253 ✓ | 0,902 · 0,839 | cumple en los dos |
| B_flag / B_weight | +0,097 ✓ | +0,025 ✓ (IC inf. 0,006) | 0,731 · **0,525** | C3.5 en los dos, pero falla C3.3 en zh |
| B_angulos | +0,177 ✓ | +0,025 ✓ (IC inf. 0,006) | 0,813 · **0,525** | igual |
| Cat | −0,003 ✗ | no medible (constante) | 0,531 · — | no |
| R (referencia) | +0,105 ✓ | +0,124 ✓ | 0,613 · 0,646 | referencia, no se admite por esta vía |
| *S+X* | +0,219 ✓ | +0,281 ✓ | | |
| *12 limpias* | +0,217 ✓ | +0,285 ✓ | | |

(IC95 completos en `resultados/tablas_ciego.md`; ρ con el grado entre −0,24 y +0,07 en todas: C3.7 ✓.)

**Regla de parada (§10): NO se activa.** Con el escritor ciego, en es y en zh, cumplen C3.5 las S y X (y la
combinación S+X con margen: IC inferior 0,166 y 0,229).

**Lectura.**
- [V] **Siete agujas cumplen C3.5 y C3.3 en los dos idiomas:** S_tem, S_sk y las 5 X. Las B cumplen C3.5 en los dos,
  pero en zh casi no tienen señal (AUC 0,525).
- [V] En zh las tres B dan valores idénticos porque casi siempre valen 0. Causa verificada en el código: en CJK la
  unidad de un bridge es el bigrama de caracteres y la aguja exige que al menos la mitad de los bigramas del bridge
  esté en el otro recuerdo; con bridges parafraseados de 12–15 caracteres casi nunca ocurre. Es una propiedad del
  medidor, no del escritor. **No se cambia a posteriori** (sería ajustar tras ver resultados); queda como ticket para
  un ciclo nuevo con umbral fijado antes.
- [V] X_max y X_contenido coinciden en zh (el máximo siempre viene del contenido).
- [D] Ninguna aguja queda admitida todavía. Faltan: decidir si en y ja entran antes de admitir (C3.5 dice «en cada
  idioma»; el plan de §11 fijó es + zh primero), C3.8 y la prueba sellada sobre la Guardia, que solo se abre con
  autorización.


## 9. Ticket de reproducibilidad de ja (27-11) [V]

- **Síntoma:** al regenerar el corpus, ja daba 870 documentos disponibles en vez de los 981 del manifiesto de
  `3389ab8`, con otra partición; es, en y zh salían idénticos.
- **Causa en el código [V]:** `traer()` solo fijaba el subconjunto de carpetas (`sparse-checkout`) al clonar. Un clon
  previo en `/tmp` con otras carpetas se reutilizaba sin aviso. Las tres carpetas fijadas tienen 968 archivos en el
  commit registrado, así que 981 documentos no salen de ellas. Reproducido: con una carpeta de más el código antiguo
  da 876 documentos. Qué carpetas tenía el clon de `3389ab8` no se puede saber [D]: aquella copia ya no existe.
- **Corrección:** `traer()` fija el subconjunto siempre y `verificar_fuente()` exige HEAD = commit registrado, sin
  cambios ni archivos ajenos, ninguna carpeta fuera del subconjunto y los archivos en disco = los de git. El manifiesto
  guarda `huella_fuente` (árboles git de las rutas leídas).
- **Pruebas:** clon actual, clon viciado con una carpeta extra (se corrige solo) y clon desde cero dan el mismo
  manifiesto; un archivo ajeno detiene la generación. es, en y zh conservan sus huellas.
- **Consecuencia:** la referencia de ja pasa a ser la nueva (870 documentos, huella `a9783ac2…`).
  `resultados/v_mecanico_ja.json` se midió con el corpus antiguo: queda como se midió, **no reproducible**, y no se
  usa para nada del escritor ciego.


## 10. Escritor ciego en inglés y estado con es + zh + en (27-11) [V]

**Qué se midió.** `ciego_en.jsonl` de `1618c40` (1690, 17 lotes; pasa `validar` y el control contra plantillas;
categorías General 88 %, Lesson 11 %, Principle 1 %). Revisión a mano: declaraciones propias de cada texto, 11 532 syn
distintos, 32 de 8450 bridges literales; 435 bridges del ángulo «ingenuo» empiezan por «can a…» (estilo, con texto
distinto); el último lote tiene bridges más cortos (5,7 palabras frente a 7,6). Orden sin fuga: contiguos del mismo
documento 4 (azar 3,4 ± 1,8). Motor real, Guardia fuera de la base (1311 filas = E ∪ V exacto, cero de G), 0 bridges
rechazados. Resultado: `resultados/v_ciego_en.json` (commit automático `eb15c87`), 1 h 38 min.

| | es | en | zh |
|---|---|---|---|
| pares V · positivos V | 766 · 80 | 2186 · 102 | 1032 · 80 |
| nodos del cruzado · documentos | 252 · 95 | 179 · 68 | 227 · 81 |
| MRR del piso | 0,821 | 0,722 | 0,673 |

**C3.5 cruzado (Δ MRR [IC95]) y C3.3 (AUC):**

| aguja | es | en | zh | ¿cumple C3.5 en los tres? |
|---|---|---|---|---|
| S_tem | +0,070 ✓ | +0,075 [0,020; 0,133] ✓ | +0,065 ✓ | **sí** |
| S_tono | ✗ | −0,006 ✗ | +0,047 ✓ | no |
| S_sk | +0,164 ✓ | +0,053 [−0,004; 0,111] ✗ | +0,176 ✓ | no (en, por poco) |
| X_min | +0,210 ✓ | +0,075 [0,011; 0,143] ✓ | +0,182 ✓ | **sí** |
| X_max | +0,247 ✓ | +0,079 [0,014; 0,146] ✓ | +0,260 ✓ | **sí** |
| X_concepto | +0,206 ✓ | +0,003 [−0,043; 0,053] ✗ | +0,150 ✓ | no |
| X_sk | +0,220 ✓ | +0,048 [−0,010; 0,106] ✗ | +0,195 ✓ | no (en, por poco) |
| X_contenido | +0,243 ✓ | +0,082 [0,019; 0,150] ✓ | +0,253 ✓ | **sí** |
| B_flag / B_weight | +0,097 ✓ | −0,004 [−0,051; 0,039] ✗ (AUC 0,797) | +0,098 ✓ (criterio CJK) | no |
| B_angulos | +0,177 ✓ | +0,017 [−0,047; 0,080] ✗ (AUC 0,835) | +0,101 ✓ (criterio CJK) | no |
| Cat | ✗ | +0,002 ✗ | no medible | no |
| R (referencia) | +0,105 ✓ | +0,059 ✓ | +0,124 ✓ | referencia |
| *S+X* | +0,219 ✓ | **+0,125 [0,064; 0,190] ✓** | +0,281 ✓ | sí |
| *12 limpias* | +0,217 ✓ | +0,135 [0,071; 0,202] ✓ | +0,285 ✓ | sí |

(zh de B con el criterio CJK del ciclo `ciclo_B_cjk/`; el resto, de `resultados/tablas_ciego.md`. ρ con el grado en en
entre −0,06 y 0,00: C3.7 ✓.)

**Regla de parada: NO se activa en en** (S+X cumple con IC inferior 0,064).

**Lectura.**
- [V] **Cuatro agujas cumplen C3.5 y C3.3 en es, en y zh:** S_tem, X_min, X_max y X_contenido. S_sk y X_sk fallan en
  en por poco (IC inferior −0,004 y −0,010); X_concepto no aporta en en.
- [V] En en las mejoras son más pequeñas (S+X +0,125 frente a +0,219 y +0,281).
- [V] Las B en en distinguen bien «mismo documento» (AUC 0,80–0,84) pero no mejoran el orden del canal 2 sobre el piso:
  la señal que llevan ya la recoge el piso en en (allí nacen muchas `co_ocurrencia` y `pmi_hebbiano` en V).
- [D] Una explicación posible de la diferencia de en: EWT mezcla correos, reseñas y foros, con documentos cortos y
  heterogéneos; no se ha comprobado.
- Ninguna aguja queda admitida: falta ja (con el criterio B para CJK) y después la prueba sellada.


## 11. Escritor ciego en japonés y estado con los 4 idiomas (30-11) [V]

**Qué se midió.** `ciego_ja.jsonl` de `cf7c70e` (1690, 17 lotes; pasa `validar` y el control contra plantillas;
categorías General 90 %, Principle 8 %, Lesson 2 %). Revisión a mano: declaraciones propias de cada texto, 0 bridges
literales, 8597 syn distintos; los bridges del último lote son más largos (31,6 caracteres frente a 20–22) y algunos
`sinonimo` resumen el texto entero. Orden: el archivo sigue exactamente el orden del paquete (barajado con semilla
fija); contiguos del mismo documento 12 (azar 6,8 ± 2,9, algo alto pero fijado por el paquete, no por el escritor).
Motor real, Guardia fuera de la base (1394 filas = E ∪ V exacto, cero de G), 0 bridges rechazados. Resultado:
`resultados/v_ciego_ja.json` (commit automático `b8307c4`), 524 s; ciclo B: `ciclo_B_cjk/resultados/b_cjk_ja.json`.

| | es | en | zh | ja |
|---|---|---|---|---|
| nodos del cruzado · documentos | 252 · 95 | 179 · 68 | 227 · 81 | 391 · 122 |
| MRR del piso | 0,821 | 0,722 | 0,673 | 0,747 |

**C3.5 cruzado (Δ MRR) en los 4 idiomas** (B de zh y ja con el criterio CJK del ciclo B):

| aguja | es | en | zh | ja | C3.5 en los 4 | C3.3 (AUC ≥ 0,60) en los 4 |
|---|---|---|---|---|---|---|
| S_tem | +0,070 | +0,075 | +0,065 | +0,064 | **✓** | ✓ (mín. 0,689 en ja) |
| X_min | +0,210 | +0,075 | +0,182 | +0,298 | **✓** | ✓ |
| X_max | +0,247 | +0,079 | +0,260 | +0,290 | **✓** | ✓ |
| X_contenido | +0,243 | +0,082 | +0,253 | +0,289 | **✓** | ✓ |
| S_sk | +0,164 | +0,053 ✗ | +0,176 | +0,285 | no (en, IC inf. −0,004) | ✓ |
| X_sk | +0,220 | +0,048 ✗ | +0,195 | +0,271 | no (en, IC inf. −0,010) | ✓ |
| X_concepto | +0,206 | +0,003 ✗ | +0,150 | +0,233 | no | ✓ |
| B_flag / B_weight | +0,097 | −0,004 ✗ | +0,098 | +0,085 | no (en) | — |
| B_angulos | +0,177 | +0,017 ✗ | +0,101 | +0,155 | no (en) | — |
| S_tono | ✗ | ✗ | +0,047 | +0,017 ✗ | no | no |
| Cat | ✗ | ✗ | no medible | +0,003 ✗ | no | no |
| R (referencia) | +0,105 | +0,059 | +0,124 | +0,129 | ✓ | ✓ (no se admite por esta vía) |
| *S+X* | +0,219 | +0,125 | +0,281 | **+0,333** | ✓ | |

**Regla de parada: no se activa en ningún idioma.**

**Lectura.**
- [V] **Cuatro agujas cumplen C3.5 y C3.3 en los cuatro idiomas con el escritor ciego:** S_tem, X_min, X_max y
  X_contenido. ρ con el grado ≤ 0,11 en valor absoluto en todos los idiomas (C3.7 ✓).
- [V] ja da las mejoras más grandes (S+X +0,333) y la mayor potencia (391 nodos, 122 documentos).
- [V] El único idioma que tumba a S_sk, X_sk, X_concepto y las B es en.
- [V] Cat no aporta en ningún idioma, ni siquiera en ja, donde ya varía (10 % fuera de «General»).
- [D] Candidatas a admisión: S_tem, X_min, X_max y X_contenido. X_max y X_contenido dan números casi idénticos en los
  cuatro idiomas (AUC 0,903/0,902, 0,819/0,820, 0,839/0,839, 0,930/0,930): probablemente admitir las dos sea
  redundante (no se ha medido su correlación por par). Falta lo que el protocolo exige además (C3.8, C3.6 si pasa
  por el buscador) y la prueba sellada sobre la Guardia, que solo se abre con autorización.


## 12. Observación aparte: el inglés es más débil (30-11, sin ciclo)

Decisión de Dennys (30-11): **no se abre ciclo** para investigarlo ahora; la prioridad es cerrar el Paso 3. Queda
anotado para después.

- [V] En en las mejoras sobre el piso son menores que en los otros tres idiomas (S+X +0,125 frente a +0,219, +0,281 y
  +0,333), y es el único idioma donde fallan S_sk, X_sk, X_concepto y las B. En en el piso ya tiene muchas aristas
  `co_ocurrencia` y `pmi_hebbiano` en V (1146 y 934 de 2186), y las B distinguen «mismo documento» (AUC 0,80–0,84)
  sin mejorar el orden.
- [D] Hipótesis sin comprobar: UD English-EWT mezcla correos, reseñas, foros y blogs con documentos cortos y
  heterogéneos; la señal de documento la recoge antes el piso.
- Si se retoma: comparar por género de EWT (el id de documento lo indica) y por longitud de documento, con el protocolo
  fijado antes de mirar.


## 13. ¿X_max y X_contenido son redundantes? Medido par a par (30-11)

Script `admision/correlacion_X.py` → `admision/resultados/correlacion_X.json`. Bases reconstruidas de cero (es, en, zh)
o reutilizadas tras comprobar las huellas (ja). **Control:** en los cuatro idiomas reproduce exactamente n_pares,
positivos y el Δ cruzado con IC95 publicados de ambas agujas.

| | es | en | zh | ja |
|---|---|---|---|---|
| Pearson / Spearman (pares E∪V) | 0,988 / 0,983 | 0,988 / 0,982 | 0,998 / 0,997 | 0,994 / 0,993 |
| valor idéntico (E∪V · V) | 99,4 % · 99,5 % | 98,4 % · 99,0 % | 99,8 % · 100 % | 99,0 % · 99,0 % |
| listas con el mismo orden · τ medio | 87,7 % · 0,988 | 75,4 % · 0,982 | 94,7 % · 0,995 | 89,0 % · 0,989 |
| X_contenido sobre [piso, X_max] | −0,001 [−0,005; 0,001] | +0,003 [0,000; 0,006] | −0,000 [−0,004; 0,004] | +0,002 [−0,000; 0,006] |
| X_max sobre [piso, X_contenido] | +0,003 [0,000; 0,007] | −0,001 [−0,003; 0,001] | +0,007 [−0,001; 0,019] | +0,003 [0,000; 0,008] |

- [V] Son la misma señal: ≥ 98 % de valores idénticos y ninguna aporta sobre la otra en ningún idioma (IC inferior
  ≤ 0; donde vale 0,000 es porque el bootstrap no movió nada, no un aporte).
- **Decisión:** al protocolo de la prueba sellada va **una sola**. Recomendación: **X_contenido**, con un criterio
  fijado antes de abrir G: el mejor IC inferior en el idioma más débil (en: 0,019 frente a 0,014). La diferencia es
  mínima y queda a decisión de Dennys.


## 14. Epílogo: qué pasó con la prueba sellada (nota añadida el 06-12, sin cambiar lo anterior)

Las secciones 11 y 13 dejan la prueba sellada como pendiente. Ese pendiente ya está cerrado:

- **Prueba sellada sobre la Guardia (1-12):** protocolo aprobado con la lista S_tem, X_min y X_contenido, pesos
  congelados antes de abrir (`8ba7fef`) y un solo intento (`9bb1cb0`). **Ninguna aguja quedó admitida**, ni la
  combinación: todas fallan en en. Fuera de en, X_contenido y la combinación pasan en es, zh y ja. La Guardia vieja
  quedó gastada. Detalle: [`admision/RESULTADOS_PRUEBA_SELLADA.md`](admision/RESULTADOS_PRUEBA_SELLADA.md).
- **Lo que vino después:** el Ciclo 3 rehízo las agujas con las unidades U3 y una rareza congelada, y se evaluó sobre
  una Guardia nueva (G_nueva y, en zh, el suplemento G_zh2). De ahí salió el ancla lineal de 17 entradas, con pesos
  congelados en `0356cb4`, que es la Estrella C3 que hoy ordena el canal 2. Detalle:
  [`../ciclo_3/RESULTADOS_CICLO_3.md`](../ciclo_3/RESULTADOS_CICLO_3.md).
- Las cifras y lecturas de las secciones 1–13 siguen siendo las de su fecha; esta nota solo dice dónde terminó el
  pendiente.

