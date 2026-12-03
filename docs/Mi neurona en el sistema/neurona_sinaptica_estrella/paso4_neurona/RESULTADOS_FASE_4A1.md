# Paso 4, Fase 4A.1: mundos, examen J1 congelado, puertas E1–E6 e invariancia (resultado)

**Protocolo:** `PROTOCOLO_PASO4.md` **v1.2** (commit previo `849ac1b`, subido antes de repetir el examen). La v1.1
(`b38133e`) dio luz verde a la 4A.1. Su examen (`e603923`) dejó E1 en rojo en los 4 idiomas. El auditor diagnosticó
la causa (el filtro de df aplicado después de muestrear), ordenó la v1.2 y autorizó repetir **solo el examen J1**.
**No se entrenó ningún brazo.** No se tocaron `core/`, `tests/` ni `paso3_agujas/` (sellado: solo se importa).
Etiquetas: **[V]** medido o leído en código; **[D]** deducido o propuesto.

## Resumen en una línea

Los mundos W y D son exactamente los del Ciclo 3, y C3.1 y C3.2 dan 100 % sobre las 25 entradas. Ninguna de las dos
cosas se repitió en v1.2; sus huellas se verificaron de nuevo y siguen intactas. Con el generador de pistas de la
v1.2, **las seis puertas E1–E6 pasan en los 4 idiomas**: Estudio tiene entre 370 y 732 preguntas, y Validación y
Guardia entre 159 y 294 cada una. No se cambió ningún umbral. El ancla gana al piso en J1 en los 4 idiomas.
La Fase 4A.2 (entrenar los 8 brazos) **no empieza** sin la luz verde del auditor.

## 1. Mundos W y D (§2) [V]

Script: `mundos.py` (`W <l>`, `D <l>`). Escribe las bases solo en `/tmp/paso4/` (§2.1). Para ello cambia en memoria
las variables de ruta de los módulos sellados; los archivos sellados no se tocan.

**W** (bases finales del Ciclo 3). Para cada idioma se exige:
- huellas == las del resultado guardado;
- corpus nuevo == manifiesto;
- verificación de la base == la guardada;
- el criterio de la prueba final, recalculado con los pesos congelados, == el guardado: listas primaria y ampliada
  completas, y nodo por nodo.

| idioma | recuerdos (E/V/nuevo) | nodos primaria reproducidos | dif. máx. por nodo | SHA-256 de la base |
|---|---|---|---|---|
| es | 1751 (1096/305/350 GN) | 98 | 0,0 | `1a0819495286…` |
| en | 1661 (942/369/350 GN) | 180 | 0,0 | `88fe92249b81…` |
| zh | 1744 (1009/335/400 G_zh2) | 218 (y 219 de la ampliada) | 0,0 | `1d3de3e581b1…` |
| ja | 1744 (1106/288/350 GN) | 168 | 0,0 | `4cd5c4a5b834…` |

**D** (bases de control E ∪ V): `prueba_sellada.base(l, "control")`, que ya exige las huellas publicadas. Además se
exige:
- huellas == `huellas_bases_control[l]` de `pesos_congelados_ciclo3.json`;
- nodos de la lista E ∪ V == `nodos_por_idioma` del modelo congelado;
- MRR@5 del piso == `e_v.json`.

| idioma | recuerdos | nodos E ∪ V (= congelado) | MRR@5 piso (= publicado) |
|---|---|---|---|
| es | 1401 | 375 | 0,500947 |
| en | 1311 | 240 | 0,722411 |
| zh | 1344 | 307 | 0,486621 |
| ja | 1394 | 585 | 0,550952 |

**Incidencias declaradas:**
- Añadí una comprobación que el protocolo no pedía: `info_construccion` == la guardada. En el primer intento falló
  en W zh y W es solo por `t_sueno`, que es tiempo de reloj real (zh: 539 s frente a 524 s; es: 1645 s frente a
  1997 s). Se excluyen los campos `t_*` y se repitió la verificación sobre la misma base, sin reconstruirla.
