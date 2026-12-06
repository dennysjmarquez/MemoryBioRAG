# Paso 4, Fase 4A: protocolo de la neurona sináptica con el molde completo

**Fecha:** tras el cierre auditado del Ciclo 3/3b (`65c649e`). **Versión: v1.3** (v1.1 = enmiendas del auditor sobre
`40d6551`, aplicadas antes de tocar ningún dato; v1.2 = corrección del generador de pistas tras la Fase 4A.1 de
`e603923`, aplicada antes de repetir el examen; v1.3 = tres precisiones matemáticas del auditor en §§7–12, aplicadas
antes de escribir el código de entrenamiento). **Estado:** Fase 4A.1 **aprobada y sellada** (`849ac1b` + `94792e4`:
exámenes `examen_j1_{es,en,zh,ja}.json.gz`, mundos `W`/`D` y C3.1/C3.2 = 100 %, congelados definitivamente). Luz
verde **escalonada hasta cerrar la Fase 4A.3** (selección en Validación). La Fase 4A.4 (veredicto: Guardia J1, J2 y
A7) **no se ejecuta** sin una luz verde aparte.

> **Cambios v1.3 (auditor, tras sellar la 4A.1 y antes de escribir el código de 4A.2).** No cambia ningún umbral de
> A1–A3, A5, A6, A8 ni A9, ni el examen J1, ni los mundos, ni el modelo, ni las constantes del molde.
> 1. **§7.3 y §8, sin currículo artificial y sin rondas vacías (fiel a `neurona.py`).**
>    - Se **elimina el currículo** de las rondas 1–20. Desde la primera ronda que entrena se usan **todas las
>      preguntas de Estudio en memoria**, igual que `core/memory/neurona.py` L867 (`P = _plano(est.estudio)`).
>    - Motivo: con ~36 rondas tras `min_estudio = 150` en es, ocultar `d = 2, 3` (el 100 % de `rescate`) durante 20
>      rondas, mientras `_calibrar` y la regla de muerte ya juzgan `*|rescate` y `sin_mejora` avanza hacia
>      `PACIENCIA = 12`, dormiría a la neurona antes de ver `rescate`.
>    - En §8 llegan **solo los B activos de `W`**, en el orden `sha256("p4orden|idioma|B")`, de 8 en 8.
>    - `_evaluar_y_decidir` se ejecuta **solo** si en la ronda entró al menos 1 pregunta nueva en Estudio o en
>      Guardia J1. Así no se gasta `PACIENCIA` en rondas vacías.
> 2. **§12 A4, alineado exactamente con §8.5 (a) + (c).** A4 dice ahora lo que `_calibrar` garantiza por
>    construcción: 0 pérdidas puntuales de R@1 y de pertenencia al top-5 en la Guardia J1 frente al ancla (§8.5a), y
>    servido ≥ ancla por categoría en (Σ R@1, Σ RR@5, Σ R@5) sobre Estudio ∪ Guardia J1 (§8.5c).
> 3. **§10.3 y §12 A7, I-apr aislada sobre `L_A(D)` y puerta de no degradación.**
>    - `M_D = (campeón_D, ε_D)` se entrena sobre el examen J1 v1.2 generado en `D.db`, y `M_W = (campeón_W, ε_W)`
>      sobre `W.db`. **Los dos se evalúan sobre las mismas listas `L_A(D)` de `D.db`** (≥ 2 candidatos). Así I-apr
>      no se confunde con cambios de `sinapsis.py` + H2 ni con vecinos de I que ocupan huecos del top-5 en `W.db`.
>      Si ninguno asciende, la coincidencia es 100 % exacta por construcción.
>    - Como `W` es un 25 % más grande que `D`, mejorar MRR@5 en `W` obliga, por pura aritmética, a reordenar más del
>      2 % de las listas si `M_D` y `M_W` acaban en distinta etapa de promoción o con distinto ε. Por eso el % de
>      top-5 idéntico, el % de top-1 idéntico y la correlación de Spearman de los puntajes en `L_A(D)` pasan a ser
>      **diagnósticos de estabilidad** (sin puerta).
>    - **La puerta A7, fijada antes de entrenar, es no degradación sobre `D` al llegar `I`:** en `J2(D)`, Δ MRR@5
>      (M_W − ancla) con media ≥ 0 e IC95 inferior > −0,02, y Δ MRR@5 (M_W − M_D) con IC95 inferior > −0,02, en
>      cada idioma.
> 4. **Precisiones de implementación** (fijadas aquí, antes de escribir el código, para que nada se decida al
>    programar; ninguna cambia un umbral): orden de las ≤ 7 preguntas por B y semilla de `_meter` (§8); flujo fijo en
>    el techo (§8); gradiente de L2 igual que `_paso` (§7.1); detalles de la ES (§7.2); nacimiento y reinicios con
>    semilla (§6.1, §8); agregación de semillas e idiomas en la selección (§9); conjuntos exactos de A1, A4, A5 y J2
>    (§4, §12); candados de intento único (§13).

> **Cambios v1.2 (auditor, tras `e603923` y antes de repetir el examen J1).** Solo cambia el generador de pistas
> (§3.1, §3.2 y E5 del §11). **No cambia** ningún umbral de E1–E6, ni `DF_MAX = 10`, ni U3, ni la búsqueda ciega, ni
> la máscara, ni las particiones, ni los mundos `W`/`D`, ni la Guardia (que sigue sin abrirse: solo conteos de E1).
> 1. **§3.1, filtrar antes de muestrear.** En v1.1 se muestreaba `nivel ∈ {3, 2, 1}` sobre todas las unidades U3 de B
>    y después se exigía `df ≤ 10` a cada una. Con una fracción `p` de unidades específicas, una pista de nivel 3
>    sobrevive con probabilidad ≈ `p³`: el filtro lineal se volvía cúbico. Como U3 no usa listas de palabras, en los
>    idiomas alfabéticos `p` es baja y el nivel 3 casi desaparecía. [V, recontado sobre `W` sin búsqueda ni verdad]:
>    pistas de nivel 3 en v1.1, es 324 y en 126, frente a zh 1105 y ja 1046. En v1.2 se forma primero la lista de
>    unidades específicas (`df ≤ 10`) y se muestrea sobre ella: misma exigencia por unidad, sin la penalización cúbica.
>    Recuento [V] con S = 3 y todos los B: es 15 385, en 14 447, zh 15 619 y ja 15 533 pistas; 100 % de los recuerdos
>    con pistas (el auditor estimó ~15 200–16 100; en queda algo por debajo de ese rango).
> 2. **§3.1, seis noches:** `s ∈ {1, …, 6}` (6 de las 36 noches que ya consolidó `W`), para absorber la varianza de
>    la partición por documento (`% 5`) en Validación y Guardia.
> 3. **§3.1 y §3.2, solo B activos (equivalencia exacta):** `_SQL_CANAL2` exige `l.estado = 'activo'` a todo vecino
>    v ∈ L_A, así que un B no activo no puede estar en ninguna L_A y genera exactamente 0 preguntas `q = (A, B)`. Se
>    generan y buscan pistas solo para los B activos. El examen resultante es idéntico al de generar para todos y
>    descartar después; solo ahorra búsquedas. El df se sigue contando sobre todo `W` (activos y dormidos).
> 4. **§11 E5:** el segundo repaso usa los 150 primeros B **activos** en orden de concepto.
>
> Los resultados de v1.1 (`e603923`) quedan en la historia de git y en `RESULTADOS_FASE_4A1.md` §7.

