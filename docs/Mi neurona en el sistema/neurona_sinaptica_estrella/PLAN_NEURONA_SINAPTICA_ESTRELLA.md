# La segunda neurona estrella: la neurona sináptica (plan guía)

**Fecha:** 2026-11-25. **Estado (06-12-2026): ETAPA CERRADA por decisión de Dennys.** Estrella C3 y Fuerza de vínculo
están en el motor y cubren el objetivo de producción sin arriesgar el Recall. Lo que queda abierto se archiva como
ideas futuras (v37/v38), **sin ciclo activo** (ver §10). *El resto del texto conserva su redacción de trabajo
original.*
**Pedido del usuario:** que la neurona que juzga las sinapsis del grafo sea «estrella de lujo», igual o más
blindada que la de re-ranqueo (`core/memory/neurona.py`), «no de juguete, de verdad», y con una mirada amplia
sobre las agujas, sin encerrarse en una sola idea.

Etiquetas: **[V]** verificado leyendo el código o midiendo; **[D]** deducido, es una interpretación.

---

## 1. Para quien llega sin contexto

- BioRAG guarda recuerdos y los une con **sinapsis**: el grafo. Cuando una búsqueda encuentra un recuerdo, sus
  vecinos sinápticos llegan con él (el «canal 2»). Esos vecinos traen palabras que ayudan a recordar.
- Las sinapsis automáticas aciertan poco: un **11–18 %** en el experimento 16. Se busca una neurona que aprenda a
  distinguir las buenas de las malas.
- La primera neurona del motor (re-ranqueo) es el modelo a seguir. Este documento explica qué la hace fuerte, qué
  de eso se puede trasladar a las sinapsis y en qué orden.

## 2. Qué hace fuerte a la primera neurona [V] (`neurona.py` L1–100, L598–906)

1. **La respuesta correcta le sale gratis.** Cuando un recuerdo se consolida, se hace preguntas a sí mismo
   («tapar y adivinar»). La respuesta correcta es él mismo. No necesita etiquetas humanas, telemetría ni al
   agente.
2. **Piso:** con la corrección en cero, el motor es idéntico al de siempre. Ninguna categoría del examen puede
   quedar por debajo de los pesos a mano, ni en R@1 ni en MRR ni en R@5.
3. **Guardia del 20 %** por hash del nombre: esos recuerdos nunca se estudian y solo sirven para juzgar.
4. **Campeón y retador:** el retador asciende solo si mejora sin empeorar la guardia y sin quitarle al campeón más
   de `tol_campeon` casos en ninguna categoría.
5. **Detector de memorización:** si el estudio mejora y la guardia no (brecha > 5 %), se reinicia y no asciende.
6. **Margen «primero no dañar»:** solo cambia el orden donde está segura. Es el menor margen con el que no pierde
   ningún caso de guardia.
7. **Solo ordena** (Pilar 12): mismos nodos, mismos números.
8. **Capas:** silencio por hilo, candado, cortacircuitos (3 fallos → pausa), pesos sanos con vuelta atrás,
   huella del motor, estado estricto, memoria acotada, tiempo fijo por ciclo y apagado total
   (`BIORAG_NEURONA=0`).

**Lo esencial es el punto 1.** Todo lo demás se apoya en tener una verdad gratuita contra la que medir.

## 3. La idea central para la neurona sináptica [D]

**No preguntarle «¿A y B están relacionados?».** En una base de usuario nadie sabe la respuesta: las decisiones
de Dennys prohíben usar `manual` y `desvincular` como etiquetas, prohíben la telemetría y dicen que la hormiguita
no es verdad.

**Preguntarle lo que sí tiene respuesta gratis: el examen de rescate.**
1. En el sueño, el recuerdo B se hace sus preguntas, como en la neurona 1.
2. La búsqueda **sin sinapsis** (repaso ciego) no encuentra a B, pero encuentra a A.
3. A tiene vecinos sinápticos. La pregunta del examen es **¿en qué puesto queda B entre los vecinos de A?** La
   respuesta correcta es B: se sabe porque la pregunta salió de B.
4. La neurona aprende a **ordenar los vecinos del canal 2** para que el recuerdo buscado quede arriba. Es el
   mismo tipo de examen que el de la neurona 1 (un ranking con respuesta conocida), así que **el molde completo
   se traslada tal cual**: piso, guardia, campeón/retador, margen y capas.
5. Ve **solo rasgos del par (A, vecino)**, nunca de la consulta. Así lo que aprende es un juicio sobre la sinapsis,
   no sobre la búsqueda. Ese mismo puntaje sirve después, en **modo sombra**, como evidencia del sueño para
   consolidar o atenuar sinapsis `a_prueba` (E3).

Por eso **U no debe ser una entrada de la neurona: U es su examen.** En E1, U dio 0,50 porque las pistas eran tan
literales que la búsqueda directa nunca fallaba: no hubo casos de examen.

## 4. Verificación del dictamen del otro asesor