- Por eso, en `mundo_W_{es,zh}.json`, `t_construccion_s` es el tiempo de la segunda invocación (≈ 0), no el de la
  construcción.
- Los hijos sellados siguen escribiendo en `/tmp/capa_V` dos cosas efímeras y derivadas: el HOME por proceso y el
  corpus id + contenido del paquete G_zh2.

**Verificación v1.2 [V]** (`verificar_huellas_v12.py` → `resultados/huellas_v12.json`, `ok: true`):
- los mundos W y D no se reconstruyeron: el SHA-256 de las 8 bases es igual al de `resultados/mundo_*.json`;
- `mundos.py` e `invariancia_p4.py` tienen la misma huella que registran `c31_c32_p4.json` y `c32_real_p4.json`;
- esos dos json también registran la huella de `examen_j1.py`, que en v1.2 sí cambia. La huella registrada es la
  de `e603923` (v1.1). Solo cambian `pistas_de` y `cmd_examen`; las piezas que importa la invariancia
  (`RasgosMascara`, `indicadores`, `indicadores_recuerdo`) son idénticas, comparadas por su código fuente (AST).
  Por eso C3.1 y C3.2 no se repiten.

## 2. C3.1 y C3.2 sobre las 25 entradas (§10.1–10.2) [V]

Script: `invariancia_p4.py`. Molde: `ciclo3.cmd_invariancia`, con el arnés de la capa L (semilla 7, |D| = 800).

**Entradas:** `u = [z (17) ; f (8)]`. El tipo y el peso de la arista son una entrada fija por par, igual en todos los
mundos. Se prueba sin máscara y con una máscara fija de 3 unidades por par, y con 3 θ al azar por cada
H ∈ {0, 6, 12, 24}.

| prueba | mundos | pares | resultado |
|---|---|---|---|
| C3.1 (D frente a D ∪ I, dos órdenes) | DI0, DI1 | 4074 (1074 del canal 2) | **100 %** en las 25 entradas y en los 12 puntajes, con y sin máscara |
| C3.2 (sinapsis, emergentes y CSV falsos) | Dfa, Dfm | 4074 | **100 %**, ídem |
| C3.2 en W real (complemento, ver abajo) | copias de W con `L.inyectar` | es 21 782, en 36 179, zh 24 829, ja 19 422 | **100 %** en los 4 idiomas, con y sin máscara |

- SHA-256 de todas las bases sin cambio.

**Por qué el complemento real:**
- En el arnés sintético, 6 de los 8 indicadores valen siempre 0 (todos los recuerdos tienen dimensiones, sustantivos
  clave y bridges), así que C3.2 no los pondría a prueba.
- En W zh, 326 recuerdos no tienen dimensiones temáticas. En una copia de W con emergentes falsas (`auto_generada =
  1`), 72 de ellos reciben una emergente falsa, y el indicador sigue igual (lo mismo en ja con 80).
- **Hallazgo informativo [V]:** en W real, los indicadores «sin sustantivos clave», «sin bridges» y «sin syn» valen
  0 en el 100 % de los pares (todas las declaraciones los tienen). Solo «sin dimensiones» varía: 22–29 % en zh,
  17–18 % en ja, < 1 % en en y 0 % en es.

## 3. Examen J1 congelado, v1.2 (§3, §5) [V]

Script: `examen_j1.py examen <l>` (`VERSION = "v1.2"`). Lo que cambia frente a v1.1:
- **pistas (§3.1 v1.2):**
  - el df de cada unidad se cuenta sobre todo W con `U3.unidades(concepto + contenido)`;
  - `especificas = [u for u in unicas_en_orden(U3.unidades_lista(contenido(B))) if df[u] <= 10]`;
  - para cada noche `s ∈ {1…6}` y cada `nivel ∈ {3, 2, 1}` con `len(especificas) ≥ nivel`, se toma una muestra
    determinista con `sha256("B|s|n")`;