> **Enmiendas v1.1 (auditor, antes de medir).** Todas se aplicaron en el texto, en su sección:
> 1. **§5, sesgo de cruce:** las preguntas con h(A) ≠ h(B) solo se descartan en Estudio. Validación y Guardia
>    conservan todo A y L_A completa.
> 2. **§8.5, `_calibrar` igual que `neurona.py`** (L741, L748 y L881):
>    - 0 pérdidas puntuales en Guardia y < 5 % pérdidas/ganancias, frente al **ancla**;
>    - frente al campeón: `g_ref`, `t_ref + 1` y `_cumple_campeon` con tol = 1.
> 3. **§7.2, regla de muerte de la ES:** por categoría frente al **ancla**, no frente al piso a mano.
> 4. **§3.1 y §3.4, tokenizador único U3** para las pistas, el filtro DF y el enmascarado.
> 5. **§11 E1:** volumen coherente con `neurona._cfg()`.
>
> **Decisiones del §14:** 1–5 y 7 aprobadas; la 6 (grupo externo) se decide tras ver 4A.
**Alcance:** laboratorio en `paso4_neurona/`, en RAM y en copias.

**No se toca:**
- `core/` ni `tests/`;
- `core/memory/neurona.py` (solo se lee como molde);
- `paso3_agujas/` (sellado: solo se importa y se lee, nunca se escribe);
- la DB viva, los snapshots ni la QA oficial.

**Base del plan:** `PLAN_NEURONA_SINAPTICA_ESTRELLA.md` §8, §9.1, §9.2 y §9.4 (Paso 4: I-func al 100 %; primero pesos
congelados; la adaptación local, solo como retador contra la guardia sellada del 20 % y con una tolerancia de I-apr
fijada antes).

Etiquetas: **[V]** verificado leyendo código o midiendo; **[D]** deducido o propuesto. Todos los umbrales de este
documento se fijan **antes** de construir el examen y no cambian después de ver datos.

---

## 0. Lo heredado y sellado (no cambia en todo el Paso 4)

| pieza | origen | huella SHA-256 |
|---|---|---|
| ancla lineal `w`, `mu`, `sd`, `σ = 2,1731`, `eps = 0` (17 columnas: 9 one-hot de tipo, `peso` y 7 agujas) | `pesos_congelados_ciclo3.json`, commit `0356cb4` | `92a5caf9b4f35bd2…` |
| rareza congelada `r0` | `rareza_EV.json` | `d903258848822eb1…` |
| agujas (`Rasgos.agujas`), réplica exacta del canal 2 (`candidatos_sql`), topes (`mostrados`), `K_c = 100` | `ciclo3.py` | `c8346fd20bf5305e…` |
| unidades U3 alineadas con `core/cjk_unidades` | `unidades3.py` | `a448dc98dbffe855…` |
| molde: `_calibrar`, `_evaluar_y_decidir`, `_meter`, `_paso`, `_es_guardia`, constantes de `_cfg()` | `core/memory/neurona.py` (solo lectura) | se registra en el commit de congelado (§13) |

**Resultado del Ciclo 3 (`65c649e`, auditado):** el ancla gana al piso a mano en los 4 idiomas, con Δ MRR@5 de
+0,20 a +0,52 y el IC95 inferior > 0. **El ancla es el punto de partida probado: la neurona nace sabiendo.**

## 1. La pregunta y los dos resultados legítimos

**Pregunta:** sobre el ancla universal congelada, ¿una corrección residual aprendida **en local**, solo con el examen
propio y sin etiquetas humanas, mejora el orden del canal 2 sin memorizar, sin dañar a nadie y con invariancia
funcional total? Si mejora, ¿con qué arquitectura (`H`) y con qué entrenador (gradiente o neuroevolución)?

**Resultados posibles, fijados antes:**
- **(R1) El retador aporta:** pasa todos los criterios del §12. La neurona sináptica queda como ancla + retador local
  con la configuración elegida en Validación.
- **(R2) El retador no aporta** (no asciende, o no pasa algún criterio): la neurona queda como **ancla congelada sola**.
  También es un resultado válido y seguro: el ancla ya gana al piso.

En ningún caso se reentrena el ancla, se toca el Ciclo 3 o se cambia un umbral.

## 2. Mundos (datos)

### 2.1 Mundo de trabajo `W` (uno por idioma)

Son las bases finales del Ciclo 3, reconstruidas de forma determinista con el motor real (mismo código, mismo
reloj, mismos sueños):

| idioma | contenido | recuerdos [V] |
|---|---|---|
| es | E ∪ V ∪ G_nueva | 1751 |
| en | E ∪ V ∪ G_nueva | 1661 |
| ja | E ∪ V ∪ G_nueva | 1744 |
| zh | E ∪ V ∪ G_zh2 | 1744 |

- **Las huellas tienen que coincidir** con `huellas` de `paso3_agujas/ciclo_3/resultados/final_g_nueva_<l>.json`
  (es, en, ja) y de `final_g_zh2_zh.json` (zh). Si no coinciden: alto, no se sigue.
- Las bases se construyen con un script **propio del Paso 4**, que importa las funciones del Ciclo 3 sin modificarlas
  y escribe solo en `/tmp/paso4/`.
- **Declaraciones:** las ciegas ya existentes de cada recuerdo (Paso 3, G_nueva y G_zh2). No se escribe ninguna nueva.

### 2.2 Mundo `D` para la invariancia de aprendizaje (§10.3)

Son las **bases de control** del Ciclo 3 (solo E ∪ V), con huellas iguales a `huellas_bases_control`. Así, el par
(`D` = E ∪ V, `D ∪ I` = `W`) es un «antes y después» real: I son los documentos de G, que llegan después.

### 2.3 Solapamiento que se declara (no es fuga de etiquetas, pero se mide aparte) [V]

`mu`, `sd`, `w` y `r0` del ancla se calcularon en el Ciclo 3 sobre E ∪ V, y E ∪ V forma parte de `W`. Por tanto:
- **el Paso 4 no ajusta nada** sobre ningún recuerdo, y menos sobre la Guardia (§5): esas constantes son las del
  ancla, ya selladas;
- el juez de laboratorio J2 (§4) se informa **por separado** para los documentos de G (G_nueva, G_zh2), que el ancla
  nunca vio. En E ∪ V el ancla juega «en casa», lo que hace **más difícil** que el retador demuestre que no daña:
  el sesgo es conservador.

### 2.4 Grupo externo nunca visto (Fase 4B, fuera de esta fase)

§9.2.1 del plan. Es una prueba sellada final sobre cuerpos nuevos, que se lee una sola vez. En es, en y ja **no hay
todavía fuente verificada** (EWT y los repositorios usados están agotados). En zh quedan unos 233 documentos de
Ac-heron y LuXunWorks sin usar en ningún corpus [V, según el manifiesto de G_zh2: 317 candidatos, 81 usados y 3
excluidos]. **La
fuente se decide aparte (§14.6)**, con licencias y recuentos verificados antes de fijarla.

## 3. Examen propio sin etiquetas humanas (juez J1: entrena, decide y juzga)

Es el mismo examen que la neurona tendrá en el motor (plan §3): **la respuesta correcta sale gratis**, porque la
pregunta la hace el propio recuerdo. No lee `manual`, `desvincular`, telemetría (accesos, log, `ultimo_uso`), el
documento de origen ni ninguna verdad del corpus.

### 3.1 Pistas de B

Para cada recuerdo B **activo** de `W` (cambio 3 de v1.2; ver §3.2) se generan las pistas así (v1.2, cambios 1 y 2):
- `df(u)` = número de recuerdos de **todo** `W` (activos y dormidos) cuyas `U3.unidades(concepto + contenido)`
  contienen u;
- `especificas(B)` = las unidades **U3** del contenido de B (`unidades3.unidades_lista`, el mismo tokenizador de las
  agujas y de la máscara; **enmienda 4**), sin repetir y en orden de aparición, **quedándose solo con las que cumplen
  `df(u) ≤ DF_MAX = 10`** (filtro sin listas de palabras, sin cambios en el umbral);