| Afirmación | Veredicto | Evidencia |
|---|---|---|
| «Arena no entrenó ninguna neurona» | **Cierto, y era lo previsto.** E1 solo medía si las señales eran limpias; E3 está bloqueada por decisión aprobada | `PROTOCOLO_V3.md` §3 y §5 |
| U dio 0,50 porque las pistas eran del propio B | **Cierto en el síntoma** [V]: c1 eran 4 unidades seguidas del texto de B y la búsqueda directa encontró a B 129/132 veces en es/en. **Copiar `neurona_examen.py` no sirve:** está atado al español (`STOPWORDS`, `BILINGUAL_DICT` ES→EN, plantillas en español) | `neurona_examen.py` L1–60 |
| No correr E2 sacando U | **De acuerdo, por otra razón:** el E2 del v3 entrena un clasificador con etiquetas del mundo sintético, que no existen en una base de usuario. Hay que rehacerlo con el examen de rescate (v4) | §3 de este documento |
| El motor es ciego a palabras CJK de 2 caracteres | **Cierto** [V], medido en E1 | `RESULTADOS_E1.md` §5.1 |
| «Revisar el desempate de C1.1 para llegar a ≥ 271» | **No.** Ajustar el desempate para pasar el umbral es ajustar al examen. La diferencia viene del BM25, que depende del corpus. La solución de fondo son rasgos del par que no pasen por el buscador (§5) | `RESULTADOS_E1.md` §3 |
| Hub: «A y B comparten `hub_id`» | **Casi nunca ocurre** [V]: `aprender` crea un hub por recuerdo (`hub_{clave}`). Lo valioso son los **5 bridges** que escribe el agente | `write.py` L422–425 |
| `ctx_claims` como aguja | **No como aguja** [V]: solo se escribe al aprobar una corrección y genera su propia arista `sustituye`. Es una etiqueta explícita del agente, de la clase de `manual` | `contextual/service.py` L120–160 |
| SDM sin los bits de vecinos | **No aporta información nueva** [V]: es una bolsa de palabras con `stemmer_es`, que en CJK toma la frase entera como un token, más dimensiones y categoría (eso ya es S). Se rescata **pesar las dimensiones por rareza con el IDF congelado** de `db/hebbian_clusters.json` | `sdm.py` L30–60, L160–230 |
| `Δt` como aguja limpia | **Invariante sí, pero peligrosa** [V]: la cercanía temporal ya es una de las causas del nacimiento de sinapsis malas (B6: «consolidadas en el mismo sueño»). Puntuaría bien justo las sinapsis que hay que corregir. Además, en el mundo sintético todo nace en segundos, así que no se puede medir sin una línea de tiempo realista | `ALGORITMO_NACIMIENTO_SINAPSIS.md` B6; `episodes.py` |
| Cobertura cruzada entre campos | **Buena idea** [D]. Calculada directo sobre el par, sin buscador, es invariante por construcción y funciona en los 4 idiomas (piloto en §5) | piloto de este ciclo |
| Descartar `srl_extractor`, `stemmer_es`, `stopwords` y PPMI | **De acuerdo** | auditorías anteriores |

## 5. Inventario de agujas (barrido de `core/` y `core/memory/`)

Reglas para entrar: **sin idioma**, **invariante** (F(D,q) = F(D∪I,q)), **sin bucle** (no lee el grafo que juzga)
y **costo fijo**.

| Aguja | De dónde sale | ¿Sin idioma? | ¿Invariante? | ¿Sin bucle? | Estado |
|---|---|---|---|---|---|
| **S** — dimensiones y sustantivos clave compartidos | Lo declara el agente | Sí | Sí | **Solo si excluye `auto_generada = 1`** (ver §6) | AUC 0,822 en los 4 idiomas (E1) |
| **S_idf** — dimensiones pesadas por rareza | IDF **congelado** de `db/hebbian_clusters.json` | Sí | Sí (referencia fija) | Sí | Por medir |
| **X** — cobertura cruzada: sustantivos clave de A dentro del texto de B, y al revés | Subcadena Unicode NFKC casefold, sin buscador | Sí | Sí, por construcción | Sí | **Piloto exploratorio:** AUC 0,62–0,65; S + X = 0,85 en los 4 idiomas |
| **B** — bridges del agente (5 por recuerdo) cruzados con el texto y los bridges del otro | `concept_hub_bridges` | Sí, si se compara por Unicode | Sí | Sí | **No medible todavía:** el mundo sintético no tiene bridges, y si los escribo yo, mido mi autoría |
| **R** — resonancia en el repaso ciego | Buscador del motor | **No en CJK** hasta arreglar la búsqueda | ~98 % (BM25) | Sí, con la copia limpia A4 | 0,78–0,83 en es/en; 0,52–0,57 en zh/ja |
| **K** — competencia dentro del nodo (puesto del vecino entre los vecinos de A según S/X) | Local al nodo | Sí | Sí, si se calcula sobre rasgos invariantes | Sí | Por medir |
| **Δt** — distancia de creación | `creado_en` | Sí | Sí | Sí, pero repite la causa B6 | Solo con una línea de tiempo realista; como mucho, entrada vigilada |
| Categoría compartida | La declara el agente | Sí | Sí | Sí | Débil: solo hay 11 categorías |
| Tipo y peso a mano de la sinapsis | Regla de nacimiento | Sí | No (depende del corpus en B1/B6) | Es el propio grafo | **Es el piso** y, por decisión del 26-11, **también entrada** (one-hot + prioridad ordinal), con invariancia medida por tipo y obligación de superar al piso (`h2_propuesta/PROPUESTA_PROTOCOLO_CICLO2.md` §5) |
| Grado del nodo | Grafo | Sí | **No**: cambia cuando nacen sinapsis con I | No | Fuera |
| `grupos_semanticos` | Lexnames de WordNet | **No** (léxico inglés) | — | — | Fuera |
| Predicados SRL | Verbos en español | **No** | — | — | Fuera |
| PPMI, LSA y SDM con vecinos | Corpus completo + retrofit de sinapsis | No | No | No | Fuera |
| ADN conceptual | Clustering de la topología de sinapsis | — | — | **No** | Fuera (además, apagado por defecto) |
| `lexico_aprendido` | Episodios de uso del agente | Sí | — | Por revisar | Pendiente: no está en el laboratorio |