- **solo B activos (§3.2 v1.2):** por la equivalencia exacta con `_SQL_CANAL2`, que solo admite `l.estado =
  'activo'` en L_A. El df sigue contándose sobre todo W.
- **E5:** el segundo repaso usa los 150 primeros B activos.

Todo lo demás es igual que en v1.1:
- el hijo `repaso` del Paso 2b, sin cambios (copia limpia A4, ENV_LIMPIO), la búsqueda ciega y el top-5;
- preguntas (A, B) únicas con B ∈ L_A y |L_A| ≥ 2;
- particiones `sha256("p4|idioma|doc(B)") % 5`, con la enmienda 1;
- máscara M(q) = ⋃ U3(p) en `Rasgos.f`.

La Guardia solo se cuenta (E1, E6 y la sensibilidad de la regla del motor): no se calcularon sus rasgos ni sus
métricas.

Antes de lanzar, se borraron las cachés v1.1 de `/tmp/paso4/examen/` (pistas, `rep_*` y `repro_*`) para no mezclar
versiones. Los 4 idiomas corrieron en serie, sin errores (código de salida 0).

**Examen congelado, sin documentos ni ninguna verdad:** `examen/examen_j1_<l>.json.gz`. Sobrescribe el de v1.1, que
sigue en git en `e603923`.

| idioma | SHA-256 del examen v1.2 | SHA-256 de W (= mundo) |
|---|---|---|
| es | `3dc4adb78f0d…` | `1a0819495286…` |
| en | `8637bb1997ac…` | `88fe92249b81…` |
| zh | `f617dcb729d0…` | `1d3de3e581b1…` |
| ja | `9c548d8f18c6…` | `4cd5c4a5b834…` |

**Pistas:**

| idioma | recuerdos W | B activos (todos con pistas) | unidades específicas por B (media; con < 3) | pistas | por nivel 1 / 2 / 3 |
|---|---|---|---|---|---|
| es | 1751 | 482 | 17,8; 0 | 8205 | 2483 / 2840 / 2882 |
| en | 1661 | 617 | 20,2; 0 | 10 390 | 3172 / 3571 / 3647 |
| zh | 1744 | 590 | 76,2; 0 | 10 504 | 3432 / 3533 / 3539 |
| ja | 1744 | 685 | 53,8; 0 | 12 049 | 3854 / 4089 / 4106 |

- Los totales coinciden exactamente con el recuento previo sobre W, hecho sin búsqueda ni verdad, que está anotado en
  el protocolo v1.2.
- El nivel 3 ya no se extingue: es 324 → 2882, en 126 → 3647.

### 3.1 Puertas

| idioma | Estudio: preg / B / A / docs | Validación: preg / docs | Guardia: preg / docs | E1 | E2 (A máx / top-3) | E3 (ancla B 1.º) | E4: dif [IC95] | E5 | E6 |
|---|---|---|---|---|---|---|---|---|---|
| es | 370 / 198 / 240 / 125 | 159 / 40 | 200 / 36 | ✓ | 1,4 % / 4,0 % ✓ | 29 % ✓ | 0,30 [0,27; 0,34] ✓ | ✓ | ✓ |
| en | 404 / 220 / 269 / 128 | 224 / 57 | 226 / 58 | ✓ | 1,2 % / 3,2 % ✓ | 30 % ✓ | 0,22 [0,19; 0,26] ✓ | ✓ | ✓ |
| zh | 566 / 288 / 348 / 144 | 235 / 45 | 159 / 41 | ✓ | 1,1 % / 2,8 % ✓ | 25 % ✓ | 0,19 [0,17; 0,22] ✓ | ✓ | ✓ |
| ja | 732 / 323 / 410 / 128 | 201 / 40 | 294 / 40 | ✓ | 1,1 % / 2,9 % ✓ | 31 % ✓ | 0,27 [0,25; 0,30] ✓ | ✓ | ✓ |