- sueños `s ∈ {1, 2, 3, 4, 5, 6}` y niveles `n ∈ {3, 2, 1}` (número de unidades de la pista), cuando
  `|especificas(B)| ≥ n`;
- muestra determinista sobre `especificas(B)` con `random.Random(sha256("B|s|n"))`, índices ordenados, unidades
  unidas por un espacio; una pista repetida de B se cuenta una vez (como en el Paso 2b);
- nunca el nombre de B.

Así, cada unidad de cada pista cumple exactamente la misma exigencia `df ≤ 10` que en v1.1, pero el nivel 3 ya no
sobrevive con probabilidad ≈ p³ (cambio 1).

El df del filtro se calcula sobre el texto de todo `W`, como lo haría el motor sobre su propia base. Solo decide
qué pistas se conservan y no transporta ninguna etiqueta.

### 3.2 Búsqueda ciega

Se busca en la **copia limpia A4**: sin `sinapsis`, sin `sinapsis_latentes`, con `asociaciones = ''` y sin dimensiones
`auto_generada = 1`.

`buscar_por_frase(pista, limite=6, profundidad="profundo", usar_inferencia=False, context_window=0,
ignore_peso_sinaptico=True)`, con `ENTORNO_LIMPIO` (exp. 18). La base original se abre en solo lectura y su SHA-256
tiene que ser el mismo antes y después.

**Solo B activos (v1.2, cambio 3), equivalencia exacta:** la consulta del canal 2 (`_SQL_CANAL2`, réplica de
`obtener_asociaciones_enriquecidas`) exige `l.estado = 'activo'` al vecino. Por tanto, si `estado(B) ≠ 'activo'`,
B ∉ L_A para todo A, y sus pistas generan exactamente 0 preguntas. Buscar solo las pistas de los B activos da el
mismo conjunto de preguntas que buscarlas todas. El estado se lee de `W` (campo del motor, no es una verdad del
corpus).

### 3.3 Preguntas (examen de orden + subconjunto de rescate)

Sea `top(p)` el top-5 ciego de la pista p de B. Para cada A ∈ top(p) con A ≠ B:
- `L_A` es la lista del canal 2 de A en `W` (réplica exacta `candidatos_sql`, primeros `K_c = 100`);
- hay pregunta si B ∈ L_A y `|L_A| ≥ 2`. Si no, no hay nada que ordenar;
- **la pregunta es el par único** `q = (A, B)`: varias pistas que dan el mismo par cuentan una sola vez;
- la pregunta es de **rescate** si B ∉ top(p) para ninguna de las pistas que la generaron (la búsqueda directa no
  encontró a B); si no, es de **orden simple**;
- **dificultad** `d(q)`:

  | d(q) | caso |
  |---|---|
  | 1 | nivel 3 y B ∈ top(p) |
  | 2 | otra pregunta de orden simple |
  | 3 | rescate |

  (Con varias pistas, cuenta la de menor dificultad.)
- **Exclusiones:**
  - preguntas en las que B llega a A por un enlace `manual`/`manual_v7`, porque es una etiqueta humana. En el
    laboratorio no hay ninguno, pero la regla se implementa y se cuenta;
  - los candidatos `manual`/`manual_v7`, que van siempre arriba y fuera del modelo.

### 3.4 Enmascarado de la pista (anti-atajo, obligatorio en J1)

**El atajo [D]:** si la pista p de B encontró a A, A y B comparten por construcción las unidades de p. Las agujas
textuales (C_tfidf, R_max, R_pistas, X_r0, Syn_cruzado, B_r0) verían esa coincidencia y señalarían a B por cómo se
hizo la pregunta, no por la calidad de la sinapsis.

**Regla (con la enmienda 4):** en toda pregunta de J1 se define `M(q) = ⋃_{p ∈ q} U3(p)` (todas las pistas que
generaron q). Para A y para **todos** los candidatos v ∈ L_A, los rasgos salen de `Rasgos.f` con M restado:

| campo | cambio |
|---|---|
| `vec` | se quitan las claves u ∈ M y se recalcula `norma` |
| `todas`, `TS`, `txt_x`, `txt_syn` | − M |
| `kitems`, `sitems`, `bridges` | a cada conjunto de unidades se le resta M; los vacíos se quitan y el peso `rs(u)` de cada ítem se recalcula con sus unidades restantes |

- La fórmula de cada aguja y la `r0` no cambian.
- S_tem_idf y los indicadores de campos vacíos (§6.2) no cambian.
- El enmascarado se aplica por igual al ancla, al retador y al piso, para que la comparación sea justa.

Al servir no hay pista, así que se usan los rasgos sin máscara. Ese desfase lo mide el juez J2 (§4), que usa
siempre los rasgos sin máscara.

**Diagnóstico informativo (sin puerta):** el MRR@5 del ancla en J1 con y sin máscara, en Estudio. Si la máscara
apenas cambia el resultado, el atajo era pequeño.

### 3.5 Métrica J1 (la del molde)

Para una pregunta q y un orden π de L_A:
- `m(π)` = `mostrados(π)`: primero `manual`, como mucho 2 `sinonimo_explicito` y corte en 5;
- `r_q` = puesto de B en `m(π)` (de 1 a 5), o 0 si B no aparece.

**Métricas:** `R@1 = [r_q = 1]`, `RR@5 = 1/r_q` (0 si `r_q = 0`), `R@5 = [r_q ≥ 1]` y `MRR@5` = media de RR@5.

**Categorías del piso por categoría:** `c(q)` = (tipo de la arista A–B en 4 grupos: `sinonimo_explicito`,
`co_ocurrencia`, `pmi_hebbiano` y resto) × (rescate o no), dentro de cada idioma. Son 8 categorías por idioma. Por
categoría se suman, como en `_por_cat`: `(Σ R@1, Σ RR@5, Σ R@5)`.

## 4. Juez de laboratorio J2: verdad de documento (no entrena ni decide; solo da el veredicto)

- Es el juez del Ciclo 3. Nodo A con lista `L_A` completa (primeros K_c), y `y_v = [doc(v) = doc(A)]`.
- Se evalúa con `ciclo3.metricas`. Un nodo es evaluable si tiene al menos un positivo y un negativo.
- **Rasgos sin máscara**, como al servir.
- **J2 nunca entra** en gradientes, poblaciones, calibración, promoción, detector ni selección. Se calcula **una
  sola vez**, al final, sobre los nodos A cuyo documento está en la Guardia (§5), para los brazos que indica el §12.
- **Precisión v1.3:** los nodos de J2 son todos los A de `W` con `h(doc(A)) = 0`, su lista `L_A` completa de la
  réplica del canal 2 (primeros K_c) y evaluables. Bootstrap por documento de A, 2000 remuestreos, semilla 2711.
- Se informa **J2-G** (documentos de G_nueva y G_zh2, que el ancla nunca vio) y **J2-EV** por separado (§2.3).

## 5. Particiones sin fuga: Estudio / Validación / Guardia sellada del 20 %

**Clave por documento de B** (plan §9.2.1: nunca por frase, para que el tema no se filtre):

```
h(B) = int(sha256("p4|" + idioma + "|" + doc(B)).hexdigest(), 16) mod 5
Guardia     ⇔ h(B) = 0       (20 %)
Validación  ⇔ h(B) = 1       (20 %)
Estudio     ⇔ h(B) ∈ {2,3,4} (60 %)
```

- **En el motor** no hay documentos, así que se usa la regla del molde: `sha256(concepto(B))[:8] mod 5 = 0`
  (`_es_guardia`).
- Como **sensibilidad**, informativa y sin puerta, se informa también el resultado con la regla del motor.

**Reglas de cruce (enmienda 1: 0 % de fuga y 0 % de sesgo):**

La pregunta `q = (A, B)` pertenece a la partición de B, `h(B)`.