## 6. Dos vías de bucle nuevas que encontré en este barrido [V]

1. **`largo_plazo.asociaciones`** es una copia en CSV de los vecinos sinápticos (`sinapsis.py` L524–535). La
   búsqueda la cuenta (`search.py` L2282) y suma `0.02·min(1, asoc/20)` (`scoring.py` L342): un premio a los
   nodos con muchos enlaces. La copia limpia de E1 no la vaciaba. En E1 no influyó porque estaba vacía; en una
   base real sí.
2. **Dimensiones emergentes:** `auto_clustering.py` detecta comunidades **en el grafo de sinapsis** y las guarda
   como dimensiones del eje **`dominio`**, el mismo que usa el agente, con `auto_generada = 1`. Dos efectos:
   - **S tiene que excluirlas.** Si no, una sinapsis mala crea una comunidad, la comunidad crea una dimensión
     compartida y S dice «relacionados»: un bucle.
   - **El repaso las ve.** Inyectar una dimensión emergente falsa cambió 6 de los 276 pares en es y 5 en en.
3. Además, `largo_plazo_dimensiones` no guarda la procedencia. Las dimensiones que añade la reflexión de la DMN
   con un LLM externo (solo si hay claves de Gemini) no se distinguen de las del agente. **[D]** Haría falta
   guardar la procedencia: es un cambio en el motor, para su propio ciclo.

Ambas vías quedaron tapadas en el laboratorio con la enmienda A4 y el criterio C1.2c (`PROTOCOLO_V3.md` §0).

## 7. «Sin margen de error»: qué se puede garantizar de verdad [D]

Ninguna neurona, ni la primera, acierta siempre. Lo que la primera garantiza es **no hacer daño, por
construcción**. La sináptica puede garantizar lo mismo:
- **Nunca borra ni oculta** una sinapsis (Pilar 12). Solo ordena el canal 2, y en el sueño solo propone, en modo
  sombra.
- **Nunca toca** los enlaces `manual` ni los del agente; esos van siempre primero.
- **Piso:** en el examen nunca queda peor que el orden a mano, en ninguna categoría ni camino. En el laboratorio,
  tampoco en ningún idioma.
- **Margen:** solo cambia donde está segura y sin perder ningún caso de guardia.
- **Apagado total** con un interruptor, y vuelta automática al orden a mano si algo no cuadra.

Así, un error de la neurona no puede dejar el sistema peor que hoy. Eso es lo que sí se puede prometer.

## 8. El molde, pieza por pieza

| Neurona 1 (re-ranqueo) | Neurona sináptica |
|---|---|
| Examen: el recuerdo pregunta y la respuesta es él | **Examen de rescate:** B pregunta, la búsqueda ciega cae en A y la respuesta es B entre los vecinos de A |
| Entradas: 29 rasgos de (consulta, candidato) | Rasgos del **par** (A, vecino): S, S_idf, X, B, K y, donde sirva, R. Más el tipo y el peso a mano |
| Piso: los pesos a mano de `scoring.py` | El orden a mano del canal 2 de hoy (manuales primero, tope de 2 `sinonimo_explicito`) |
| Guardia del 20 % por hash del nombre | 20 % por hash del recuerdo **B** (el que pregunta) |
| Categorías del piso: tipos de pregunta × camino | Tipos de pista × tipo de sinapsis. En el laboratorio, además, × idioma |
| Campeón/retador con `tol_campeon` | Igual |
| Detector de memorización (brecha > 5 %) | Igual |
| Margen «primero no dañar» | Igual, por puesto en el canal 2 |
| Solo reordena la página | Solo reordena los vecinos; nunca quita ninguno |
| Capas: silencio, candado, cortacircuitos, pesos sanos, huella del motor, estado estricto, memoria y tiempo acotados | Las mismas. La huella también cubre las reglas de nacimiento (si cambian, empieza de cero) |
| `BIORAG_NEURONA=0` | `BIORAG_NEURONA_SINAPTICA=0` |
| Aprende al consolidar | Aprende en el sueño, sobre la copia limpia, con K recuerdos por ciclo (costo fijo) |

## 9. Orden de trabajo, con puertas