- **E1** (sin cambios): Estudio ≥ 150 preguntas, ≥ 60 B, ≥ 40 A y ≥ 20 documentos; Validación ≥ 50 y ≥ 10; Guardia
  ≥ 50 y ≥ 10. Los márgenes más cortos son Validación de es y Guardia
  de zh: 159 frente a 50, unas 3,2 veces el umbral.
- **Descartes de Estudio** (enmienda 1): A de otra partición, es 126, en 212, zh 235 y ja 235; |L_A ∩ Estudio| < 2,
  es 3, en 3, zh 1 y ja 4. No hubo aristas manuales.
- **Preguntas de rescate** (B no aparece en el top-5 de su propia pista, d = 3), en Estudio / Validación / Guardia:

  | idioma | Estudio | Validación | Guardia |
  |---|---|---|---|
  | es | 61 | 21 | 28 |
  | en | 82 | 42 | 42 |
  | zh | 11 | 7 | 2 |
  | ja | 19 | 7 | 5 |
- **E5:**
  - las 3 copias ciegas acaban vacías (0 sinapsis, 0 asociaciones, 0 emergentes);
  - el SHA-256 de W es igual antes y después;
  - el segundo repaso, sobre los 150 primeros B activos, es idéntico: es 2572/2572, en 2559/2559, zh 2671/2671 y ja
    2627/2627 pistas.
- **E6:**
  - 0 documentos en dos particiones;
  - en Estudio, 0 preguntas con A fuera y 0 candidatos fuera;
  - preguntas con A de otra partición, que se conservan por la enmienda 1: en Validación es 90, en 139, zh 146 y
    ja 115; en Guardia es 88, en 150, zh 103 y ja 161.
- **E4 (validez, Estudio ∪ Validación):** B es del mismo documento que A mucho más a menudo que un vecino cualquiera
  de L_A. El IC95 inferior queda entre +0,17 y +0,27, con 529 a 933 preguntas.
  - Es algo menor que en v1.1 (+0,20 a +0,32). [D] Era de esperar: ahora entran pistas de nivel 1 y 2 de muchos más B,
    que llegan a A más a menudo por temas compartidos y no por el mismo documento.
  - Sigue muy por encima de 0.

### 3.2 Diagnósticos de Estudio ∪ Validación (sin puerta)

MRR@5 en J1 (R@1 entre paréntesis):

| idioma | preguntas | piso a mano | ancla con máscara | ancla sin máscara (atajo) | Estudio: piso → ancla | Validación: piso → ancla |
|---|---|---|---|---|---|---|
| es | 529 | 0,307 (0,197) | 0,402 (0,272) | 0,553 (0,414) | 0,333 → 0,434 | 0,247 → 0,329 |
| en | 628 | 0,293 (0,190) | 0,374 (0,274) | 0,501 (0,373) | 0,325 → 0,408 | 0,238 → 0,314 |
| zh | 801 | 0,191 (0,100) | 0,315 (0,225) | 0,471 (0,328) | 0,217 → 0,338 | 0,128 → 0,260 |
| ja | 933 | 0,287 (0,164) | 0,429 (0,306) | 0,543 (0,401) | 0,290 → 0,436 | 0,276 → 0,403 |

- **El ancla gana al piso en J1** en los 4 idiomas y en las dos particiones, con +0,08 a +0,15 de MRR@5.
- **La máscara importa más que en v1.1:**
  - sin ella, el MRR@5 del ancla sube entre 0,11 y 0,16, porque A y B comparten las unidades de la pista;
  - de media, la máscara cambia 3,6–4,2 de las 17 columnas por pregunta;
  - la enmienda 4 y el §3.4 cierran ese atajo.