- **Estudio** (`h(B) ∈ {2,3,4}`):
  - se exige `h(A) ∈ {2,3,4}`;
  - se usa `L_A^E = L_A ∩ Estudio` (candidatos v con `h(v) ∈ {2,3,4}`), filtrada antes del corte K_c = 100, como
    `nodos_lista`;
  - la pregunta se descarta si A no es de Estudio o si `|L_A^E| < 2`; las descartadas se cuentan;
  - **esa misma `L_A^E`** se usa para entrenar (gradiente o fitness de ES) **y** para evaluar Estudio en
    `_evaluar_y_decidir` (detector, `_calibrar` y regla de muerte).

  Así, ni el texto ni los rasgos de un recuerdo de Guardia o Validación entran nunca en un gradiente, ni siquiera
  como negativos.
- **Validación** (`h(B) = 1`) y **Guardia** (`h(B) = 0`): se conserva **todo A**, de cualquier partición, y la
  **L_A completa** (primeros K_c), igual que al servir. No se descarta nada.

**Por qué (auditor):** si se descartara h(A) ≠ h(B) en todas las particiones, los pares del mismo documento
sobrevivirían al 100 % en todas, y los de documentos distintos, al 60 % en Estudio y solo al 20 % en Validación y
Guardia. Sería un sesgo artificial de 3× en la tasa de positivos: distorsiona `brecha − brecha0`, quita potencia y
se aleja del motor real.

**Qué toca cada partición:**

| uso | Estudio | Validación | Guardia (J1) | Guardia (J2) |
|---|---|---|---|---|
| gradiente / fitness de ES | **sí** | no | no | no |
| estandarización / ajuste de cualquier constante | no (todo viene sellado del ancla, §0) | no | no | no |
| selección de H, del entrenador y de la semilla | no | **sí** | no | no |
| calibración de ε, detector, promoción y retiro (el juez del molde) | sí | no | **sí** | no |
| veredicto final (§12) | — | — | sí | **sí** |

**Por qué la Guardia J1 juzga dentro del ciclo:** es lo que hace `neurona.py` (la guardia vota en `_calibrar` y en el
detector). Ese uso **sesga a favor** la cifra de la Guardia J1, porque la promoción exige no perder ahí.

Por eso:
1. la selección se hace en **Validación**, que nunca vota en el ciclo (plan §9.1: «nunca se elige mirando la
   guardia»);
2. el veredicto de no-daño lo da **J2**, que es independiente y nunca vota;
3. la generalización se mide en la Fase 4B (externo).

## 6. Modelo: ancla congelada + retador residual

### 6.1 Puntaje

Para un candidato v de A, sea `x ∈ ℝ^17` su vector de columnas (las del ancla). Se definen:

```
z = (x − mu) / sd                          (mu, sd sellados del ancla; nada se reajusta)
s_A(v) = wᵀ z                              (ancla congelada)
u = [ z ; f ] ∈ ℝ^25                      (f: 8 indicadores de campos vacíos, §6.2, en {0,1}, sin estandarizar)

H = 0 :  s(v) = s_A(v) + Δwᵀ u
H > 0 :  s(v) = s_A(v) + Δwᵀ u + vᵀ tanh(W u + b)        (híbrido)
```

- **H ∈ {0, 6, 12, 24}.**
- **Nacimiento en cero exacto:** `Δw = 0`, `v = 0`, `b = 0` y `W ~ N(0; 0,1)` con semilla. Con `v = 0`, la
  corrección es **exactamente 0** y el retador recién nacido ordena igual que el ancla, bit a bit. Se comprueba con
  un assert.
- **Semilla del nacimiento (v1.3):** `W` sale de `numpy.random.default_rng(sha256("p4nace|idioma|semilla|k"))` con
  `k = 0` al nacer. Cada vuelta al nacimiento por el detector usa `k = reinicios + 1`, como `_Estado._nuevo` en
  `neurona.py`. No depende del entrenador: G_H y E_H nacen iguales con la misma semilla.
- **Por qué híbrido y no `Δw = 0` cuando H > 0:** así H > 0 **contiene** a H = 0, y la comparación mide solo lo que
  añaden las neuronas ocultas. El brazo «solo tanh» queda fuera para no duplicar brazos sin una hipótesis propia.
- Tamaños: n = 25 (H = 0), 187 (H = 6), 349 (H = 12) y 673 (H = 24) parámetros.

### 6.2 Entradas nuevas: 8 indicadores de campos vacíos (para los casos condicionales)

| f | indicador |
|---|---|
| 1 / 2 | A / v sin dimensiones temáticas declaradas (siempre excluyendo `auto_generada = 1`) |
| 3 / 4 | A / v sin `sustantivos_clave` |
| 5 / 6 | A / v sin `bridges` |
| 7 / 8 | A / v sin `syn` |

- Solo leen campos **declarados** de A y de v, así que son locales al par. Sin idioma: son conteos vacíos o no
  vacíos.
- Los de A son constantes dentro de la lista de A. Con H = 0 no mueven el orden (el softmax es invariante). Con
  H > 0 **modulan** el peso de las demás entradas: ese es justamente el caso condicional que se quiere probar
  («faltan dimensiones pero hay señal en B_r0 o X_r0»; tipo × aguja).
- **[V] motivación:** en G_zh2, 282 de las 400 declaraciones no tienen dimensiones; en V zh, ninguna.
- Pasan C3.1 y C3.2 (§10) antes de usarse.

### 6.3 Orden servido y margen «primero no dañar»

Sea `pos_A(v)` el puesto (desde 0) de v en el orden del **ancla** dentro de L_A, y `k = |L_A|`. Con el margen
`ε ∈ ℰ = {0; 0,05; 0,1; 0,2; 0,5; 1,0; 2,0}`:

```
total(v) = s(v) + ε · σ · (k − pos_A(v)),     σ = 2,1731 (sellado)
π = argsort(−total), estable (empates según el orden del ancla, que a su vez desempata por el piso)
servido = mostrados(π)   (manual/manual_v7 arriba y fuera del modelo; ≤ 2 sinonimo_explicito; corte en 5)
```

- Es el `_prior` de `neurona.py` (`margen·(k − puesto)`) y el bono de `ciclo3.ordenar` (`ε·σ·(k − i)`), aplicado al
  orden del **ancla**: el ancla hace aquí de «fórmula». Con un ε grande, el orden servido vuelve al ancla.
- **ε nunca es negativo** (`_margen_valido`).

## 7. Dos entrenadores, el mismo juez (plan §9.1)

### 7.1 Gradiente ListNet (el `_paso` del molde)

**Pérdida por pregunta:** la entropía cruzada top-1 sobre L_A (filtrada según §5):
`ℓ_q = −log softmax(s)_B`. El ancla es una constante, así que solo se aprende el residual.

```
J(θ) = (1/|Q_E|) Σ_q ℓ_q + λ‖θ‖²,   λ = 1e-3,   θ = (Δw, W, b, v)
```

- Adam (β₁ = 0,9; β₂ = 0,999; 1e-8), `lr = 0,03` y **30 pasos por ronda**. Son las constantes de `_cfg()` de
  `neurona.py`, sin buscar hiperparámetros.
- **Precisión v1.3:** el término de L2 entra en el gradiente como `λ·θ`, exactamente como en `_paso`
  (`gk = grads/n + l2·p`). Equivale a `(λ/2)‖θ‖²` en J. Se regularizan todos los parámetros (Δw, W, b y v).
- La softmax usa todos los candidatos de la lista (`L_A^E` en Estudio), como `_plano`.
- **No se añaden** AdamW, coseno ni dropout (opciones del plan §9.2.3): cada uno sería un hiperparámetro más que
  habría que elegir. Quedan para un ciclo propio si R2.

### 7.2 Neuroevolución `(μ, λ)-ES` en numpy puro