| Paso | Qué | ¿Toca el motor? | Puerta para pasar |
|---|---|---|---|
| 0 | Tapar las vías de bucle en el laboratorio (A4 + C1.2c) | No | C1.2c 276/276 en los 4 idiomas. **Hecho en este ciclo** (ver `RESULTADOS_E1.md` §8) |
| 1 | **«Ojos Unicode» en la búsqueda:** encontrar palabras CJK de 1–2 caracteres | **Sí** (canal 1) | QA completa sin bajar (R@5, R@1, MRR, FP 0/40) y suite en verde. **Hecho 2026-11-25** (ver `../ojos_unicode_busqueda/RESULTADOS.md`): 0/11 → 11/11 en top-1, todas las puertas idénticas. Integrado en la línea DEV (`arena/6459e2d0`, `arena/da3df5df`; no en `master`) |
| 2 | **Examen de rescate en el laboratorio:** pistas de dificultad graduada, sin listas de idioma (muestras dispersas de unidades Unicode, sin el nombre), con control de hubs | No | Suficientes casos por idioma; invariancia ≥ 98 %; rescates de hubs por debajo de un tope fijado antes. **Medido 2026-11-25** (`paso2_examen_rescate/RESULTADOS.md`): examen limpio y reproducible (P6), pero el mundo de 24 recuerdos no lo aloja (0–4 casos; los pocos casos eran basura y P5 los detectó). **Pasa 1 de 7** |
| 2b | **Examen de rescate v2 en un mundo grande real:** UD PUD (1000 frases paralelas, 397 documentos, es/en/zh/ja, CC BY-SA), filtro de pistas sin contenido sin listas, invariancia solo con I que no contienen la pista | No | Las mismas puertas P1–P6, fijadas antes. **Medido 2026-11-25** (`paso2b_examen_rescate_pud/RESULTADOS.md`): pasa 1/7. El filtro funciona; tres hallazgos del motor: H1 sin sinapsis en zh/ja (4 y 0), H2 la inhibición lateral duerme el 74 % y rompe la invariancia, H3 el rescate es raro por naturaleza. Propuesta: examen de orden para entrenar y rescate para validar |
| H1 | **«Ojos Unicode» en el nacimiento de sinapsis:** las reglas automáticas (`auto_vincular` y la co-ocurrencia del sueño) leen chino y japonés por bigramas Unicode, sin listas | **Sí** (nacimiento; no toca el ranking) | Criterios N1–N5 fijados antes, mundo PUD sellado por documento, puertas del motor. **Hecho 2026-11-26** (`h1_nacimiento_cjk/RESULTADOS.md`): zh 4 → 406 y ja 0 → 736 sinapsis, precisión 40,9 % y 27,9 % (es/en 20,5 % y 17,9 %), es/en idénticos, todas las puertas idénticas. **Pasa 5/5.** Integrado en la línea DEV (no en `master`) |
| 2c | **Examen de orden (entrenamiento) + rescate (validación)** en el laboratorio, cada uno con umbrales fijados antes, sueño tal cual (T) y control sin inhibición lateral (C) | No | **Medido 2026-11-26** (`paso2c_examen_orden_rescate/RESULTADOS.md`): ningún examen validado. En C el examen de orden pasa hubs, margen y validez en los 4 idiomas (B del mismo documento +11 a +26 puntos sobre un vecino cualquiera, IC > 0) pero le falta volumen (PUD es pequeño). H2 explica la diferencia T/C en la invariancia (orden relativo de D, medida parcial: C 99,0–100 %, T 89–96 %); el control triplica aristas en es/en sin ganar aristas del mismo documento. Diagnóstico: no autoriza cambios |
| H2 | **Inhibición lateral (L533–575) y escalado global de importancia 4b (L577–588)**, separados | Todavía no | **Propuesta de protocolo para revisión** (`h2_propuesta/PROPUESTA_PROTOCOLO_H2.md`): v2 corregida tras la revisión: texto ≠ verdad (tema/puente/accidental), invariancia estricta = 0, K4 sin castigar puentes, registro por ciclo de H2 y 4b; solo sintético (PUD no sin nueva autorización), brazos T/−H2/−4b/−H2−4b, criterios K1–K9. **v2 aprobada y medida** (diagnóstico, `h2_medicion/RESULTADOS.md`): en sueños seguidos H2 duerme a todo D que seguía activo al añadir I sin ningún carácter común (101→0); 4b cruza 0,70 con I a 3000 sin H2 y cambia la importancia de todo D; sin H2 suben las aristas accidentales (×1,1–2,3) y los puentes, y el sueño cuesta 2×; −H2−4b cumple K1/K3/K6/K8 pero falla K4 y K7; el buscador cambia 1–7 % del top-5 aun con D idéntico («no atribuido»). **Aceptado como diagnóstico.** Siguiente: `h2_propuesta/PROPUESTA_PROTOCOLO_CICLO2.md` (H2-local, 4b-propio, K2′/atribución′/M3′; tipo de sinapsis como aguja del Paso 3), solo documento, en revisión. Nada implementado; E3 abierto, sin E4. **Ciclo 2 medido** (`h2_ciclo2/RESULTADOS_CICLO2.md`): ningún brazo cumple K1–K8; −H2−4b es el único invariante en estado; H2-local no aísla D de I; la Neurona 1 multiplica el residual del top-k; K8 medido (estricto ✗ en todos por fallos del motor F-A/F-B, `h2_ciclo2/HALLAZGOS_DEL_MOTOR_K8.md`). **Cerrado como diagnóstico (26-11)**, sin ciclo 3; T sigue; ticket «invariancia del sueño» abierto con vías V1–V4 (`h2_ciclo2/CIERRE_Y_LECTURA_CIENTIFICA.md`) |
| 3 | **Batería de agujas** (S, S_idf, X, B, K, G_ciego, R de referencia, tipo + prioridad, latente local de 2 saltos; Δt excluida), cada una con invariancia, bucle, AUC por idioma y aporte sobre el piso | No | **Protocolo para revisión** (`paso3_agujas/PROTOCOLO_PASO3.md`): capa L sintética (invariancia, bucle, costo; sin valor) + capa V con corpus públicos y declaraciones **escritas a ciegas** (valor); criterios C3.1–C3.8 fijados antes; nota para el Paso 4 sobre la invariancia del aprendizaje. **Hecho (01-12):** capa L, capa V con escritores ciegos en los 4 idiomas y Ciclo 3 sellado (`paso3_agujas/ciclo_3/RESULTADOS_CICLO_3.md`): ancla lineal de 17 entradas (9 tipos + fuerza + 7 agujas), pesos congelados `0356cb4`; Δ MRR@5 sobre el piso en la prueba sellada: es +0,218, en +0,335, ja +0,201, zh +0,521 (G_zh2), todos con IC95 inferior > 0,14 |
| 4 | **Protocolo v4 + E2:** la neurona con el molde completo, entrenada con el examen de rescate, en copias. Compara dos formas de entrenar con el mismo piso, la misma guardia del 20 % y los 4 idiomas (nota 9.1) | No | Gana al piso en la guardia sin bajar ninguna categoría ni idioma. **Cerrado como R2 (06-12, decisión de Dennys)** (`paso4_neurona/CIERRE_PASO4.md`): en la 4A.3 ningún retador residual pasó la selección en Validación (G0 por defecto); la 4A.4 no se ejecutó y la Guardia J1, J2 y A7 quedan sin abrir. Se sirve el ancla congelada sola |
| 5 | E3: consolidación en el sueño, en modo sombra | No (sombra) | Solo tras pasar E1 y E2. **Archivado (06-12, decisión de Dennys):** no se abre; queda como idea para v37/v38 (§10) |
| 6 | Llevarla al motor | Sí | PR; solo Dennys hace merge. **Hecho (05-12, PR #15–#27 fusionados por Dennys):** el ancla C3 ordena los vecinos del canal 2 en el MCP (`7ce08f2`, `core/memory/anchor_c2.py`, `BIORAG_CANAL2_MODO=ancla_c3` por defecto) y la neurona asociativa (Fuerza de vínculo) da el peso de nacimiento de las co-ocurrencias nuevas (`425cdd3`). Ver `README.md` de esta carpeta |

### Estado verificado contra el código (06-12-2026; reverificado tras fusionar `master` v1.4, `7f3d400`)

| Pieza | Estado [V] | Dónde |
|---|---|---|
| Ojos Unicode en la búsqueda (Paso 1) | en el motor | `core/memory/cjk_corto.py` |
| Ojos Unicode en el nacimiento (H1) | en el motor | `core/cjk_unidades.py`, `core/memory/consolidation.py` L108–112 |
| Estrella C3 (canal 2, Pasos 3 y 6) | en el motor, activa por defecto | `core/memory/anchor_c2.py`, `core/memory/c3_data/`, `core/memory_store.py` |
| Fuerza de vínculo (peso de nacimiento) | en el motor, activa por defecto (`BIORAG_NEURONA_ASOCIATIVA=0` la apaga) | `core/neurona_asociativa.py`, `core/memory/consolidation.py` L90–102 |
| Retador residual (Paso 4) | cerrado R2, no se sirve | `paso4_neurona/CIERRE_PASO4.md` |
| Consolidación en el sueño en sombra (Paso 5) | **archivado** como idea futura (v37/v38), sin ciclo | §10 |
| Auditoría de C3 en producción (v36.3) | hecha, sin cambios en `core/` | `auditoria_produccion_c3/AUDITORIA_CONTRATOS_Y_COSTO.md` |
| Rareza local frente a la tabla congelada | medida en sombra; **no se activa**: cumple P1–P6 y P8, falla P7 (costo) | `rareza_local/RESULTADOS_RAREZA_LOCAL.md` |
| Aviso ante un `BIORAG_CANAL2_MODO` desconocido | en el motor (`logger.warning`, vuelve al orden histórico) | `core/mcp_server/search.py` `_opciones_canal2` |

**Qué cubre lo que ya está y qué no.** La regla existente decide **si** nace una co-ocurrencia. La Fuerza de vínculo
decide **con qué peso** nace. La Estrella C3 decide **qué vecinos ve** el agente. Lo que todavía no hace nadie es la
idea de la «hormiguita» del exp. 18 (`DECISIONES_CONSENSO.md`): repasar en el sueño las sinapsis automáticas ya
nacidas y proponer `consolidar` · `seguir a prueba` · `debilitar` · `cuarentena`. (`core/memory/quarantine.py` pone en
cuarentena **recuerdos**, no sinapsis.) Ese es el Paso 5 y requiere
protocolo y OK propios.

**Tickets del motor (§9.4 y §9.3), verificados en el código:**

| Ticket | Estado |
|---|---|
| F-A: `content_match_counts` con alias `l.contenido` inexistente | **abierto** (`core/memory/search.py` ~L1476–1495, sigue tragado por `except OperationalError: pass`) |
| F-B: PPMI en bases jóvenes | **abierto** (toca el ranking: QA y OK) |
| 3: `except OperationalError: pass` | **abierto** (34 en `core/`, 22 en `core/memory/search.py`, recuento del 06-12 tras v1.4) |
| 4: inmunidad por prioridad 0/1 | **abierto**, sin decisión |
| 5: `dmn_synthesized` al abrir la base | **abierto**, sin medir |
| 6: calidad del nacimiento de candidatos | **en parte**: el peso ya lo da la Fuerza de vínculo; **qué pares nacen** sigue con la regla vieja |
| 7: co-ocurrencia con `\w{4,}` sin stopwords ni rareza | **abierto** (`consolidation.py` L111 y L172); la Fuerza de vínculo puede bajar el peso, no impedir el nacimiento |
| §9.3: PMI en CJK (`core/pmi_semantico.py`, solo letras latinas) | **abierto** |
| §9.3: katakana de media anchura en la búsqueda | **resuelto**: `cjk_corto.py` normaliza con NFKC (L48, L71) |

**El riesgo más grande del plan [D]:** el mundo de prueba. Si lo escribo yo, sabiendo qué pares son del mismo
tema, cualquier aguja textual puede medir mi forma de escribir y no la relación real. El exp. 16 ya tuvo una
filtración léxica así (AUC 1,000 falso). Para el paso 3 hace falta un mundo escrito a ciegas, o datos que Dennys
autorice.

### 9.0 Nota para el paso 3: soporte agrupado (engrama), idea del usuario y su agente (2026-11-25)

En el cerebro, los recuerdos se apoyan en grupos de sinapsis de una misma rama, no en una sinapsis suelta. Aguja
candidata **G** para la batería: ¿cuántos vecinos de A también apuntan hacia B (o comparten rasgos invariantes con
B)? Condiciones para entrar, como las demás: sin idioma, invariante y **sin bucle** (no puede contar el propio
enlace A–B ni leer el grafo que juzga sin la copia limpia; si usa el grafo, solo como entrada vigilada y medida
con la prueba de sinapsis falsas de C1.2b).

### 9.0b Complemento de auditoría del agente local para el paso 3 (2026-11-25)

Candidatas para la batería del paso 3, con las mismas reglas de entrada (sin idioma, invariante, sin bucle, costo
fijo). Lo verificado aquí se marca [V]; el resto queda como propuesta [D] hasta medirlo.
1. **G_ciego (engrama ciego):** `|TopK_ciego(A) ∩ TopK_ciego(B)|` en la copia sin sinapsis. Es la forma sin bucle de
   G: no lee `sinapsis`. Capta pares sin palabras comunes que caen cerca de los mismos recuerdos. Cuidado [D]: pasa
   por el buscador, así que hereda su invariancia (la del BM25: ~93–100 % según el idioma en el Paso 2) y hay que
   medirla con la NORMA MÁXIMA como R.
2. **S refinada:** Jaccard de dimensiones `|D_A ∩ D_B| / |D_A ∪ D_B|` (local al par, invariante) y separación por
   eje (temáticos: dominio, entidad, intención, cualia; de tono o forma: cualidad, emoción), siempre sin
   `auto_generada = 1`.
3. **X refinada:** separar la coincidencia en concepto, sustantivos clave y contenido (el motor los pesa 5, 4 y 1 [V],
   `evidence_convergence.py` L20–25) y medir la reciprocidad `min(X(A→B), X(B→A))` frente a `max`, para
   distinguir enlaces mutuos de hubs unilaterales.
4. **`lexico_aprendido` queda fuera** [V]: normaliza con `[^a-z0-9\s]` (`lexical_learning.py` L52, solo ASCII, no ve
   CJK) y guarda enseñanza explícita, de la clase de `manual`.

### 9.0b′ Inventario ampliado (segunda revisión del 26-11)
Detalle verificado en `h2_propuesta/PROPUESTA_PROTOCOLO_CICLO2.md` §5.4. En resumen:
- **latentes:** solo una versión local (camino de 2 saltos por aristas del agente, sin PMI ni tope); la tabla
  `sinapsis_latentes` tal cual queda fuera (PMI global, tope por nodo, dimensiones autogeneradas);
- **bridges:** ya eran la aguja B;
- **cuarentena:** fuera (la decide la hormiguita; purga por reloj de pared);
- **tipo y prioridad ordinal:** entran;
- **`peso_sinaptico` y `estado` del vecino, dopamina, valencia, ADN/SDM, SRL y `ultimo_uso`:** fuera;
- **`sustantivos_clave`:** pendiente de decisión (excluir el campo eliminaría S y X).

### 9.0c Exigencia de escala y variedad para los pasos 3 y 4 (usuario y asesor, 2026-11-25)

UD PUD (frases cortas, ~15 palabras) sirve para validar el examen (paso 2b), **no basta para entrenar ni evaluar la
neurona**. Los pasos 3 y 4 sumarán otros cuerpos reales y públicos, en los 4 idiomas, del orden de varios miles de
recuerdos: párrafos largos, textos enciclopédicos y técnicos, documentos variados. Todo en copias o en RAM, no
millones de filas en SQLite. Desde este entorno solo se alcanzan GitHub y PyPI; candidatos verificables: otros
treebanks de Universal Dependencies con documentos y párrafos (p. ej. GSD de Wikipedia en zh y ja, AnCora o GSD en es,
GUM o EWT en en). La elección se fija antes de medir, en su ciclo.
**En el motor**, como la neurona 1, el examen de rescate vivirá dentro del sueño, sobre los datos de cada usuario,
con piso, techo, guardia del 20 % y campeón/retador (pasos 5 y 6).

### 9.1 Nota para el paso 4: gradiente frente a neuroevolución (idea del usuario, 2026-11-25)

Viene del video de los 200 coches (se copian con mutaciones los que llegan más lejos) y de la sugerencia del
agente local. Se traduce a una prueba limpia, no se copia tal cual:

- **Dos retadores, mismo juez.** (a) El entrenamiento por gradiente del molde de `neurona.py`. (b) Una población
  pequeña de retadores en RAM con `numpy` (p. ej. 20–40 vectores de pesos) que muta y conserva a los mejores,
  optimizando directamente la métrica discreta del examen de rescate (rango de B en el canal 2 de A).
- **Mismo piso** (el orden a mano), **misma guardia sellada del 20 %**, los **4 idiomas** y un **tercer grupo
  sellado** para elegir al ganador: nunca se elige mirando la guardia.
- **Currículo de dificultad:** las generaciones empiezan con pistas fáciles del examen y suben de nivel en escalera;
  el piso es la regla de muerte (un retador que pierde contra el piso en cualquier idioma se descarta).
- **Solo en RAM y en copias:** nada contra SQLite, sin fase de choques en vivo, sin telemetría de uso (norma 4).
- **Idea a futuro, fuera de este plan:** mutaciones pequeñas alrededor del campeón de `neurona.py` cuando llegue a
  su techo. **No se toca la neurona 1** sin un ciclo y un OK propios.

### 9.2 Mejores prácticas de entrenamiento para los pasos 3 y 4 (usuario y asesor, 2026-11-26)

El usuario pidió «las mejores prácticas sabidas y por haber», sin escatimar, con libre albedrío para hacerlo lo mejor
posible. Límites que no se mueven: CPU local, `numpy` puro, sin APIs externas ni embeddings pesados, las normas de
`GUIA_CREAR_UNA_NEURONA.md` §1 y la NORMA MÁXIMA. Todo se mide contra la guardia sellada.

1. **Datos.**
   - Varios cuerpos públicos y reales en es, en, zh y ja, de tres formas: frases cortas, párrafos largos y textos
     técnicos o enciclopédicos (candidatos en §9.0c). La elección se fija antes de medir.
   - **Partición estricta en 3 vías por documento o tema** (nunca por frase, para que no se filtre el tema):
     Estudio / Validación-Calibración / **Guardia sellada del 20 %**. Ningún par relacionado a ambos lados.
   - **Un grupo externo nunca visto** (otro cuerpo o dominio) para medir la generalización al final.
2. **Preprocesamiento.**
   - **Escalado robusto:** `log1p` sobre los conteos (S, G_ciego) y normalización (mediana e IQR) ajustada **solo con
     Estudio**, para mezclar conteos con proporciones (Jaccard, X) sin que una entrada domine.
   - **Comparación listwise o pairwise dentro del mismo nodo A:** la neurona ordena el canal 2 de A, así que se
     entrena a ordenar a los candidatos de A entre sí (no a puntuar pares sueltos de todo el grafo).
3. **Entrenamiento híbrido.**
   - **Gradiente:** AdamW + decaimiento coseno, L2, y ruido o dropout suave en las entradas.
   - **Currículo:** de los casos claros del examen de orden a los duros del examen de rescate.
   - **Neuroevolución en RAM:** (μ,λ)-ES o Sep-CMA-ES escrito en `numpy`, optimizando **la métrica discreta real**
     (R@1/R@5 de B en el canal 2 de A, bajo el techo, con el margen y un presupuesto de evaluaciones fijo).
   - **Ensemble de 3–5 semillas + calibración de temperatura** en Validación, solo si reduce los falsos positivos.
4. **Puerta final innegociable.** Superar al piso mecánico en la **guardia sellada**, en los **4 idiomas a la vez** y
   en **todos los tipos de cuerpo**, con el molde completo de `neurona.py`: 6 capas, techo, margen, `huella_motor` e
   interruptor. Si no gana, no entra: el piso sigue siendo el orden a mano.

### 9.3 Notas técnicas abiertas (2026-11-26)

- **Katakana de media anchura (ﾃｽﾄ):** sus caracteres se llaman `HALFWIDTH KATAKANA …` en Unicode. El nacimiento (H1,
  `core/cjk_unidades.py`) ya lo trata como katakana (NFKC lo convierte en テスト). La búsqueda del Paso 1
  (`core/memory/cjk_corto.py`, filtro por `instr`) todavía no: queda para un ciclo pequeño aparte.
- **PMI en CJK:** `core/pmi_semantico.py` solo tokeniza letras latinas, así que la regla `pmi_hebbiano` sigue sin ver
  zh/ja. No se tocó en H1 porque ese tokenizador también lo usa el ranking. Ciclo aparte.
- **Coreano y frases CJK enteras** en la búsqueda: ciclo aparte (ver Paso 1 §5).

### 9.4 Decisiones del 27-11 y tickets del motor

- **Paso 3:** inventario y C3.1–C3.8 aprobados; capa V con corpus públicos de licencia registrada (sin UD PUD) y
  declaraciones a ciegas escritas por una sesión aislada distinta, más el escritor mecánico. Capa L autorizada y
  ejecutada (`paso3_agujas/capa_L/RESULTADOS_CAPA_L.md`). La **prueba final sellada con datos reales** (enlaces
  `manual` ocultos) queda como etapa posterior, con autorización explícita. Detalle en `PROTOCOLO_PASO3.md` §9.
- **Paso 4:** I-func al 100 %; primero pesos congelados; la adaptación local solo como retador, contra la guardia
  sellada del 20 %.
- **Tickets del motor, para después de la neurona** (no se abren ciclos ahora):
  1. F-A: código muerto en `search.py` L1476–1495 (alias inexistente; el conteo no se lee). Quitar el bloque, o
     arreglar el alias sin usar el conteo en el ranking.
  2. F-B: PPMI en bases jóvenes. Arreglarlo **sí puede cambiar el ranking**: requiere QA y OK.
  3. Revisión de los 35 `except OperationalError: pass` (23 en `memory/search.py`): inventario en
     `h2_ciclo2/INVENTARIO_EXCEPT_PASS.md`.
  4. Inmunidad por prioridad 0/1: H2 y LTD la respetan, 4b no, y ningún camino del motor la fija. Decidir si existe.
  5. `dmn_synthesized` se crea al **abrir** la base (`memory_store.py` L172–178) y no es invariante ante sumar
     documentos (semillas del top-40 global). No sirve como aguja, y su efecto en el canal 2 no se ha medido.
  6. **Calidad de nacimiento/propuesta de candidatos sinápticos (Canal 2):** hallazgo medido en Capa V
     (`paso3_agujas/capa_V/RESULTADOS_CAPA_V.md` §3 y §5.4). `pmi_hebbiano` une al ritmo del azar en texto real y
     `auto_vincular` sin IDF une por palabras frecuentes (sobre todo en CJK, donde casi todo es `co_ocurrencia`).
     Una vez que esta neurona ordene bien lo que entra al Canal 2, el siguiente punto de mayor impacto (a evaluar
     en ciclo propio con autorización) es mejorar el nacimiento/propuesta de candidatos sinápticos.
  7. **Co-ocurrencia de sesión sin stopwords ni rareza (anotado 1-12, sin ciclo; no se toca `core/`):**
     `core/memory/consolidation.py` L96 y L155 tokenizan con `re.findall(r'\w{4,}', …)` y no restan `STOPWORDS`.
     `auto_vincular` (`core/sinapsis.py`) sí las resta. Dos recuerdos de la misma tanda que comparten dos palabras
     funcionales de 4 o más letras («that», «with»; también «para», «como» en español) pueden nacer como
     `co_ocurrencia`.
     - [V] En la capa V, el 98,8 % de las `co_ocurrencia` de en en V son falsas (1146 aristas); en la Guardia, 948 de
       1700 aristas de en son `co_ocurrencia`.
     - [D] Que la causa sean las palabras funcionales está **sin medir**. Va con el ticket 6 (nacimiento de
       candidatos), con su propio ciclo y autorización.
     - Mientras tanto, la neurona del Ciclo 3 (`paso3_agujas/ciclo_3/PROTOCOLO_CICLO_3.md`) debe poder bajarlas en el
       canal 2 sin tocar el motor.
- **Capa L hecha (27-11):** 13 agujas limpias, más T2 pendiente.
  - Hallazgo: en el laboratorio, las aristas caducan por el tiempo (decaimiento del sueño contra el `now` real de
    SQLite) y no por los documentos. Control de reloj: Dt = D∪I en 21 de 21 celdas.
  - Ver `paso3_agujas/capa_L/RESULTADOS_CAPA_L.md` §3 y §6.


## 10. Cierre de la etapa (06-12-2026, decisión de Dennys)

**En producción (`master`, v1.5; v1.5 solo cambió el actualizador):**
- Estrella C3 (`BIORAG_CANAL2_MODO=ancla_c3`, lineal de 17 entradas, coeficientes congelados) ordena los vecinos del
  canal 2.
- Fuerza de vínculo (`core/neurona_asociativa.py`) da el peso de nacimiento de las `co_ocurrencia` nuevas.
- El gate de 921 casos sigue idéntico.

**Archivado como ideas futuras (v37/v38), sin ciclo activo.** Ninguna se abre sin una decisión nueva de Dennys,
con protocolo propio:

| Idea | Por qué no se abre ahora |
|---|---|
| Paso 5, la «hormiguita» en el sueño: repasar las sinapsis automáticas ya nacidas | El objetivo de producción ya está cubierto |
| F-B: PPMI en bases jóvenes | Toca el ranking (riesgo para el Recall) |
| PMI en CJK (`core/pmi_semantico.py`) | Toca el ranking y el nacimiento |
| Co-ocurrencia con `\w{4,}` sin stopwords ni rareza (ticket 7), y calidad de qué pares nacen (ticket 6) | Toca el nacimiento |
| Revisión de los `except OperationalError: pass` (ticket 3) | Cambia rutas de búsqueda y de ranking |
| Inmunidad por prioridad 0/1 (ticket 4) | Sin decisión de diseño |
| Rareza local en C3 | Medida en sombra; falló el criterio de costo (`rareza_local/RESULTADOS_RAREZA_LOCAL.md`) |

**Quedan como constancia, sin acción:** F-A (código muerto en `core/memory/search.py` ~L1476–1495) y el ticket 5
(`dmn_synthesized`).

Las notas documentales pendientes se cerraron el 06-12:
- epílogo de la prueba sellada en `RESULTADOS_CAPA_V.md` §14;
- denominador de N4 y `BASE_ENV` en `h1_nacimiento_cjk/RESULTADOS.md`;
- corchetes 〔…〕 de 曲牌 en G_zh2 en `RESULTADOS_CICLO_3.md`;
- fila de `neurona_asociativa.py` en `core/README.md`.