- **Categorías donde el ancla queda bajo el piso** (sumas de J1; el criterio (c) del §8 impediría que el retador las
  empeorase):

  | idioma | `co_ocurrencia\|orden` | `co_ocurrencia\|rescate` | otras |
  |---|---|---|---|
  | es | 75 preguntas; MRR@5 y R@5 | 9; MRR@5 y R@5 | `sinonimo_explicito\|rescate` (30), solo en R@1 |
  | en | 234; R@5 | 51; R@5 | — |
  | zh | 420; R@5 | 2; MRR@5 y R@5 | — |
  | ja | 321; R@5 | 3; MRR@5 y R@5 | — |

  - **Lectura [D]:** en las aristas de co-ocurrencia, el ancla ordena peor que el peso a mano. Es justo el hueco que
    un retador residual podría llenar, y el criterio (c) lo vigila.
  - En v1.1 esto solo se veía en es y zh. Con más volumen aparece en los 4 idiomas.
- **Indicadores «sin dimensiones»** (fracción de A y de vecinos): es 0 %, en 0,2 %, zh 31–33 % y ja 12 %. «Sin
  sustantivos clave», «sin bridges» y «sin syn» valen 0 en los 4 idiomas.
- **Sensibilidad con la regla del motor** (`sha256(concepto)[:8] % 5 = 0`), preguntas de Guardia frente al resto: es
  120/609, en 149/705, zh 166/794 y ja 265/962.

## 4. Embudo v1.2 (diagnóstico, `diagnostico_embudo.py`) [V]

| idioma | activos = B con pistas | pistas | pistas con B en su top-5 | pares (A,B) únicos | **con B ∈ L_A** | P(B ∈ L_A \| par) | largo medio de L | preguntas |
|---|---|---|---|---|---|---|---|---|
| es | 482 | 8205 | 7481 | 13 830 | **873** | 6,3 % | 16,6 | 729 |
| en | 617 | 10 390 | 9222 | 18 481 | **1070** | 5,8 % | 20,4 | 854 |
| zh | 590 | 10 504 | 10 145 | 21 747 | **1206** | 5,5 % | 17,4 | 960 |
| ja | 685 | 12 049 | 11 533 | 26 477 | **1477** | 5,6 % | 10,5 | 1227 |

«Preguntas» cuenta las tres particiones, tras los descartes de Estudio por la enmienda 1.

**Lectura [D]:**
1. **La probabilidad por par no cambió; cambió el volumen.**
   - En v1.1, P(B ∈ L_A | par) era 1,7–2,6 % porque el denominador incluía los pares con B dormido, que nunca pueden
     estar en L_A.
   - Restringida a los B activos, en v1.1 ya era ~6 % (es: 155 de 2517 pares).
   - La v1.2 no hace el examen más fácil: multiplica las preguntas entre 4,4 y 7,2 veces porque genera unas 17 pistas por B
     activo, frente a 2–4.
2. **Ningún B activo se queda sin pistas.** El mínimo de unidades específicas es ≥ 3 en todos.
3. **El canal 2 sigue siendo escaso por diseño:** cada raíz tiene de media 10–20 vecinos activos con peso ≥ 0,50,
   sobre ~1700 recuerdos.

## 5. Decisiones del auditor sobre las propuestas de v1.1

- **P0** (cerrar el Paso 4A con R2 sin evaluar los 8 brazos): **rechazada**.
- **P1** (más noches): **absorbida** en la v1.2 como `SUENOS = 1..6`, junto con el arreglo del generador. La causa
  principal del E1 en rojo era la penalización cúbica del filtro, no el número de noches.
- **P2** (preguntar también si A ∈ L_B): **rechazada**, porque altera la semántica canal 1 → canal 2.

**Lo que sigue:** con E1–E6 en verde en los 4 idiomas, el protocolo permite pasar a la Fase 4A.2: los 8 brazos con
H ∈ {0, 6, 12, 24}, ListNet frente a (5,20)-ES, la Guardia fuera de gradientes, estandarización y selección, y el
escudo completo. **No se ha empezado.** Espera la luz verde del auditor.

## 6. Archivos