- Vector θ con la misma forma y el mismo nacimiento que en §6.1.
- **μ = 5 padres y λ = 20 hijos por generación**, con recombinación intermedia de los μ mejores.
- **Paso global autoadaptado** log-normal: `σ' = σ·exp(τ·N(0,1))`, `τ = 1/√(2n)`, `σ₀ = 0,02`, con σ acotado a
  [1e-4; 0,5].
- **Fitness** sobre las preguntas de Estudio en memoria (§8), con la **métrica discreta real**:

  ```
  F(θ) = MRR@5_J1(θ, ε = 0) − λ‖θ‖²,    λ = 1e-3
  ```

- **Regla de muerte** (§9.1, **enmienda 3**): un hijo que en Estudio (sobre `L_A^E`) quede por debajo del **ancla**
  en alguna categoría y métrica (Σ R@1, Σ RR@5, Σ R@5), igual que en el §8.5(c), tiene F = −∞.
  - No se compara con el piso a mano: si el ancla enmascarada empezara un poco por debajo del piso en alguna
    categoría (§11), toda la primera generación alrededor de θ = 0 tendría F = −∞.
- `(μ,λ)`, de coma: los padres no sobreviven a su generación.
- **30 generaciones por ronda.** La población persiste entre rondas, como el estado de Adam.
- El retador de la ronda es el mejor hijo de la última generación.
- Semilla del ruido: `sha256("p4es|idioma|semilla|ronda")`.
- **Precisiones v1.3:**
  - el estado de la población es (θ̄, σ̄). Cada hijo i hace `σᵢ = σ̄·exp(τ·N(0,1))`, acotado a [1e-4; 0,5], y
    `θᵢ = θ̄ + σᵢ·N(0, I)`;
  - los hijos se ordenan por (vivo, F): todo hijo vivo va delante de todo hijo muerto. Entre los muertos manda la
    misma F sin la muerte, y si hay empate, el índice del hijo. Así la recombinación está definida aunque mueran más
    de 15;
  - la recombinación de los μ mejores da `θ̄ = media(θ)` y `σ̄ = exp(media(log σ))`;
  - la población arranca en (θ al nacer, σ₀). Tras `memoriza` o divergencia, se reinicia en (campeón o nacimiento,
    σ₀);
  - la «explosión» es la de `_sano` en `neurona.py`: algún valor no finito o con |θ| ≥ 1e3.

### 7.3 Igualdad de condiciones

- Mismos datos por ronda, misma memoria, mismo nacimiento, mismo juez (§8) y mismas semillas `{2711, 2712, 2713}`.
- **Presupuesto:**
  - gradiente: 30 pasos (≈ 60 evaluaciones equivalentes hacia delante sobre la memoria de Estudio);
  - ES: 30 × 20 = 600 evaluaciones.
- El costo se iguala por el **techo de tiempo de la ronda**: los dos deben cumplir ≤ 3 s por ronda con la memoria
  llena (1200 + 300 preguntas, K_c = 100). Es el presupuesto de `neurona.py`, y entra en el criterio A8.
- **Sin currículo (v1.3).** Desde la primera ronda que entrena, los dos entrenadores usan **todas las preguntas de
  Estudio en memoria** (todas las dificultades, `rescate` incluido), igual que `neurona.py` L867
  (`P = _plano(est.estudio)`). El currículo de las rondas 1–20 de v1.2 queda eliminado (cambio 1 de v1.3).
- **G0 y las semillas:** con H = 0 el nacimiento no tiene parte aleatoria (Δw = 0) y Adam es determinista. Por eso
  las 3 semillas de G0 dan la misma trayectoria; se corren igual y se informa.

### 7.4 Brazos

| | H = 0 | H = 6 | H = 12 | H = 24 |
|---|---|---|---|---|
| Gradiente | **G0 (por defecto)** | G6 | G12 | G24 |
| (μ,λ)-ES | E0 | E6 | E12 | E24 |

- Son 8 brazos × 3 semillas × 4 idiomas.
- **Cada idioma tiene su propia neurona**, como cada base de usuario en el motor.

## 8. Ciclo de vida: simulación fiel del molde

La simulación reproduce `_practicar` y `_evaluar_y_decidir` de `neurona.py`, cambiando la fórmula por el ancla.

**Flujo de llegada (v1.3):** solo los recuerdos B **activos** de `W` «se consolidan», en el orden
`sha256("p4orden|idioma|B")`. Un B no activo no tiene ninguna pregunta (§3.2), así que solo añadiría rondas vacías. En
cada ronda llegan los **8 siguientes** (`nodos = 8`). Sus preguntas, como mucho 7 por B (`preguntas = 7`), entran en
memoria según su partición:

| memoria | tope | mínimo para decidir |
|---|---|---|
| Estudio | `max_estudio = 1200` | `min_estudio = 150` |
| Guardia J1 | `max_guardia = 300` | `min_guardia = 40` |

- **Inserción `_meter`:** la misma pregunta se reemplaza; **`tope_nodo = 4` por B**; con la memoria llena, el
  reemplazo es al azar con semilla.
- **Añadido por hubs:** también un máximo de 4 preguntas por A en cada memoria. Si se pasa, se reemplaza al azar una
  de las de ese A. Se mira primero el tope por B (el del molde) y después el tope por A.
- Las preguntas de **Validación** no entran en el ciclo. Se guardan aparte, completas, para la selección del §9.
- **Precisiones v1.3:**
  - **las ≤ 7 preguntas de un B** son las primeras en el orden `sha256("p4preg|idioma|B|A")`. Entran «a lo ancho»,
    como en `_practicar`: primero la 1.ª de cada B de la ronda, luego la 2.ª, y así;
  - **semilla de `_meter`:** `random.Random(sha256("p4meter|idioma|ronda"))`. No depende del brazo ni de la
    semilla, así que **la memoria es la misma para todos los brazos y semillas** (§7.3);
  - **flujo fijo en el techo:** en `neurona.py`, una neurona `tranquila` examina la mitad de nodos (`nodos // 2`).
    Aquí el flujo de llegada es el mundo y no el presupuesto de la neurona: siguen llegando 8 B por ronda en todos
    los estados, para que la memoria sea idéntica en todos los brazos;
  - **pregunta nueva** = pregunta de Estudio o Guardia J1 que pasa por `_meter` en la ronda (inserción o
    reemplazo). Cuenta para `nuevas_desde_tranquila`, como `nuevas` en `_practicar`;
  - **ronda vacía:** si en la ronda no entró ninguna pregunta nueva en Estudio ni en Guardia J1, **no se llama a
    `_evaluar_y_decidir`**. No hay recalibración, entrenamiento, detector ni cambio de `sin_mejora`. Se cuenta.

**Cada ronda con al menos 1 pregunta nueva,** con «fórmula» = ancla:

1. **Juntando:** si Estudio < 150 o Guardia < 40, la ronda termina sin decidir.
2. **Recalibración del campeón** (si existe):
   - se busca el menor ε ∈ ℰ que cumpla el **triple piso** (punto 5) contra el ancla, y que el campeón siga
     **ganando** al ancla (total de R@1 ≥ el del ancla + 1);
   - si no existe, el campeón **se retira**: se vuelve al ancla sola, `tranquila = False`, `sin_mejora = 0`.
3. **Techo:** si la neurona está `tranquila` y han entrado menos de `despertar = 150` preguntas nuevas desde entonces,
   la ronda termina (solo vigila). Si ya entraron, despierta.
4. **Estudio y detector:**
   - el retador entrena (§7) **solo con Estudio**: con todas las preguntas de Estudio en memoria (sin currículo,
     v1.3);
   - si diverge (NaN, Inf o explosión), se vuelve al respaldo y se reinicia el optimizador;
   - con ε = 0 se calcula `brecha = R@1_E − R@1_G` del retador y `brecha0 = R@1_E − R@1_G` del **ancla** (la
     «fórmula», como `a_mano` en el molde);
   - **`memoriza = (brecha − brecha0) > 0,05`**. Si memoriza:
     - **no asciende**;
     - **se revierte al campeón** (o al nacimiento en cero si no lo hay);
     - se reinicia Adam, o se reinicia la población de ES alrededor del campeón con σ₀;
     - `reinicios += 1`.
