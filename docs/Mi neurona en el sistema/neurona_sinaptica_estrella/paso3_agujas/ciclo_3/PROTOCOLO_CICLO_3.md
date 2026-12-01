# Ciclo 3 de la neurona sináptica: protocolo (solo documento, para revisión, 1-12)

**Estado:** **aprobado por Dennys (1-12) con 4 ajustes obligatorios, ya incorporados** (§0). Luz verde para los
pasos 1–5 (hasta el reporte de E ↔ V). Antes de exportar G_nueva hay que parar y presentar los resultados.
Dennys aprobó (1-12) abrir el Ciclo 3 y reabrir la rareza congelada: misma idea de referencia fija que
`db/hebbian_clusters.json`, calculada **solo sobre E**, sin leer nunca V, G ni la base viva, con C3.1 = 100 %.
Este documento incorpora sus correcciones de auditoría.

Notación: [V] verificado con código o datos del repositorio; [D] deducido o propuesto.

## 0. Ajustes de la aprobación (1-12)

1. **K_c = 100** en vez de 32 (§6). En la DB viva la mediana de vecinos es 35 y el p90 es 97 (Exp. 14). Con 32, en
   los nodos densos de en las `pmi_hebbiano` (prioridad 9) quedarían fuera antes de que la neurona las vea.
2. **r0 continua para unidades nuevas y simetría en V → E** (§4). La fórmula pasa a log(N/máx(1, df)) / log N, al
   cuadrado, para que df = 1 y una unidad fuera de tabla valgan las dos 1,00. En V → E se usa una tabla calculada solo
   con V.
3. **C3.3 como puerta para agujas dispersas** (§7). Se exige IC95 inferior del AUC > 0,50 en los 4 idiomas, y se
   informa aparte cuáles superan 0,60. Una aguja que vale 0 en más del 80 % de los pares tiene techo de AUC < 0,60
   aunque acierte siempre que se activa.
4. **Adam y bono posicional** (§8):
   - Adam con lr = 0,03 y L2 = 10⁻³, como `neurona.py`; 3 semillas fijas, elegidas solo dentro de entrenamiento.
   - Margen ε ∈ {0; 0,05; 0,1; 0,2; 0,5; 1,0} × σ, aplicado como bono posicional transitivo sobre el puesto del piso.
   - La regla MLP frente a lineal queda tal cual.

## 1. Por qué hay un Ciclo 3

- [V] **La prueba sellada del Paso 3** (`capa_V/admision/RESULTADOS_PRUEBA_SELLADA.md`, `9bb1cb0`) no admitió ninguna
  aguja: en no confirma (combinación +0,006 [−0,094; 0,132]). La Guardia original quedó **gastada**.
- [V] **La auditoría posterior**, verificada contra el código y los datos, encontró fallos de diseño:

| hallazgo | dato |
|---|---|
| El piso se metió en el modelo como un número, `p = −100·prioridad + peso`, y el modelo logístico global le suma la aguja | con los pesos de en, una `pmi_hebbiano` necesita ΔX_contenido ≥ 0,196 para pasar a una `co_ocurrencia` |
| El laboratorio **no aplicó** los topes reales del canal 2 que define el PLAN (L138): manual arriba, máximo 2 `sinonimo_explicito` y corte en 5 vecinos | `core/memory/synapses.py` L505–581 frente a `preparar_listas` del laboratorio |
| Las X buscan subcadenas (`s in t`, `laboratorio_capa_L.py` L550) | X_contenido > 0 en el 16,5 % de los pares al azar de en (5,7 % en es); 39 % y 37 % de esos aciertos no son la palabra completa |
| No hay ninguna aguja de rareza | sustantivos más repetidos en `ciego_en`: service 111, place 94, people 91, food 81, time 80 |
| S_idf es una suma sin normalizar (L560) | falló C3.7 en 1 de 24 celdas (ρ = 0,337) |
| `leer_rasgos` no lee `largo_plazo.sinonimos` | campo presente en el 96 % de la DB histórica (GUIA §3) |
| Ninguna aguja compara directamente contenido con contenido | dos de las tres finalistas dependían al 100 % de `sustantivos_clave` |
| `U()` del laboratorio (`h2_medicion/laboratorio_h2.py` L60–82) no está alineada con H1 | cuenta bigramas solo de hiragana y una hiragana suelta; además parte el hangul en bigramas. `core/cjk_unidades.py` L78 descarta los dos primeros casos y deja el coreano como palabras |
| Las `co_ocurrencia` de en son casi todas falsas | en V, 98,8 % falsas (1146 aristas); en G, 948 de 1700 aristas. `consolidation.py` L96/L155: `\w{4,}` sin stopwords (ticket #7 del PLAN) |

## 2. Qué no cambia

- **Normas de la GUIA §1:** sin `core/`, `tests/`, DB viva, snapshots ni QA oficial. Escritura detectada por Unicode,
  sin listas de palabras ni `\w{4,}`. CPU y numpy. NORMA MÁXIMA F(D,q) = F(D∪I,q).
- **Datos de trabajo:**
  - corpus, partición, declaraciones ciegas de E y V, motor y construcción de las bases (`hijo_construir`): los mismos
    de `capa_V`. La base E∪V de cada idioma es la publicada, y se verifica por huellas.
  - **la Guardia vieja no entra en el Ciclo 3**, ni para ajustar ni para diagnosticar ni para evaluar.
- **Laboratorios de los ciclos cerrados:** no se reescriben. Así sus resultados publicados siguen siendo
  reproducibles. Todo lo nuevo vive en `ciclo_3/`.

## 3. Unidades: `U3`, alineada con H1

`ciclo_3/unidades3.py`:
- **Escrituras sin espacios (chino, japonés):** exactamente `core.cjk_unidades.unidades`, importada en solo lectura.
  - bigramas de cada corrida, salvo los solo hiragana (`hh`);
  - una corrida de un solo ideograma o katakana es una unidad; una hiragana suelta no.
- **El resto del texto (latín, hangul, cirílico…):** `core.cjk_unidades.sin_cjk`, luego NFKC + `casefold`, y se corta
  en todo carácter cuya categoría Unicode no empiece por L, M o N.
  - **Palabras completas, sin largo mínimo y sin raíces truncadas.**
  - Las palabras frecuentes no se quitan con una lista: las apaga la rareza (§4).
- **Prueba antes de medir:**
  - para textos CJK, `U3(t) ∩ CJK == cjk_unidades.unidades(t)` en el 100 % de los recuerdos de E y V;
  - para textos latinos, ningún «rat» dentro de «corporate»: test unitario con los casos de la auditoría
    (`rat`/`corporate`, `pp`/`oportunidad`, `子`/`男子`).

## 4. Rareza congelada `r0` (solo E)

**Fórmula** (continua, sin cortes a mano). Por idioma ℓ, con N_E,ℓ = número de recuerdos de E de ese idioma y
df_E,ℓ(u) = número de recuerdos de E que contienen la unidad u:

  r0_ℓ(u) = ( log(N_E,ℓ / máx(1, df_E,ℓ(u))) / log N_E,ℓ )²     ∈ [0, 1]      (ajuste 2)

  Una unidad única en E (df = 1) y una fuera de tabla (df = 0) valen exactamente 1,00: no cambia la escala entre
  entrenamiento y evaluación.

- **Diccionario único:** r0(u) = mín sobre los idiomas en cuya tabla aparece u. En producción la neurona no necesita
  saber el idioma de cada recuerdo.
- **Unidad que no está en la tabla:** r0 = 1,0, igual que df = 1. Es el caso de un nombre propio, código o jerga
  del usuario.
- **Tres tablas, fijadas ahora (ajuste 2):**
  - `rareza_E.json`, solo con E: se usa en E → V, tanto para las agujas de entrenamiento como para las de evaluación;
  - `rareza_V.json`, solo con V: se usa en V → E, así que E queda 100 % sin ver también para la rareza;
  - `rareza_EV.json`, con E ∪ V: solo para el congelado final antes de G_nueva (§10.2), que nunca la ve.
  - Las tres se suben juntas en un commit anterior a medir nada.
- **De dónde salen las unidades de cada recuerdo de E:** concepto (sin el sufijo `_<rid>`, que solo existe en el
  laboratorio), contenido, `syn` y `sustantivos_clave`, tal como quedan en la base E∪V publicada.
  Se cuenta presencia, no frecuencia.
- **Dimensiones**, para S_tem_idf: misma fórmula sobre los **nombres** de las dimensiones temáticas de los recuerdos
  de E (sin `auto_generada = 1`).
- **Congelado:** cada tabla guarda unidades, dimensiones, N y las huellas del corpus y del ciego. El script falla si
  alguna fila usada para calcular una tabla no es de su partición.
- **Invariancia [D]:** r0 no lee la base viva, así que C3.1 es 100 % por construcción. Se comprueba igual (§7).
- **Fuga [D]:** en cada dirección, la tabla sale de la misma partición que entrena, nunca de la que se evalúa. La
  confirmación final es en G_nueva, que ninguna tabla ve.

## 5. Batería de agujas

Ocho agujas, todas en [0, 1], locales (solo leen A, B y tablas congeladas) y simétricas en A y B.

Notación: T(x) = U3 de concepto + contenido de x; S(x) = U3 de `syn`; K(x) = lista de `sustantivos_clave`.
Para una frase s, u(s) = U3(s) y r0(s) = media de r0 sobre u(s). La frase «está en» un texto si **todas** sus
unidades están en el U3 de ese texto: palabra completa, nunca subcadena.

| # | aguja | definición | por qué |
|---|---|---|---|
| 1 | **C_tfidf** | coseno entre vectores con peso log(1 + tf(u)) · r0(u) sobre T(A) y T(B) | contenido ↔ contenido; funciona aunque falten `sk` y `bridges` |
| 2 | **R_max** | máx de r0(u) para u en (T ∪ S ∪ U3(K))(A) ∩ (…)(B); 0 si no comparten nada | pico raro compartido (giro dentado) |
| 3 | **R_pistas** | M = Σ r0(u) sobre esa intersección; R_pistas = 1 − exp(−(M − R_max)) | masa rara **sin el pico**: vale 0 si comparten una sola pista (regla `una_sola`) |
| 4 | **X_r0_max** | máx(X(A→B), X(B→A)), con X(A→B) = Σ_{s∈K(A), s está en B} r0(s) / Σ_{s∈K(A)} r0(s); B = concepto + contenido + sk | X por palabra completa y con rareza |
| 5 | **X_r0_min** | mín(X(A→B), X(B→A)) | reciprocidad (anti-paraguas) |
| 6 | **Syn_cruzado** | igual que X, pero con los elementos de `l.sinonimos` de A contra concepto + contenido + syn de B; máx de las dos direcciones | aprovecha `sinonimos` y desempata los `sinonimo_explicito` genéricos |
| 7 | **S_tem_idf** | Jaccard ponderado de las dimensiones temáticas: Σ_{d∈A∩B} r0(d) / Σ_{d∈A∪B} r0(d) | corrige S_idf: dividido por la unión, queda en [0, 1] |
| 8 | **B_r0** | por cada bridge k de B, cob_k = Σ_{u∈u(k)∩(T∪S)(A)} r0(u) / Σ_{u∈u(k)} r0(u); B_r0 = máx de las dos direcciones de la media de cob_k | puentes del hub, continua y sin umbral; la gramática en hiragana ya está fuera por U3 |

- Para leer `sinonimos`, el módulo del Ciclo 3 lee también esa columna. No se toca `leer_rasgos` de la capa L.
- Si un recuerdo no tiene `sk`, `syn` o `bridges`, su aguja vale 0. C_tfidf, R_max y R_pistas siguen funcionando.

## 6. Piso real del canal 2 y métrica

- **Piso:** réplica exacta de `obtener_asociaciones_enriquecidas`.
  - Mejor arista por par, peso ≥ 0,50 y vecino activo.
  - Orden: prioridad de tipo ascendente, luego peso descendente.
  - `manual`/`manual_v7` siempre arriba, fuera del modelo; en el laboratorio no hay, pero la regla se implementa.
  - **Tope de 2 `sinonimo_explicito` y corte en 5 vecinos.**
- **Candidatos que puede reordenar la neurona:** los primeros **K_c = 100** de la lista del piso de A (ajuste 1).
  Es un tope fijo, así que el costo sigue siendo constante (C3.4), y cubre más que el p90 de la DB viva.
  Se informa qué fracción de las listas lo supera.
  Después de reordenar se aplican los mismos topes: 2 `sinonimo_explicito` y 5 vecinos.
- **Métrica primaria:** MRR@5 por nodo A. Es 1/posición del primer vecino del mismo documento en los 5 mostrados, o 0
  si no aparece ninguno. Los empates se resuelven por el orden del piso (determinista, como en producción).
- **Nodos evaluables:** al menos un positivo y un negativo entre sus candidatos.
- **Secundarias:** Recall@5 y nDCG@5.
- **Potencia:** como siempre, «no medible» si hay menos de 30 nodos o menos de 10 documentos.

## 7. Criterios por aguja (antes de modelar)

| id | criterio | umbral |
|---|---|---|
| C3.1 | invariancia | 100 %, con el arnés de la capa L (D, D∪I0, D∪I1) |
| C3.2 | bucle | 100 %: valores idénticos con sinapsis falsas, dimensiones emergentes falsas y CSV `asociaciones` falso |
| C3.3 | sin idioma | **puerta de entrada (ajuste 3):** IC95 inferior del AUC > 0,50 en los 4 idiomas (bootstrap por documento, 1000 remuestreos, semilla 2711), en los pares de V con `rareza_E`. Se informa aparte cuáles superan AUC ≥ 0,60, y la diferencia máx − mín |
| C3.4 | costo fijo | tiempo por par constante entre \|D\| = 800 y 2400 (± 20 %) |
| C3.7 | hubs | \|ρ(aguja, grado de A)\| ≤ 0,30 en cada idioma |
| C3.8 | vacua | constante en un idioma → «no medible» |

- Solo entran al modelo las agujas que cumplen **todos** los criterios.
- Las demás se informan, pero no se usan.

## 8. Acople: lineal frente a MLP, sin el muro

- **Entradas por par (A, b):**
  - one-hot del tipo automático de la arista (cada tipo automático del `CASE` de `synapses.py`, salvo `manual`/`manual_v7`);
  - `peso` de la arista;
  - las agujas que pasaron el §7.
  - **No hay columna de idioma ni `p = −100·prioridad`.**
  - Estandarización con medias y desviaciones de la partición de entrenamiento, que quedan congeladas con los pesos.
- **Un único vector de pesos universal** para los 4 idiomas: `core/` no tiene columna de idioma.
  - Cada idioma pesa lo mismo en el entrenamiento: cada nodo pesa 1/(nodos de su idioma).
- **Modelos (numpy), ambos listwise por nodo:** softmax sobre los candidatos de A, con objetivo uniforme sobre los
  positivos (ListNet).
  - **Optimizador (ajuste 4):** Adam (β = 0,9/0,999), lr = 0,03 y L2 = 10⁻³, como `neurona.py`. 300 pasos de
    gradiente completo.
  - **Lineal:** puntaje = w·φ, con w = 0 al nacer.
  - **MLP:** 1 capa oculta de **6** tanh, salida lineal. Al nacer, W ~ N(0; 0,1), b = 0 y **v = 0**, como `_nuevo`
    de `neurona.py`: todos los puntajes valen 0 y el orden es el del piso.
  - **Semillas:** {2711, 2712, 2713}, elegidas solo dentro de entrenamiento (siguiente punto).
- **Margen ε (primero no dañar; ajuste 4):** bono posicional transitivo, como `_prior` de `neurona.py`.
  - Puntaje final del candidato en el puesto i del piso (0 = primero, k candidatos): s_i + ε·σ·(k − i).
  - Orden estable, con el piso como desempate. Para subir un puesto hay que ganar por ε·σ; el orden es total y
    transitivo.
  - σ = desviación típica de los puntajes del modelo en los candidatos de entrenamiento.
  - ε ∈ {0; 0,05; 0,1; 0,2; 0,5; 1,0}.
  - (semilla, ε) se elige por validación cruzada interna de 5 pliegues por documento **dentro** de la partición de
    entrenamiento, maximizando MRR@5. Después se reentrena con toda la partición y esa semilla. Nunca se mira la
    partición de evaluación.
- **Evaluación cara a cara, E ↔ V:** ajuste en E y evaluación en V, y al revés. Se juntan los nodos de las dos
  direcciones, con IC95 por bootstrap de documentos, en cada idioma.
- **Regla «neurona solo donde no llegue un algoritmo»:** el MLP solo se adopta si Δ MRR@5 (MLP − lineal) tiene IC95
  inferior > 0 con los 4 idiomas juntos (bootstrap estratificado por idioma) **y** estimación ≥ 0 en cada idioma.
  Si no, se queda el lineal.

## 9. Criterio del Ciclo 3 sobre E ↔ V, y regla de parada

- **Pasa** si el modelo elegido supera al piso real en MRR@5 con IC95 inferior > 0 **en cada uno de los 4
  idiomas**, con potencia.
- **Informativo:** ablación de cada aguja (modelo sin esa aguja), Recall@5, nDCG@5 y la tabla por tipo de arista del
  vecino verdadero.
- **Regla de parada:** si no pasa en algún idioma, **no** se preparan paquetes para G_nueva. Se publica todo y se
  vuelve a Dennys.

## 10. G_nueva: la prueba final (solo si pasa el §9 y con OK de Dennys)

### 10.1 Fuentes, con recuentos medidos [V] usando las reglas de `corpus_v.py` (MIN, MAX, POR_DOC = 8)

| idioma | qué queda de la fuente actual | propuesta para G_nueva | licencia |
|---|---|---|---|
| es | AnCora: 1261 documentos sin usar → **5419** recuerdos posibles | AnCora sin usar (mismo commit `3ea1f74`) | CC BY 4.0 |
| ja | Aozora (las mismas 3 tarjetas): 631 documentos sin usar → **4428** | Aozora sin usar (mismo commit `0984f7dc`) | dominio público |
| en | EWT: 406 documentos sin usar → **0** recuerdos (mediana de 132 caracteres por documento; los 1697 de la nota de L40 salían de documentos ya usados) | **Ensayos de G. K. Chesterton** (†1936) de Project Gutenberg, espejados en GitHub por GITenberg; ver abajo | dominio público |
| zh | Lu Xun (Ac-heron): 42 documentos sin usar → **252** | Lu Xun: los 42 de Ac-heron **más** las colecciones que Ac-heron no tiene, de `BushJiang/LuXunWorks` | dominio público (Lu Xun †1936); repositorio MIT |

**en: cinco colecciones de ensayos de Chesterton** (cada ensayo es un documento):

| repositorio | commit |
|---|---|
| `GITenberg/Tremendous-Trifles_8092` | `9fab6ac` |
| `GITenberg/All-Things-Considered_11505` | `49e0084` |
| `GITenberg/Alarms-and-Discursions_9656` | `479ec52` |
| `GITenberg/A-Miscellany-of-Men_2015` | `26bb94a` |
| `GITenberg/The-Uses-of-Diversity-A-book-of-essays_60057` | `2dce811` |

- Se quitan la cabecera y el pie de Project Gutenberg.
- Sin la marca Gutenberg, el texto queda en dominio público.
- Hay unos 170 ensayos (estimado; se cuenta al construir).

**zh: colecciones de `BushJiang/LuXunWorks` (commit `e5670a2`) que Ac-heron no tiene.**
- Libros: 伪自由书, 准风月谈, 花边文学, 南腔北调集, 且介亭杂文, 且介亭杂文二集, 且介亭杂文末编.
- [V] Son ensayos (杂文) del mismo autor y género, **414 con ≥ 200 hanzi**.
- Viene en frases con libro y título: el ensayo se reconstruye uniendo sus frases en orden.
- No se usa ningún libro que Ac-heron también tenga. Al cotejar frases normalizadas salieron 7 coincidencias dudosas
  en 坟 y 三闲集, debidas a diferencias de texto.

**Por qué estas y no otras [V]:**
- UD_English-GUM, GENTLE, LinES y ParTUT son CC BY-NC-SA (no comerciales).
- ESLSpok (habla de aprendices), CTeTex (textos técnicos), UD_Chinese-HK y CFL (aprendices) tienen documentos
  cortos o de otro registro.
- UD_Chinese-Beginner y PatentChar son NC. UD PUD sigue fuera.

**Riesgo declarado de antemano (en) [D]:** G_nueva de en es de otro género (ensayo literario de 1908–1920) que E
(textos web de EWT). Si en falla en G_nueva pero pasó en E ↔ V, la lectura fijada ahora es «no generaliza a otro
género del mismo idioma», no un error de código. zh, es y ja siguen en la misma distribución.

### 10.2 Construcción y control de G_nueva

- **Tamaño:** **350 recuerdos por idioma** (extremo alto del rango acordado de 300–350).
  - Mismas reglas de recuerdo que `corpus_v.py` (MIN, MAX, POR_DOC = 8) y documentos barajados con la semilla.
  - [D] Se esperan unos 40–55 nodos evaluables, como en la Guardia vieja. Por encima del mínimo de potencia, pero con
    IC anchos.
- **Controles antes de exportar:**
  - solapamiento 0 con E ∪ V ∪ G vieja (frases normalizadas de ≥ 12 caracteres);
  - licencias en `paquete_ciego/LICENCIAS`;
  - manifiesto con huellas.
- **Escritor ciego:** solo entonces se exportan los paquetes, y la sesión aislada escribe las declaraciones de
  G_nueva. Se pasan `validar` y el control de plantillas igual que antes.
- **Prueba final:**
  - base por idioma con E ∪ V ∪ G_nueva (motor real, mismo reloj y sueños);
  - modelo, ε y estandarización ajustados con E ∪ V, congelados en un commit anterior a construir la base;
  - rareza: `rareza_EV.json` (fijado ahora, ajuste 2);
  - controles en seco como en la prueba sellada del Paso 3 (V como Guardia reproduce E→V).
- **Criterio:** Δ MRR@5 (modelo − piso real) con IC95 inferior > 0 en cada idioma y potencia. **Un solo intento.**
  Se publica todo, pase o no.

## 11. Orden de trabajo y tiempos estimados [D]

| paso | qué | tiempo |
|---|---|---|
| 1 | `unidades3.py` + tests de alineación con H1 | < 1 h |
| 2 | `rareza_E.json` congelada + commit | < 30 min |
| 3 | 8 agujas + C3.1/C3.2/C3.4 en el arnés de la capa L | ~1–2 h |
| 4 | bases E∪V reconstruidas (huellas = publicadas) + C3.3/C3.7/C3.8 en V | ~1,5 h (dos procesos) |
| 5 | piso real, lineal y MLP, E ↔ V, decisión | ~1 h |
| 6 | reporte y, si pasa, propuesta de exportación de G_nueva | — |

## 12. Lo que pide decisión de Dennys antes de empezar

**Resuelto el 1-12:**
- protocolo aprobado con los ajustes del §0;
- fuentes de G_nueva y tamaño de 350 aprobados;
- ticket #7 aprobado.

**Pendiente:** presentar el reporte de E ↔ V (paso 6) antes de exportar G_nueva.