| archivo | qué es |
|---|---|
| `mundos.py` | construcción y verificación de W y D (huellas y reproducción exacta) |
| `examen_j1.py` | pistas, búsqueda ciega, preguntas, particiones, máscara, puertas E1–E6 y diagnósticos |
| `invariancia_p4.py` | C3.1 y C3.2 sobre las 25 entradas (arnés L) + complemento C3.2 en W real (`real`) |
| `diagnostico_embudo.py` | embudo pistas → preguntas, solo desde el examen congelado y W (sin verdad) |
| `verificar_huellas_v12.py` | comprueba que mundos e invariancia siguen válidos tras el cambio de v1.2 → `resultados/huellas_v12.json` |
| `examen/examen_j1_<l>.json.gz` | examen congelado (pistas + top ciego + preguntas con L_A), sin documentos |
| `resultados/mundo_{W,D}_<l>.json` | verificación de cada mundo |
| `resultados/puertas_<l>.json` | E1–E6, diagnósticos, huellas de código y tiempos |
| `resultados/c31_c32_p4.json`, `resultados/c32_real_p4.json` | invariancia |
| `resultados/embudo_j1.json` | embudo |
| `resultados/huellas_v12.json` | mundos e invariancia intactos bajo v1.2 |

**Reproducir** (venv con `requirements.txt`; corpus con `capa_V/corpus_v.py`, `g_nueva/corpus_g_nueva.py` y
`g_zh2/corpus_g_zh2.py`):

```
python mundos.py W es ; python mundos.py D es     # es y en en serie (RAM); ~30 min por base
python mundos.py W zh ; python mundos.py D zh     # zh y ja: ~6–10 min por base
python examen_j1.py examen zh                      # v1.2: ~15–45 min por idioma con 2 CPU
python invariancia_p4.py ; python invariancia_p4.py real es en zh ja
python diagnostico_embudo.py es en zh ja
python verificar_huellas_v12.py
```

**Tiempos [V]:**
- bases W: es ~29 min, en ~34, zh ~9, ja ~9;
- bases D: es ~27 min, en ~21, zh ~6, ja ~6;
- examen v1.2: es 2377 s, en 2643 s, zh 1246 s, ja 871 s (búsqueda ≈ 0,07–0,3 s por pista, con el segundo repaso de E5 incluido);
- examen v1.1 (§7): es 590 s, en 313 s, zh 616 s, ja 361 s.

## 7. Resultados de v1.1 (`e603923`), sustituidos por v1.2

Se conservan tal como se reportaron, como registro. Los exámenes v1.1 están en git, en `e603923`. Sus
propuestas P0, P1 y P2 ya están decididas (§5). Los números de sección dentro de este bloque son los de entonces.

### 7.3 (v1.1) Examen J1 congelado (§3, §5) [V]

Script: `examen_j1.py examen <l>`. Implementación:
- pistas con U3 y DF ≤ 10 sobre W;
- el hijo `repaso` del Paso 2b sin cambios (copia limpia A4, ENV_LIMPIO);
- preguntas (A, B) únicas;
- particiones `sha256("p4|idioma|doc(B)") % 5` con la enmienda 1;
- máscara M(q) = ⋃ U3(p) en `Rasgos.f`.

La Guardia solo se cuenta: no se calcularon sus rasgos ni sus métricas.

**Examen congelado, sin documentos ni ninguna verdad:** `examen/examen_j1_<l>.json.gz`.

| idioma | SHA-256 del examen |
|---|---|
| es | `02bb9569cb78…` |
| en | `966091c4cb99…` |
| zh | `a9ed765e6aef…` |
| ja | `b899c78d720f…` |

#### 3.1 Puertas