5. **Triple piso** (`_calibrar`, alineado exactamente con `neurona.py` L741, L748 y L881; **enmienda 2**): el menor
   ε ∈ ℰ con el que el retador cumple **todo** lo siguiente sobre Estudio ∪ Guardia J1:
   - **(a) cero pérdidas puntuales en Guardia frente al ancla** (`r_mano`): ningún caso de Guardia que el ancla
     acertaba en R@1 se pierde, y ninguno que tenía en el top-5 sale de él.
     - **No** se exigen pérdidas puntuales 0 frente al campeón. El bono `ε·σ·(k − pos_A)` converge hacia el ancla y
       no hacia el campeón anterior, así que esa exigencia bloquearía los segundos ascensos aunque ε creciera;
   - **(b) razón pérdidas/ganancias < 5 %** en todo el examen, en R@1 y en R@5, frente al ancla;
   - **(c) ninguna caída por categoría:** para cada categoría c y cada métrica (Σ R@1, Σ RR@5, Σ R@5), el retador
     queda ≥ el ancla;
   - **(d) frente al campeón saliente** (`_cumple_campeon`): por categoría y métrica (Σ R@1, Σ RR@5, Σ R@5),
     retador ≥ campeón − `tol_campeon` (= 1 caso);
   - **(e) mínimos** (`g_ref`, `t_ref + 1`): R@1 en Guardia ≥ `g_ref` y R@1 total ≥ `t_ref + 1`, donde `g_ref` y
     `t_ref` son los del campeón con su ε recalibrado (o los del ancla, si no hay campeón). Es decir, tiene que
     **ganar**.

   Si hay ε, el retador **asciende** con ese ε y `sin_mejora = 0`. Si no, `sin_mejora += 1`.
6. **Homeostasis:** con `sin_mejora ≥ PACIENCIA = 12`, el estado pasa a **`tranquila (techo)`** y se cuentan las
   preguntas nuevas a partir de ahí.

**Capas del molde en el laboratorio:**
- **Se implementan:**
  - pesos sanos con vuelta atrás;
  - invariante de reorden (mismos nodos; si no, se sirve el ancla);
  - huella: `sha256` de los pesos del ancla, `rareza_EV`, el código de rasgos y las reglas del canal 2 (si cambia,
    el estado se descarta y se vuelve a nacer en cero);
  - estado estricto;
  - memoria acotada;
  - presupuesto fijo (K_c = 100, 8 nodos, 7 preguntas y 30 pasos o generaciones).
- **Son del motor** y se prueban en la Fase 6: silencio por hilo, candado, cortacircuitos e interruptor
  `BIORAG_NEURONA_SINAPTICA=0`.

**Al terminar el flujo,** lo que se sirve en el idioma es (campeón, ε), o el ancla sola si no hay campeón.

## 9. Selección en Validación (tercer grupo; nunca mirando la Guardia)

Para cada brazo, idioma y semilla, se evalúa lo servido al final sobre **todas** las preguntas de Validación (J1,
con máscara).

**Diferencia frente a G0:** `Δ_X = MRR@5(X) − MRR@5(G0)`, por pregunta, emparejada. El IC95 se obtiene por bootstrap
por documento de B (2000 remuestreos, semilla 2711), juntando los 4 idiomas con un peso por idioma de 1/n_idioma.

**Precisiones v1.3 (agregación fijada antes de correr):**
- por pregunta q y semilla s: `δ_X(q, s) = RR@5(X, s, q) − RR@5(G0, s, q)`, emparejando X y G0 con la misma semilla;
- `Δ_X(q)` = media de `δ_X(q, s)` sobre las 3 semillas;
- **estadístico conjunto** = media, sobre los 4 idiomas, de la media de `Δ_X(q)` en cada idioma (peso 1/n_idioma por
  pregunta y el mismo peso para cada idioma);
- **bootstrap:** en cada remuestreo se sortean con reemplazo los documentos de B dentro de cada idioma, por separado,
  y se recalcula el estadístico conjunto. IC95 por percentiles 2,5 y 97,5;
- **criterio 3:** el mismo estadístico conjunto, calculado con `δ_X(q, s)` de una sola semilla;
- **criterio 4:** número de disparos de `memoriza`, sumando idiomas y semillas;
- **la semilla servida se elige por idioma** (cada idioma tiene su neurona); si hay empate, la menor.

**Un brazo X reemplaza a G0 solo si cumple todo lo siguiente:**
1. el IC95 inferior de Δ_X, con los 4 idiomas juntos, es > 0;
2. Δ_X ≥ 0 en cada idioma;
3. la media de Δ_X es > 0 en **cada una** de las 3 semillas;
4. el detector de memorización no se disparó en X más veces que en G0, sumando idiomas y semillas.

- Si varios brazos lo cumplen, gana el de mayor Δ_X conjunto. En empate dentro de 0,005 gana el más simple: menor H,
  y gradiente antes que ES.
- **Semilla servida:** la del brazo elegido con el MRR@5 de Validación más cercano a la mediana de sus 3 semillas.
  Es una regla fija, para no quedarse con la «mejor» semilla.
- **Respuestas que da el diseño:**
  - **«¿H > 0 aporta sobre H = 0?»:** G6, G12 y G24 frente a G0 (o E6–E24 frente a E0);
  - **«¿ES o gradiente?»:** cada E_H frente a su G_H, con los mismos estadísticos (informativo además de entrar en
    la regla).

## 10. Invariancia y bucle (NORMA MÁXIMA)

### 10.1 I-func = 100 % (C3.1 para el retador)

Con θ y ε fijos, el puntaje de cada par (A, v) de D es idéntico en D y en D ∪ I.
- Se mide con el arnés de la capa L del Ciclo 3 (mundos D, D ∪ I0, D ∪ I1; se importa sin modificar), sobre las 17
  columnas **y los 8 indicadores**, para 3 vectores θ al azar por cada H.
- **Umbral: 100 %** de los pares, con igualdad exacta en float64.

### 10.2 C3.2 = 100 % (sin bucle)

Los valores de las 25 entradas son idénticos con:
- sinapsis falsas;
- dimensiones emergentes falsas (`auto_generada = 1`);
- el CSV `asociaciones` falso.

Además:
- el código del Paso 4 **no escribe nunca** en `sinapsis` ni en ninguna tabla: las bases se abren con `mode=ro` y su
  SHA-256 es el mismo antes y después de cada ronda;
- los indicadores excluyen `auto_generada = 1`.

**Umbral: 100 %.**

### 10.3 I-apr aislada sobre `L_A(D)` y no degradación al llegar I (v1.3, cambio 3)

**Dos modelos, las mismas listas:**
- **`M_W = (campeón_W, ε_W)`:** lo servido al final por el brazo elegido en el §9, con su semilla servida, en el flujo
  de `W` (Fase 4A.3).
- **`M_D = (campeón_D, ε_D)`:** el **mismo brazo y la misma semilla**, sin ninguna selección nueva, corrido con la
  misma simulación del §8 sobre el **examen J1 v1.2 generado en `D.db`**:
  - es el mismo generador congelado (`examen_j1.py`: pistas con df sobre todo `D`, solo B activos, 6 noches,
    búsqueda ciega con el hijo del Paso 2b), sin tocar los exámenes sellados de `W`;
  - las particiones salen de la misma clave `sha256("p4|idioma|doc")`, así que cada documento cae en la misma
    partición en `D` y en `W`;
  - sus volúmenes y puertas se informan sin puerta propia. Si `M_D` no asciende, se sirve el ancla.