| idioma | Estudio: preg / B / A / docs | Validación: preg / docs | Guardia: preg / docs | E1 | E2 (A máx / top-3) | E3 (ancla B 1.º) | E4: dif [IC95] | E5 | E6 |
|---|---|---|---|---|---|---|---|---|---|
| es | **70** / **58** / 65 / 47 | **29** / 19 | **31** / 17 | ✗ | 2,9 % / 8,6 % ✓ | 47 % ✓ | 0,40 [0,32; 0,49] ✓ | ✓ | ✓ |
| en | **50** / **44** / 47 / 36 | **33** / 18 | **35** / 20 | ✗ | 6,0 % / 12 % ✓ | 32 % ✓ | 0,30 [0,20; 0,40] ✓ | ✓ | ✓ |
| zh | **116** / 96 / 107 / 69 | 55 / 26 | **35** / 21 | ✗ | 2,6 % / 6,0 % ✓ | 36 % ✓ | 0,27 [0,21; 0,34] ✓ | ✓ | ✓ |
| ja | 184 / 134 / 151 / 81 | **48** / 24 | 50 / 22 | ✗ | 1,6 % / 4,9 % ✓ | 41 % ✓ | 0,35 [0,29; 0,41] ✓ | ✓ | ✓ |

- En negrita, lo que queda por debajo del umbral de E1: Estudio ≥ 150 preguntas, ≥ 60 B, ≥ 40 A y ≥ 20 documentos;
  Validación ≥ 50 y ≥ 10; Guardia ≥ 50 y ≥ 10.
- **E5:** copia ciega vacía (0 sinapsis, 0 asociaciones, 0 emergentes), SHA-256 de W igual antes y después, y
  segundo repaso idéntico (es 287/287, en 169/169, zh 523/523, ja 471/471).
- **E6:**
  - 0 documentos en dos particiones;
  - en Estudio, 0 preguntas con A fuera y 0 candidatos fuera;
  - preguntas con A de otra partición, que se conservan por la enmienda 1: en Validación es 17, en 18, zh 41, ja 24;
    en Guardia es 9, en 13, zh 14, ja 19.
- **E4 (validez):** B es del mismo documento que A mucho más a menudo que un vecino cualquiera de L_A, con IC95
  inferior entre +0,20 y +0,32. El examen mide lo que debe; lo que falta es volumen.

#### 3.2 Diagnósticos de Estudio ∪ Validación (sin puerta)

MRR@5 en J1 (R@1 entre paréntesis):

| idioma | preguntas | piso a mano | ancla con máscara | ancla sin máscara (atajo) |
|---|---|---|---|---|
| es | 99 | 0,378 (0,23) | 0,543 (0,45) | 0,629 |
| en | 83 | 0,306 (0,19) | 0,447 (0,35) | 0,530 |
| zh | 171 | 0,237 (0,15) | 0,419 (0,32) | 0,550 |
| ja | 232 | 0,294 (0,18) | 0,523 (0,39) | 0,602 |

- **El ancla gana al piso también en J1,** en los 4 idiomas: es la primera vez que se examina con el examen propio.
- **La máscara importa:** sin ella, el MRR@5 del ancla sube entre 0,08 y 0,13, porque A y B comparten las unidades
  de la pista. El atajo existía, y la enmienda 4 y el §3.4 lo cierran. De media, la máscara cambia unas 3–4 de las
  17 columnas por pregunta.
- **Categorías donde el ancla queda bajo el piso** (sumas de J1; el criterio (c) del §8 impediría que el retador las
  empeorase):
  - es: `co_ocurrencia|orden` (19 preguntas) en MRR@5 y R@5, y `co_ocurrencia|rescate` (4) en MRR@5 y R@5;
  - zh: `co_ocurrencia|orden` (78) en R@5;
  - en y ja: ninguna.
- **Sensibilidad con la regla del motor** (`sha256(concepto)[:8] % 5 = 0`), preguntas de Guardia frente al resto: es
  26/104, en 20/98, zh 57/149 y ja 62/220.

### 7.4 (v1.1) Por qué falta volumen: el embudo (diagnóstico, `diagnostico_embudo.py`) [V]