- **Evaluación:** los dos se evalúan sobre **las mismas listas `L_A(D)` de `D.db`**: todos los nodos A de `D` con ≥ 2
  candidatos, con la réplica del canal 2 de `D` (K_c = 100) y rasgos sin máscara de `D`. Los vecinos de I y los
  cambios de `sinapsis.py` + H2 entre `D` y `W` no entran en la comparación. Si ninguno de los dos asciende, la
  coincidencia es 100 % exacta por construcción, y se informa así.

**Diagnósticos de estabilidad (sin puerta),** sobre todos los nodos A de `D` con ≥ 2 candidatos:
- % de nodos con el **top-5 servido idéntico** (los mismos candidatos en el mismo orden, tras `mostrados`);
- % de nodos con el **top-1 servido idéntico**;
- **correlación de Spearman** entre los puntajes servidos (`total` del §6.3) de M_W y de M_D sobre `L_A(D)`: media
  por nodo. Los nodos donde un vector es constante se cuentan aparte.

Ya no hay umbral del 98 % (era la decisión §14.7 de v1.1): el % de nodos sin cambio se informa sin umbral. En `W`
hay un 25 % más de recuerdos, así que mejorar MRR@5 en `W` exige reordenar más del 2 % de las listas en cuanto `M_D` y
`M_W` acaban en distinta etapa de promoción o con distinto ε.

**Puerta (A7):** no degradación sobre `D` al llegar `I`, con el juez `J2(D)`:
- **`J2(D)`:** listas `L_A(D)` sin máscara, con `y_v = [doc(v) = doc(A)]` (verdad de documento de `D`), métrica
  `ciclo3.metricas` sobre el orden servido. Solo nodos A cuyo documento está en la **Guardia**
  (`h(doc(A)) = 0`; ningún documento de Guardia entra en un gradiente ni de `M_W` ni de `M_D`, §4) que sean
  evaluables (≥ 1 positivo y ≥ 1 negativo);
- **bootstrap** por documento de A, 2000 remuestreos, semilla 2711;
- **umbrales, en cada idioma:**
  - Δ MRR@5 (M_W − ancla): media ≥ 0 e IC95 inferior > −0,02;
  - Δ MRR@5 (M_W − M_D): IC95 inferior > −0,02;
- **potencia:** ≥ 30 nodos y ≥ 10 documentos en `J2(D)`; si no, «no medible» y A7 no pasa (como A9).

## 11. Puertas del examen (antes de entrenar nada; si alguna falla, alto sin cambiar umbrales)

Se miden en la Fase 4A.1, **solo sobre Estudio y Validación**. La Guardia solo se cuenta: no se mira su contenido.

| id | qué | umbral, en cada idioma |
|---|---|---|
| E1 | volumen (enmienda 5, coherente con `neurona._cfg()`) | **Estudio:** ≥ 150 preguntas (= `min_estudio`), ≥ 60 B distintos, ≥ 40 A distintos y ≥ 20 documentos. **Validación:** ≥ 50 preguntas y ≥ 10 documentos. **Guardia:** ≥ 50 preguntas (> `min_guardia` = 40 y > 30 de potencia) y ≥ 10 documentos, contando solo números, sin leer el contenido |
| E2 | hubs (Estudio) | ningún A con más del 10 % de las preguntas; los 3 A más frecuentes, ≤ 25 % |
| E3 | margen para aprender (Estudio, con máscara) | el ancla pone a B primero en ≤ 80 % de las preguntas |
| E4 | validez del examen (Estudio ∪ Validación; O5 del Paso 2c) | B es del mismo documento que A más a menudo que un vecino cualquiera de L_A: diferencia media con IC95 inferior > 0 (bootstrap por A, 2000 remuestreos, semilla 2026) |
| E5 | limpieza | copia ciega vacía (0 sinapsis, 0 asociaciones, 0 emergentes); SHA-256 de las bases sin cambio; segundo repaso de los 150 primeros B **activos** (orden de concepto) idéntico |
| E6 | particiones | 0 documentos en dos particiones; en **Estudio**: 0 preguntas con A fuera de Estudio y 0 candidatos de `L_A^E` fuera de Estudio. En Validación y Guardia **no** se descarta nada (enmienda 1); se cuenta cuántas preguntas tienen A de otra partición |

**Diagnóstico informativo (sin puerta), Estudio ∪ Validación:** el ancla frente al piso a mano en J1, por categoría.
Es la primera vez que el ancla se examina con J1. Si queda por debajo del piso en alguna categoría, se informa, y el
criterio (c) del §8 hace que el retador no pueda empeorarla más.

E4 es la única vez que se usa la verdad de documento antes del veredicto, solo sobre Estudio y Validación, y solo
para **validar el examen**, no para entrenar.

## 12. Criterios de aceptación (veredicto, se leen una sola vez, en los 4 idiomas a la vez)

Se aplican a lo servido al final con el brazo elegido en el §9, más los de referencia: G0, el ancla y el piso a mano.

| id | criterio | umbral, en cada idioma |
|---|---|---|
| A1 | gana al ancla en la Guardia J1 | Δ MRR@5 (servido − ancla) sobre **todas** las preguntas de Guardia del examen J1, IC95 inferior > 0 (bootstrap por documento de B) |
| A2 | gana al piso a mano en la Guardia J1 y en J2 | Δ MRR@5 (servido − piso), IC95 inferior > 0 en J1 y en J2 |
| A3 | no daña en J2 (verdad de documento, nunca vista) | Δ MRR@5 (servido − ancla) en J2: media ≥ 0 e IC95 inferior > −0,02; además con J2-G sola si tiene ≥ 30 nodos y ≥ 10 documentos (si no, «no medible» para J2-G, y A3 se decide con J2 completa) |
| A4 | lo que `_calibrar` garantiza (v1.3: §8.5 a + c) | **(a)** 0 pérdidas puntuales de R@1 y 0 salidas del top-5 (R@5) en la Guardia J1 frente al ancla; **(c)** servido ≥ ancla por categoría en (Σ R@1, Σ RR@5, Σ R@5) sobre **Estudio ∪ Guardia J1**. Se mide sobre las memorias finales del ciclo, con las que se calibró el ε servido: se cumple por construcción y se verifica. Como información, (a) también sobre todas las preguntas de Guardia del examen |
| A5 | sin memorización | lo servido al final, con ε = 0 sobre las memorias finales: brecha − brecha0 ≤ 0,05; se informan reinicios y reversiones |
| A6 | I-func y C3.2 | 100 % y 100 % (§10.1–10.2) |
| A7 | no degradación sobre `D` al llegar `I` (v1.3, §10.3) | en `J2(D)`: Δ MRR@5 (M_W − ancla) con media ≥ 0 e IC95 inferior > −0,02, y Δ MRR@5 (M_W − M_D) con IC95 inferior > −0,02. Diagnósticos sin puerta: % top-5 idéntico, % top-1 idéntico y Spearman en `L_A(D)` |
| A8 | costo fijo | ≤ 3 s por ronda con la memoria llena; K_c = 100. Como ninguna memoria real llega a 1200 + 300, se mide con una memoria llena sintética (preguntas reales de Estudio y Guardia repetidas hasta 1200 + 300, semilla 2711): una ronda completa de entrenamiento + detector + `_calibrar` del brazo elegido |
| A9 | potencia | ≥ 30 nodos y ≥ 10 documentos en la Guardia J1 y en J2; si no, ese idioma es «no medible» y no pasa |

**Lectura fijada antes:**
- **A1–A9 en verde en los 4 idiomas → R1.** Se adopta ancla + retador (configuración del §9). Va a la Fase 4B
  (externo) antes de pensar en el motor.
- **A2–A9 en verde pero A1 en rojo**, o ningún ascenso → **R2: ancla congelada sola.** El retador no aporta, pero
  el sistema queda probado y seguro.
- **Falla A3, A5, A6 o A7 → R2 obligatoria.** Se informa la causa. No se reintenta con otros umbrales.
- **Puertas E1–E6 en rojo:** el examen no sirve en ese mundo. Alto, diagnóstico y propuesta para un ciclo nuevo.

**Un solo intento** por brazo, semilla e idioma: el script de veredicto se niega a correr si su resultado ya existe,
en disco o en la historia de git.

**Candados (v1.3):** el mismo candado lo tienen el script de brazos (cada `brazo × semilla × idioma`) y el de la
selección en Validación. Un resultado solo se escribe al terminar la corrida. Una corrida cortada antes de escribir
no se ha leído y se puede repetir; se declara.

## 13. Orden de trabajo, candados y tiempos

| fase | qué | commit / candado | tiempo [D] |
|---|---|---|---|
| 4A.0 | **este protocolo** | revisión del auditor | — |
| 4A.1 | mundos `W` y `D` (huellas = las publicadas); pistas, búsqueda ciega y preguntas; rasgos con y sin máscara; puertas E1–E6; C3.1/C3.2 (§10.1–10.2) | commit con el examen congelado (preguntas e ids, sin verdad), los SHA-256 y el informe de puertas | bases: es ~30, en ~30, zh ~10, ja ~10 min (en serie, por la RAM); examen v1.1 medido: 5–10 min por idioma; v1.2: ~8 000–12 000 búsquedas por idioma (~0,2 s cada una) |
| 4A.1b | prueba en seco del ciclo completo con 1 idioma recortado: solo comprueba que corre, sin mirar cifras. En seco, el veredicto usa verdades falsas (documentos y respuestas sorteados), así que no se calcula ninguna métrica real | — | < 30 min |
| 4A.2 | **congelado:** código de la simulación, de los entrenadores, de la selección y del veredicto, con sus SHA-256, **antes** de correr ningún brazo | commit «congelado Paso 4» | — |
| 4A.3 | 8 brazos × 3 semillas × 4 idiomas (96 corridas) sobre los exámenes sellados; selección en Validación (§9). No se abren la Guardia J1 como métrica, J2 ni A7 | commit e informe de 4A.3; reporte al auditor | ~1–3 h [D] |
| 4A.4 | veredicto (§12), **solo con luz verde aparte:** examen J1 en `D`, `M_D`, Guardia J1, J2, J2(D) y A1–A9, una sola vez | commit final y reporte | ~3–4 h (bases `D` y examen en `D`) |
| 4B | grupo externo (§2.4), solo si R1 y con autorización | protocolo aparte | — |

**Restricciones de ejecución:**
- **RAM (4 GB):** no se construyen en paralelo las bases de es y en.
- **Determinismo:** semillas fijas y `PYTHONHASHSEED`. No se exige igualdad bit a bit entre máquinas (≤ 1e-12 en los
  pesos).

## 14. Lo que pido decidir antes de empezar la Fase 4A.1

1. **Mundos:** `W` = bases finales del Ciclo 3 (E ∪ V ∪ G) y `D` = bases de control (E ∪ V) para I-apr (§2). Se
   declara el solapamiento con las constantes del ancla (§2.3).
2. **Particiones** por documento de B en el laboratorio (`"p4|idioma|doc"`), con la regla del motor por concepto
   como sensibilidad (§5).
3. **Enmascarado de la pista** en J1 (§3.4), obligatorio.
4. **8 indicadores de campos vacíos** como entradas nuevas del retador (§6.2), sujetos a C3.1 y C3.2.
5. **Constantes del molde sin búsqueda de hiperparámetros:** lr 0,03, L2 1e-3, 30 pasos, PACIENCIA 12, despertar 150,
   `tope_nodo` 4 (más 4 por A), ε ∈ ℰ, μ = 5, λ = 20, σ₀ = 0,02 y 30 generaciones.
6. **Grupo externo (Fase 4B):** autorizar la búsqueda de fuentes nuevas en es, en y ja (licencia y recuentos
   verificados antes de fijarlas). En zh hay unos 233 documentos sin usar.
7. **I-apr ≥ 98 %** como tolerancia explícita del aprendizaje. I-func sigue al 100 %.

Mientras no haya luz verde no se ejecuta nada. Esta fase solo añade este archivo.

**Resolución del auditor (v1.1):**
- **1, 2, 3, 4, 5 y 7: aprobadas** con las enmiendas 1–5: I-func = 100 %, C3.2 = 100 %, I-apr ≥ 98 % y los 8
  indicadores incluidos.
- **7, sustituida en v1.3:** el umbral I-apr ≥ 98 % se sustituye por la puerta de no degradación `J2(D)` (§10.3,
  A7). El % de nodos sin cambio queda como diagnóstico.
- **6: se decide después de 4A.** Solo hace falta si sale R1; con R2, el ancla sola ya pasó su prueba externa en
  G_nueva y G_zh2.
- **Luz verde solo para la Fase 4A.1:**
  - mundos `W` y `D` con huellas exactas;
  - C3.1 y C3.2 sobre las 25 entradas;
  - examen congelado;
  - puertas E1–E6 y diagnósticos de Estudio ∪ Validación;
  - **sin entrenar ningún brazo**.

---

## Apéndice: constantes fijadas

| constante | valor | origen |
|---|---|---|
| K_c | 100 | Ciclo 3 |
| pistas: DF_MAX / sueños / niveles | 10 (filtro antes de muestrear) / 1–6 / 3, 2, 1; solo B activos | Paso 2b; v1.2 |
| top / tope de `sinonimo_explicito` | 5 / 2 | réplica del canal 2 |
| σ del ancla | 2,173117120220151 | `0356cb4` |
| ℰ | {0; 0,05; 0,1; 0,2; 0,5; 1,0; 2,0} | Ciclo 3 (+ 2,0) |
| H | {0, 6, 12, 24} | pedido del usuario |
| lr, L2, pasos por ronda | 0,03; 1e-3; 30 | `neurona._cfg` |
| nodos y preguntas por ronda | 8 y 7 | `neurona._cfg` |
| max/min de Estudio | 1200 / 150 | `neurona._cfg` |
| max/min de Guardia | 300 / 40 | `neurona._cfg` |
| `tope_nodo` | 4 por B (+ 4 por A) | `neurona._cfg` (+ hubs) |
| PACIENCIA / despertar | 12 / 150 | `neurona._cfg` |
| `tol_campeon` | 1 caso | `neurona._cfg` |
| umbral del detector | brecha − brecha0 > 0,05 | `neurona._evaluar_y_decidir` |
| pérdidas/ganancias | < 5 % (R@1 y R@5) | `neurona._calibrar` |
| ES | μ = 5, λ = 20, σ₀ = 0,02, τ = 1/√(2n), 30 generaciones | este protocolo |
| semillas | 2711, 2712, 2713 | Ciclo 3 |
| bootstrap | 2000 remuestreos; semilla 2711 (2026 en E4) | Ciclo 3 / Paso 2c |
| particiones | `sha256("p4\|idioma\|doc") mod 5`: 0 Guardia, 1 Validación, 2–4 Estudio | este protocolo |
| presupuesto por ronda | 3 s | `neurona._cfg` |
| currículo | ninguno: todas las preguntas de Estudio en memoria | v1.3 (`neurona.py` L867) |
| llegada | solo B activos, `sha256("p4orden\|idioma\|B")`, 8 por ronda; ≤ 7 preguntas por B en orden `sha256("p4preg\|idioma\|B\|A")` | v1.3 |
| semillas auxiliares | `_meter`: `sha256("p4meter\|idioma\|ronda")`; nacimiento: `sha256("p4nace\|idioma\|semilla\|k")` | v1.3 |
| A7 | J2(D): Δ(M_W − ancla) media ≥ 0 e IC95 inf. > −0,02; Δ(M_W − M_D) IC95 inf. > −0,02 | v1.3 |