| idioma | recuerdos W | activos | pistas brutas → DF ≤ 10 | pares (A,B) únicos del top-5 ciego | con B activo | **con B ∈ L_A** | P(B ∈ L_A \| par) | largo medio de L | preguntas |
|---|---|---|---|---|---|---|---|---|---|
| es | 1751 | 482 (28 %) | 15 638 → 3157 | 9031 | 2517 | **155** | 1,7 % | 16,6 | 130 |
| en | 1661 | 617 (37 %) | 14 876 → 1792 | 5533 | 2053 | **146** | 2,6 % | 20,4 | 118 |
| zh | 1744 | 590 (34 %) | 15 647 → 6081 | 13 412 | 4420 | **241** | 1,8 % | 17,4 | 206 |
| ja | 1744 | 685 (39 %) | 15 606 → 5683 | 14 667 | 5765 | **333** | 2,3 % | 10,5 | 282 |

«Preguntas» cuenta las tres particiones, tras los descartes de Estudio por la enmienda 1.

**Lectura [D]:**
1. **El canal 2 es escaso por diseño.** Cada recuerdo tiene de media entre 10 y 20 vecinos con peso ≥ 0,50 y
   estado activo, sobre unos 1700. Que B, encontrado por su propia pista, esté además en esa lista corta de A pasa en
   ~2 % de los pares. No es un fallo del examen: así es el motor.
2. **Solo el 28–39 % de los recuerdos está activo.** Un B dormido nunca aparece en L_A (el canal 2 solo admite
   `l.estado = 'activo'`), así que entre el 61 y el 72 % de los B no pueden generar ninguna pregunta.
3. **El filtro DF ≤ 10 deja el 12–39 % de las pistas;** es más duro en es y en (palabras completas) que en zh y ja
   (bigramas).
4. **3 sueños por B** dan unas 2–4 pistas útiles por recuerdo.

**Consecuencia para el motor [D]:** con la regla del propio molde (`min_estudio = 150`), una neurona local en estos
mundos (~1700 recuerdos y 3 noches de pistas) **no llegaría a entrenar**: se quedaría en el ancla. Eso coincide con
el resultado R2 del §1 («ancla congelada sola»), que es válido y seguro porque el ancla ya gana al piso en el
Ciclo 3 y, ahora, también en J1.

### 7.5 (v1.1) Propuesta (para decidir antes de cualquier medición nueva; nada de esto se ha ejecutado)

Según el §12, con E1 en rojo «el examen no sirve en ese mundo: alto, diagnóstico y propuesta». Las opciones, de más
a menos fiel al motor:

- **(P0) Cerrar el Paso 4A con R2 por volumen:**
  - la neurona queda como ancla congelada sola en los 4 idiomas;
  - el retador local queda pendiente de que la memoria acumule preguntas (en el motor, el molde lo hace solo: no
    despierta hasta tener `min_estudio`).
  - Es lo que el protocolo ya prevé, y no necesita medir nada más.
- **(P1) Ciclo nuevo v1.2 con más noches:** sueños s ∈ {1…S}, con S fijado antes (por ejemplo, 9 en lugar de 3).
  - Es lo que pasaría en el motor con el tiempo: cada noche genera pistas nuevas.
  - Mantiene DF ≤ 10, U3, la máscara, las particiones y todos los umbrales.
  - **Riesgo:** los pares únicos crecen menos que linealmente (las pistas de un mismo B se solapan en el top-5). No
    garantiza E1 en es y en, que son los idiomas más cortos.
- **(P2) Ciclo nuevo v1.2 con preguntas en las dos direcciones:** si la pista de B encuentra a A, se pregunta también
  si A ∈ L_B (la raíz es B).
  - Duplica los pares candidatos sin cambiar la búsqueda ni el filtro.
  - Cambia la semántica de q, así que necesita su propia validación E4.
- **Lo que no propongo:**
  - bajar umbrales de E1 (prohibido);
  - subir DF_MAX (es un filtro de contenido, no de volumen);
  - juntar idiomas (la puerta es por idioma).

La decisión 6 del §14 (grupo externo, 4B) sigue sin hacer falta mientras no haya R1.
