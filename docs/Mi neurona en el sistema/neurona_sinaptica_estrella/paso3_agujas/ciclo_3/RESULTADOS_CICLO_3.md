# Ciclo 3: resultados de los pasos 1 a 5 (validación E ↔ V)

Protocolo: `PROTOCOLO_CICLO_3.md` (`9f338c6`), con los 4 ajustes de Dennys del 1-12 (`2e050de`).
Alcance autorizado: pasos 1 a 5. **No se exportó G_nueva ni se preparó nada para ella (paso 6): se espera el OK.**

> **1-12, paso 6 (con luz verde de Dennys):** ver la sección «Paso 6» al final. Modelo congelado en `0356cb4`;
> G_nueva y su paquete ciego, en `bf2863d`. Declaraciones ciegas en `87f2633`.
> **Prueba final (intento único, 2/3-12): pasa en es, en y ja; zh no es medible (24 nodos < 30). Según el criterio
> fijado, el Ciclo 3 NO pasa en los 4 idiomas.** Ver «Prueba final sobre G_nueva» al final.

No se tocó `core/`, `tests/` ni la DB viva. `core/memory/synapses.py` solo se importó en lectura, para verificar
el piso. La Guardia vieja (gastada) no se leyó: las bases son E ∪ V, reconstruidas con el camino `control` de
`prueba_sellada.py` y verificadas con las huellas publicadas del corpus y del ciego.

## Resumen

| | es | en | zh | ja |
|---|---|---|---|---|
| MRR@5 del piso real (canal 2 tal cual) | 0,501 | 0,722 | 0,487 | 0,551 |
| MRR@5 de la neurona lineal | **0,896** | **0,933** | **0,877** | **0,900** |
| Δ frente al piso | +0,395 | +0,211 | +0,390 | +0,349 |
| IC95 de Δ (bootstrap por documento) | [0,335; 0,453] | [0,159; 0,264] | [0,328; 0,450] | [0,303; 0,394] |
| nodos / documentos | 352 / 127 | 235 / 90 | 294 / 103 | 560 / 151 |

- **El criterio del §9 se cumple en los 4 idiomas**, con potencia: IC95 inferior > 0 en cada uno.
- **Se queda el lineal.** El MLP fue peor: −0,016 con los 4 idiomas juntos, IC95 [−0,026; −0,005].
- **Una condición abierta (C3.4).** La primera lectura del costo, con caché, dio 2,1–2,3 en el arnés. Diagnostiqué
  que era un artefacto de la caché y medí el costo real de un par desde cero: 0,97–1,01. Pero esa lectura la fijé
  **después** de ver la primera. Si Dennys se queda con la lectura literal, ninguna aguja entra y el ciclo **no
  pasa** (ver §C3.4). Lo decide él.

## Commits

| paso | commit | qué |
|---|---|---|
| ajustes | `2e050de` | los 4 ajustes en el protocolo |
| 1 | `27d96e3` | U3 + test (alineación 100 % con H1) |
| 2 | `21388ec` | `rareza_E/V/EV.json` + `ciclo3.py`, **antes de medir nada en V** |
| 3–5 | `5b2daa4` | resultados, verificación del piso, diagnóstico de C3.4 |

## Paso 1: unidades U3

`unidades3.py`: los textos CJK pasan por `core.cjk_unidades.unidades`. El resto se pasa por `sin_cjk`, NFKC y
casefold, y se corta en todo carácter que no sea letra, marca o número. Así salen palabras completas, sin largo mínimo
y sin raíz.

- `test_unidades3.py`: en los 49 050 textos de E ∪ V (es 12 609, en 11 799, zh 12 096, ja 12 546), U3 da lo mismo
  que `core` en el 100 %, con 0 casos de resto con CJK.
- Casos de la auditoría: `rat` ∉ `corporate`, `pp` ∉ `oportunidad`, `子` ∉ `男子`, sin hiragana suelta.

## Paso 2: rareza congelada

r0_ℓ(u) = (log(N/máx(1, df)) / log N)² por idioma. El diccionario único toma el mínimo entre idiomas, y una unidad
fuera de tabla vale 1.

| tabla | N es / en / zh / ja | unidades | dimensiones | uso |
|---|---|---|---|---|
| `rareza_E.json` | 1096 / 942 / 1009 / 1106 | 127 803 | 33 | E → V, y criterios C3.1–C3.8 |
| `rareza_V.json` | 305 / 369 / 335 / 288 | 57 578 | 33 | V → E |
| `rareza_EV.json` | 1401 / 1311 / 1344 / 1394 | 152 636 | 33 | solo para el congelado final antes de G_nueva (no se usó) |

Cada tabla guarda las huellas `sha_corpus`, `sha_ciego`, `sha_config` y `sha_prueba_sellada` de las 4 bases. El
script falla si alguna fila usada no es de la partición de esa tabla.

## Paso 3: las 8 agujas, C3.1, C3.2 y C3.4

Arnés de la capa L, semilla 7, |D| = 800: mundos D, D∪I0, D∪I1, Dfa (sinapsis automáticas falsas, dimensiones
emergentes falsas y CSV `asociaciones` falso) y Dfm (sinapsis `manual` falsas). Se compararon 4074 pares: todas las
aristas entre recuerdos de D, más 3000 al azar.

| aguja | no cero en D | C3.1 (DI0, DI1) | C3.2 (Dfa, Dfm) |
|---|---|---|---|
| C_tfidf | 34,8 % | 100 % / 100 % | 100 % / 100 % |
| R_max | 35,2 % | 100 % / 100 % | 100 % / 100 % |
| R_pistas | 29,6 % | 100 % / 100 % | 100 % / 100 % |
| X_r0_max | 24,5 % | 100 % / 100 % | 100 % / 100 % |
| X_r0_min | 19,4 % | 100 % / 100 % | 100 % / 100 % |
| Syn_cruzado | 10,3 % | 100 % / 100 % | 100 % / 100 % |
| S_tem_idf | 63,0 % | 100 % / 100 % | 100 % / 100 % |
| B_r0 | 21,8 % | 100 % / 100 % | 100 % / 100 % |

«No cero» muestra que la prueba no es vacía: las agujas tienen valor en una buena parte de los pares.

### C3.4 (costo fijo, ± 20 % entre |D| = 800 y 2400): condición abierta

Lo medí de dos formas:

- **Arnés de la capa L:** mundo D con 800 y con 2400 recuerdos (semilla 7). El de 2400 se construyó aparte, con un
  solo proceso, por el OOM.
- **Estados reales:** 800 recuerdos de ja, frente a esos mismos 800 más 1600 de ja y zh. Los pares son los mismos.

En ambos casos: 3000 pares, mediana de 5 repeticiones, en µs por par.

| lectura | arnés: µs 800 → 2400 (última corrida) | razón (rango de corridas) | reales: µs 800 → 2400 | razón (rango) |
|---|---|---|---|---|
| con caché compartida (1.ª lectura) | 87 → 202 | **2,33** (2,12–2,33) ✗ | 551 → 534 | 0,97 (0,97–1,04) ✓ |
| **en frío** (cada par desde cero) | 426 → 412 | **0,97** (0,97–1,01) ✓ | 2776 → 2771 | 1,00 (0,98–1,00) ✓ |
| en caliente (solo las 8 agujas) | 33 → 35 | 1,05 (1,05–1,21) | 150 → 145 | 0,97 (0,97–1,43) |

El rango cubre las 3 corridas de `invariancia` del 1-12. Los valores exactos de la última corrida están en
`resultados/c31_c32_c34.json`.

- **Diagnóstico.** La lectura con caché guarda los rasgos de cada recuerdo y los reutiliza entre pares.
  - Con 3000 pares sobre 800 recuerdos, cada recuerdo sale unas 7,5 veces; sobre 2400, unas 2,5. Lo que mide es
    cuántas veces se reaprovecha la caché, no un costo que crezca con |D|.
  - Lo confirman los estados reales, donde los pares son los mismos: ahí la razón es 0,97–1,04.
  - Ninguna aguja lee nada global: solo A, B y la tabla congelada.
- **«En caliente»** son unos 30 µs por par. Oscila de una corrida a otra por el ruido y por el recolector de basura de
  Python (`diagnostico_c34.py`, 11 repeticiones con y sin gc: de 1,0 a 1,24 en el arnés). No lo uso para decidir.
- **Lo que decide en `puerta_agujas.json`:** «en frío», que es el costo real de calcular un par. **Esa elección la
  hice después de ver la 1.ª lectura.** Dejo publicadas las tres.
- **Si Dennys no acepta la lectura en frío,** C3.4 falla, ninguna aguja entra y el modelo queda solo con tipo + peso:
  - en ese caso el ciclo **no pasa**;
  - Δ frente al piso: es +0,051 [0,024; 0,079], en +0,027 [−0,0003; 0,059], zh 0,000 [0; 0] y ja +0,005
    [−0,001; 0,012] (`informativo_solo_tipo_y_peso`).

## Paso 4: puerta por aguja en V (C3.3, C3.7, C3.8), con `rareza_E`

Se usaron los pares (A, b) de las listas del canal 2 dentro de V, con los 100 primeros de cada lista. Positivo =
mismo documento. Bootstrap por documento: 1000 remuestreos, semilla 2711.

| aguja | AUC es [IC95] | en | zh | ja | ρ con el grado (peor) | ¿entra? |
|---|---|---|---|---|---|---|
| C_tfidf | 0,951 [0,923; 0,977] | 0,911 [0,828; 0,977] | 0,941 [0,909; 0,970] | 0,923 [0,861; 0,963] | −0,120 | sí |
| R_max | 0,966 [0,943; 0,983] | 0,918 [0,860; 0,968] | 0,944 [0,919; 0,960] | 0,912 [0,882; 0,935] | −0,215 | sí |
| R_pistas | 0,992 [0,982; 0,997] | 0,939 [0,881; 0,985] | 0,968 [0,946; 0,986] | 0,964 [0,943; 0,981] | −0,189 | sí |
| X_r0_max | 0,914 [0,862; 0,960] | 0,827 [0,752; 0,904] | 0,851 [0,791; 0,904] | 0,899 [0,852; 0,934] | −0,188 | sí |
| X_r0_min | 0,782 [0,731; 0,838] | 0,767 [0,682; 0,852] | 0,781 [0,711; 0,846] | 0,865 [0,819; 0,898] | −0,180 | sí |
| Syn_cruzado | 0,904 [0,847; 0,959] | 0,892 [0,830; 0,960] | 0,879 [0,824; 0,923] | 0,883 [0,840; 0,918] | **−0,315 (es)** | **no: C3.7** |
| S_tem_idf | 0,808 [0,758; 0,856] | 0,823 [0,753; 0,892] | 0,684 [0,614; 0,750] | 0,649 [0,567; 0,732] | −0,136 | sí |
| B_r0 | 0,949 [0,908; 0,978] | 0,901 [0,847; 0,950] | 0,828 [0,751; 0,902] | 0,876 [0,834; 0,913] | −0,164 | sí |

- Las 8 agujas superan la puerta C3.3 (IC95 inferior > 0,50) en los 4 idiomas. Todas superan además AUC ≥ 0,60 en
  los 4, y ninguna es constante (C3.8).
- **Syn_cruzado queda fuera** por C3.7: |ρ| con el grado de A es 0,315 en es y 0,298 en zh. Se informa, pero no
  entra al modelo.
- Diferencia máx − mín del AUC entre idiomas: de 0,026 (Syn_cruzado) a 0,174 (S_tem_idf).
- Agujas dispersas: X_r0_min vale 0 en el 74–91 % de los pares, y aun así tiene IC95 inferior ≥ 0,68.

## Paso 5: piso real, lineal frente a MLP, E ↔ V

### Piso real verificado contra `core`

`candidatos_sql` ejecuta la misma consulta SQL de `obtener_asociaciones_enriquecidas`, con su deduplicación y su orden
estable, y después los topes: 2 `sinonimo_explicito` y 5 vecinos.

- `verificar_piso.py` llama a la función real de `core` (en lectura) para cada raíz de las 4 bases: **5450 de 5450
  listas idénticas**, empates incluidos (`resultados/verificacion_piso_vs_core.json`).
- **Corrección durante la corrida.** La primera versión desempataba por nombre. La verificación mostró que en
  alrededor de la mitad de los nodos hay empates exactos de tipo y fuerza, que producción resuelve en el orden de
  SQLite. Lo cambié a la consulta real antes de los números finales.
  - Con el desempate por nombre, el piso daba 0,494 / 0,718 / 0,458 / 0,499.
  - La conclusión no cambia.
- **K_c = 100:** ninguna lista dentro de una partición pasa de 100 (0 de 4364 truncadas). La lista completa en E ∪ V
  llega a 136 en es.
  - Mediana / p90 / máximo de las listas completas: es 11/43/136, en 8/64/96, zh 16/44/68, ja 8/27/59.
  - En este laboratorio K_c no limita nada. En la DB viva (p90 = 97) sí importará.

### Modelos

Entradas: one-hot del tipo, peso de la arista y las 7 agujas admitidas. Un solo vector para los 4 idiomas.
Entrenamiento ListNet con Adam (lr 0,03, L2 1e-3, 300 pasos). (semilla, ε) se eligió por validación cruzada interna de
5 pliegues por documento, sin mirar la partición evaluada.

| dirección | nodos de entrenamiento | nodos evaluados | lineal: semilla, ε | MLP: semilla, ε |
|---|---|---|---|---|
| E → V | 1137 | 304 | 2711, 0 | 2711, 0 |
| V → E | 304 | 1137 | 2711, 0 | 2711, 0 |

- **Nota:** en las dos direcciones la validación cruzada eligió **ε = 0**. El margen no ayudó en entrenamiento.

**MRR@5 por idioma, con las dos direcciones juntas:**

| | es | en | zh | ja |
|---|---|---|---|---|
| piso | 0,501 | 0,722 | 0,487 | 0,551 |
| lineal | 0,896 | 0,933 | 0,877 | 0,900 |
| MLP | 0,869 | 0,904 | 0,874 | 0,895 |
| Δ lineal − piso [IC95] | +0,395 [0,335; 0,453] | +0,211 [0,159; 0,264] | +0,390 [0,328; 0,450] | +0,349 [0,303; 0,394] |
| Δ MLP − lineal [IC95] | −0,027 [−0,047; −0,006] | −0,029 [−0,059; −0,005] | −0,003 [−0,021; 0,015] | −0,004 [−0,026; 0,016] |

- Regla del MLP: IC95 inferior > 0 con los 4 idiomas juntos y estimación ≥ 0 en cada uno.
  - Con los 4 idiomas, bootstrap estratificado: −0,016 [−0,026; −0,005].
  - **No se cumple: se queda el lineal.** Es la regla de usar una neurona solo donde no llega un algoritmo.

**Secundarias (piso → lineal):**

| | Recall@5 | nDCG@5 |
|---|---|---|
| es | 0,572 → 0,939 | 0,495 → 0,895 |
| en | 0,767 → 0,955 | 0,702 → 0,931 |
| zh | 0,591 → 0,890 | 0,481 → 0,849 |
| ja | 0,559 → 0,853 | 0,499 → 0,840 |

**Ablación (informativa):** pérdida de MRR@5 al quitar cada aguja del lineal (positivo = la aguja ayudaba).

| sin… | es | en | zh | ja |
|---|---|---|---|---|
| R_pistas | **+0,038** [0,012; 0,065] | +0,013 [−0,002; 0,033] | +0,019 [−0,010; 0,047] | **+0,051** [0,030; 0,075] |
| S_tem_idf | −0,001 | +0,004 | **+0,010** [0,001; 0,019] | 0,000 |
| C_tfidf | 0,000 | −0,004 | −0,002 | −0,001 |
| R_max | +0,001 | −0,005 | +0,005 | −0,007 |
| X_r0_max | 0,000 | **−0,013** [−0,024; −0,004] | +0,004 | −0,006 |
| X_r0_min | −0,001 | −0,004 | 0,000 | **−0,007** [−0,013; −0,003] |
| B_r0 | −0,001 | 0,000 | 0,000 | 0,000 |

- **R_pistas es la aguja que sostiene la mejora,** la masa de pistas raras compartidas sin el pico. El resto aporta
  información redundante.
- Quitar X_r0_max (en) o X_r0_min (ja) **mejora** un poco. Es una señal para podar en un ciclo futuro, no para
  cambiar este.
- Pesos del lineal (estandarizados): el peso de R_pistas es 1,65 en E → V y 1,79 en V → E, de lejos el mayor. Están
  en `resultados/e_v.json`.

**Por tipo de arista del primer vecino verdadero (Δ MRR@5 lineal − piso):**

- `sinonimo_explicito`, que es la mayoría:
  - es +0,365 (286 nodos), zh +0,369 (249), ja +0,352 (503);
  - en +0,080 (167): en en, el piso ya era bueno en estos nodos.
- `co_ocurrencia`: es +0,138 (14), en +0,439 (29), zh +0,509 (45), ja +0,297 (52).
- `pmi_hebbiano`: es +0,607 (28), en +0,659 (22). Son las que el piso deja en el puesto 9.
- `co_nombre`: es +0,726 (20), en +0,765 (11).

## Lo que conviene que Dennys tenga en cuenta antes del paso 6

1. **C3.4** (ver arriba): hay que decidir si la lectura en frío vale como costo por par. Si no vale, el ciclo no pasa
   y no corresponde ir a G_nueva.
2. **La etiqueta es «mismo documento».** Las agujas de contenido la predicen muy bien (AUC de 0,9 o más), en parte
   porque los recuerdos de un mismo documento comparten vocabulario raro. Es la métrica acordada. Que un vecino sea
   útil para el usuario es más amplio que esto: G_nueva (otros autores y textos) es la prueba de que no se aprendió
   algo propio de estos corpus.
3. **Prueba de humo antes de `21388ec`.** Mientras programaba, corrí una vez E → V solo en zh, con una tabla E en
   memoria, para comprobar que el código funcionaba (piso 0,70, lineal 0,94, con el desempate por nombre). No cambié
   nada del diseño por ese número, pero ocurrió antes de subir las tablas, y lo declaro.
4. **ε = 0 y la elección del lineal** salieron solas de la validación cruzada interna. Nada se ajustó a mano.
5. **Congelado para G_nueva:** el protocolo permite `rareza_EV.json` o mantener `rareza_E.json`, a fijar antes.
   Las dos están subidas. Falta que Dennys elija.

## Cómo reproducir

```
cd paso3_agujas/ciclo_3
python test_unidades3.py                  # paso 1
python ciclo3.py rareza                   # paso 2 (requiere las 4 bases control_<l>: prueba_sellada.base(l,'control'))
python ciclo3.py invariancia              # paso 3 (C3.1, C3.2, C3.4; construye D, DI0, DI1 a 800 y D a 2400)
python ciclo3.py puerta                   # paso 4
python ciclo3.py modelos                  # paso 5
python verificar_piso.py                  # piso = core, raíz por raíz
python diagnostico_c34.py                 # informativo
```

Tiempos aproximados: bases E ∪ V de 9 a 30 min por idioma; arnés a 2400 unos 25 min; pasos 2, 4 y 5, menos de 1,5 min
cada uno.

## Paso 6 (1-12): modelo congelado, G_nueva y paquete ciego

Decisiones de Dennys (1-12):
- vale la lectura en frío de C3.4;
- entran las 7 agujas, sin poda: C_tfidf, R_max, R_pistas, X_r0_max, X_r0_min, S_tem_idf y B_r0;
- modelo lineal y `rareza_EV.json` congelada.

### Modelo congelado y control en seco (`0356cb4`, subido **antes** de construir cualquier base con G_nueva)

`prueba_final.py congelar` sobre las bases E ∪ V de control, reconstruidas y verificadas por huellas:

| control | qué comprueba | resultado |
|---|---|---|
| 1 | el camino publicado (`ciclo3._una_direccion`) reproduce `e_v.json` | MRR@5, piso y `dif_vs_piso` completos **idénticos**; nodos 1137/304; σ y ε iguales |
| 2 | el camino sellado (ajuste con E, ida y vuelta por JSON, V etiquetada «S») coincide con la referencia | w, σ y ε idénticos; **304 nodos iguales, uno por uno** |
| 3 | el corpus y las declaraciones de la base final, en modo control, coinciden con las de `prueba_sellada` | iguales en los 4 idiomas |

- **Control 1, una aclaración que declaro:** `w` no coincide bit a bit con el publicado. La diferencia máxima es
  5,6e-17 en E→V y 1,4e-16 en V→E, y viene del redondeo de BLAS/CPU de cada máquina: dentro de este sandbox, dos
  corridas dan el mismo `w` bit a bit. El primer `congelar` falló justo por exigir igualdad bit a bit. Desde
  entonces el control exige **exactas** las métricas medidas (en las dos direcciones) y `w` con una tolerancia de
  1e-12. Ninguna métrica cambió. La prueba final no reentrena: usa `w` tal como quedó en el JSON.
- **Control 2 con V como «S»** (es el criterio de la prueba final aplicado a V con el modelo de E):

  | idioma | Δ MRR@5 | IC95 |
  |---|---|---|
  | es | +0,224 | [0,137; 0,317] |
  | en | +0,174 | [0,103; 0,249] |
  | zh | +0,271 | [0,177; 0,370] |
  | ja | +0,259 | [0,190; 0,332] |

  Estas cifras son menores que las de la tabla del Resumen porque solo cuentan la lista primaria de V (vecinos de
  V) y una sola dirección.
- **Modelo final:** lineal, ajustado sobre E ∪ V como una sola partición, con `rareza_EV`, 1507 nodos (es 375, en
  240, zh 307, ja 585) y ε = 0 por validación cruzada de 5 pliegues por `idioma|doc`, con semilla 2711. Al unir E y
  V, 5 de 4364 listas superan K_c = 100 y se cortan, igual que en producción. Archivo:
  `pesos_congelados_ciclo3.json`.

### G_nueva (`g_nueva/corpus_g_nueva.py`)

350 recuerdos por idioma, con documentos que **no** aparecen en el corpus del Paso 3 (E ∪ V ∪ G vieja). Todo queda
en `g_nueva/manifiesto_g_nueva.json`: fuentes con su commit, SHA-256 y documentos excluidos.

| | es | en | zh | ja |
|---|---|---|---|---|
| fuente | UD AnCora (CC BY 4.0) | Chesterton, 5 colecciones de GITenberg (dominio público) | Lu Xun: LuXunWorks (MIT) + Ac-heron | Aozora (dominio público) |
| documentos usados | 82 | 44 ensayos | 57 | 47 |
| docs excluidos por compartir un fragmento con el Paso 3 | 20 | 7 | 0 | 2 |
| docs excluidos por compartir un fragmento dentro de G_nueva | 2 | 14 | 0 | 1 |
| largo mediano (caracteres) | 331 | 764 | 123 | 203 |

- **Asserts al construir:**
  - doc_id disjunto del Paso 3;
  - **0 fragmentos compartidos**, tanto con el Paso 3 como dentro de G_nueva. Un fragmento es un tramo NFKC +
    casefold, cortado por puntuación o salto de línea y con ≥ 12 letras o dígitos. La regla es dura: excluye el
    documento entero aunque lo compartido sea «nevertheless» o «por otra parte»;
  - como mucho 8 recuerdos por documento y largo entre MIN y MAX;
  - en en, un documento por ensayo.
  La corrida es reproducible: dos ejecuciones dan los mismos SHA-256.
- **en, Chesterton:**
  - se quitaron la cabecera y el pie de Project Gutenberg (y las notas del transcriptor), el índice, las notas al
    pie y las cursivas;
  - los ensayos se ubican siguiendo el índice, en orden, y es un assert si falta alguno. Hay 186 ensayos en total y
    cada colección tiene tantos como su índice.
  Dos casos de las fuentes que el assert detectó y quedaron resueltos sin forzar nada:
  1. el índice de *Tremendous Trifles* dice «XXI The Great Man» y el cuerpo «XXI. A Great Man». Se acepta el mismo
     numeral romano, y la diferencia queda anotada en el manifiesto;
  2. en *All Things Considered*, la última entrada del índice es el título del libro (la portadilla), no un ensayo.
- **zh:** los 7 libros de LuXunWorks son tardíos (伪自由书 … 且介亭杂文末编) y ninguno está en Ac-heron. Se cortan
  las notas editoriales (注释, 〔n〕). En ja, los corchetes 〔…〕 son del propio texto de los autores y se dejan; el
  corpus del Paso 3 también los tiene.
- **Nodos evaluables que se esperan en G_nueva:** unos 40–70 por idioma. Es una estimación; el número real sale de
  la base.

### Paquete ciego y lo que falta

- `g_nueva/paquete_ciego/`:
  - `recuerdos_gn_<l>.jsonl`, barajados, con id opaco y contenido, sin documento ni metadatos;
  - `LICENCIAS.md`;
  - `INSTRUCCIONES_ESCRITOR_CIEGO_G_NUEVA.md`, con el mismo contrato que el Paso 3.
- Las declaraciones van en `g_nueva/declaraciones_ciegas/ciego_gn_<l>.jsonl`, escritas por **una sesión aislada**.
- **Prueba en seco del camino `final`:** se hizo con `CICLO3_SECO=1`, en zh, usando V como falsa G_nueva y con todo
  en `/tmp`. La base E ∪ V_seco quedó con 1344 conceptos, exactamente los esperados, y la verificación dio OK con
  70 nodos medidos. El número no significa nada, porque el modelo se entrenó con V. También funcionan los dos
  candados: un segundo intento se rechaza, y el `final` real no arranca sin el manifiesto subido.
- **Antes de la prueba final:**
  1. recibir las 4 declaraciones;
  2. que `prueba_final.py validar_gn es en zh ja` salga con código 0 (incluye el control contra plantillas);
  3. commit y push de las declaraciones;
  4. correr `prueba_final.py final <l>`, **un solo intento**, que informa la lista primaria `{S}/{S}` y la ampliada
     `{S}/{S, E∪V}`, y después `resumen`.

  El criterio (§10.2) pide, en cada idioma, IC95 inferior de Δ MRR@5 > 0, con potencia (≥ 30 nodos y ≥ 10
  documentos).

## Prueba final sobre G_nueva (intento único)

**Veredicto, con el criterio fijado de antemano (§10.2: IC95 inferior de Δ MRR@5 > 0 en cada idioma, con ≥ 30
nodos y ≥ 10 documentos): el Ciclo 3 no pasa.** es, en y ja cumplen con holgura. zh no es medible: solo tiene 24
nodos evaluables. `resumen` da `pasa_en_los_4: false`. No se cambió ningún umbral ni se repitió ninguna medición.

### Orden de ejecución

1. **Declaraciones:** de cada rama aislada se trajo solo `ciego_gn_<l>.jsonl`, y su SHA-256 coincidió con el
   auditado.

   | idioma | rama | commit | SHA-256 |
   |---|---|---|---|
   | es | `arena/2c08a461` | `7dfc005e93` | `df7cf40f563a440a…` |
   | en | `arena/bbd6f0d9` | `04eecc2c5a` | `4d23059442f2c185…` |
   | zh | `arena/bdc27b7d` | `9386355a37` | `df4714582dad3452…` |
   | ja | `arena/c1452113` | `bde6fbef8a` | `4435732e461a612c…` |

2. **Regeneración en `/tmp`** (el sandbox se había reiniciado): `corpus_v.py` y `corpus_g_nueva.py` dieron EXIT 0.
   El corpus del Paso 3 y el de G_nueva coinciden con los SHA-256 del manifiesto. El manifiesto, el paquete y el
   script quedaron byte a byte iguales a los del repositorio.
3. **`validar_gn es en zh ja`: EXIT 0.** Los 4 son válidos, con 350 recuerdos cada uno, 0 fallos y el control de
   plantillas en verde.
4. **Commit `87f2633`:** las 4 declaraciones subidas **antes** de correr `final`.
5. **`final` en los 4 idiomas, sobre `87f2633`.** Los candados pasaron: git subido, pesos y control sin cambios,
   corpus = manifiesto, `validar_gn`, y huellas de corpus, ciego y configuración iguales a las de las bases
   congeladas. Las 4 bases E ∪ V ∪ G_nueva verifican con el conjunto exacto: los 350 de G_nueva están dentro, la
   Guardia vieja no aparece y hay 0 bridges rechazados.
6. **`resumen`** y, después, `desglose_final.py`, informativo (se explica más abajo).

**Incidente que declaro (es).** La primera corrida lanzó es+ja y en+zh en dos procesos paralelos. A los ~36 min,
con dos bases grandes construyéndose a la vez en 3,9 GB de RAM, el kernel mató por falta de memoria al proceso que
construía es (`dmesg`: «Out of memory: Killed process 2015», 2,57 GB de RSS).
- El fallo ocurrió **durante la construcción**: `final` aborta antes de medir y no escribió
  `final_g_nueva_es.json`. **No se llegó a ver ninguna cifra de es.**
- ja no había empezado; se corrió después, en paralelo con zh.
- es se relanzó **sola**, con su directorio temporal borrado, sobre el mismo commit y con las mismas huellas, y se
  midió **una sola vez**. La construcción es determinista: reloj simulado, semilla 2711 y huellas verificadas.

### Lista primaria: G_nueva → G_nueva (raíces y vecinos de G_nueva)

| | es | en | zh | ja |
|---|---|---|---|---|
| nodos / documentos | 98 / 37 | 180 / 39 | **24 / 13** | 168 / 40 |
| MRR@5 piso → modelo | 0,736 → **0,954** | 0,437 → **0,772** | 0,703 → 0,835 | 0,772 → **0,973** |
| **Δ MRR@5 [IC95]** | **+0,218 [0,147; 0,289]** | **+0,335 [0,272; 0,401]** | +0,132 [0,000; 0,333] | **+0,201 [0,143; 0,264]** |
| Recall@5 piso → modelo | 0,719 → 0,896 | 0,465 → 0,787 | 0,833 → 0,958 | 0,685 → 0,822 |
| nDCG@5 piso → modelo | 0,661 → 0,895 | 0,394 → 0,721 | 0,735 → 0,866 | 0,647 → 0,849 |
| medible / cumple | sí / **sí** | sí / **sí** | **no** / no | sí / **sí** |

### Lista ampliada: G_nueva → E ∪ V ∪ G_nueva (raíces de G_nueva; vecinos de toda la base)

| | es | en | zh | ja |
|---|---|---|---|---|
| nodos / documentos | 113 / 41 | 180 / 39 | 26 / 14 | 191 / 40 |
| MRR@5 piso → modelo | 0,475 → **0,919** | 0,426 → **0,764** | 0,554 → 0,792 | 0,625 → **0,950** |
| **Δ MRR@5 [IC95]** | **+0,444 [0,356; 0,539]** | **+0,338 [0,275; 0,406]** | +0,237 [0,076; 0,426] | **+0,325 [0,258; 0,396]** |
| Recall@5 piso → modelo | 0,442 → 0,879 | 0,431 → 0,768 | 0,692 → 0,923 | 0,522 → 0,814 |
| nDCG@5 piso → modelo | 0,402 → 0,865 | 0,375 → 0,709 | 0,589 → 0,825 | 0,497 → 0,831 |
| medible | sí | sí | **no** (26 < 30) | sí |

- K_c = 100 no corta ninguna lista en ningún idioma.
- En la ampliada, el piso cae mucho porque entran vecinos de E ∪ V, que son de otros documentos y por tanto
  negativos. El modelo los aparta: es la situación real del canal 2, y la ganancia es mayor que en la primaria. En
  zh el IC95 de la ampliada queda por encima de 0, pero **tampoco es medible** (26 nodos), así que no cuenta.

### Desglose por tipo de arista

`final` solo guarda el desglose de la lista primaria. `desglose_final.py` (nuevo, solo lectura, posterior al
intento) relee las 4 bases finales, reconstruye las dos listas con las funciones de `prueba_final.py` y los pesos
congelados, y **comprueba que el criterio y los nodos coinciden exactamente con lo guardado** antes de desglosar
(si no, aborta; pasó en los 4 idiomas). Archivo: `resultados/desglose_final_g_nueva.json`.

**a) Por tipo del primer vecino verdadero** (en el orden del piso). Formato: nodos, MRR@5 piso → modelo; en es,
en y ja, solo los tipos con ≥ 4 nodos.

| lista | es | en | zh | ja |
|---|---|---|---|---|
| primaria, `sinonimo_explicito` | 94: 0,755 → 0,963 | 143: 0,514 → 0,854 | 2: 1,000 → 1,000 | 158: 0,799 → 0,987 |
| primaria, `co_ocurrencia` | 2: 0,333 → 0,750 | 16: 0,285 → 0,518 | 22: 0,676 → 0,820 | 9: 0,352 → 0,722 |
| primaria, `pmi_hebbiano` | 1 | 17: 0,035 → 0,311 | — | — |
| primaria, `co_nombre` | — | 4: 0,000 → 0,833 | — | — |
| ampliada, `sinonimo_explicito` | 109: 0,485 → 0,940 | 143: 0,505 → 0,851 | 2: 1,000 → 1,000 | 178: 0,640 → 0,965 |
| ampliada, `co_ocurrencia` | 2: 0,267 → 0,267 | 16: 0,270 → 0,515 | 24: 0,517 → 0,774 | 12: 0,424 → 0,722 |
| ampliada, `pmi_hebbiano` | 1 | 17: 0,000 → 0,252 | — | — |

En el JSON, cada fila tiene también Recall@5 y nDCG@5, y los tipos con 1 nodo (`co_semantica`, `pmi_hebbiano`).

**b) Precisión del top-5 por tipo** (de lo que muestra cada orden, qué fracción es del mismo documento; lista
primaria; n = ítems mostrados).

| tipo | es: piso → modelo | en: piso → modelo | zh: piso → modelo | ja: piso → modelo |
|---|---|---|---|---|
| `sinonimo_explicito` | 0,60 → **0,74** (n 183/182) | 0,31 → **0,51** (325/315) | 1,00 → 1,00 (2/2) | 0,63 → **0,79** (317/316) |
| `co_ocurrencia` | 0,09 → 0,12 (70/51) | 0,05 → 0,08 (507/304) | 0,19 → 0,22 (96/96) | 0,09 → 0,09 (326/327) |
| `pmi_hebbiano` | 0,02 → 0,03 (159/179) | 0,10 → 0,11 (42/239) | — | — |
| `co_nombre` | — | 0,00 → **0,56** (2/18) | — | — |

La ganancia sale sobre todo de **ordenar mejor dentro de cada tipo**: entre los `sinonimo_explicito` y, en en,
subiendo los `co_nombre` útiles, más que de cambiar qué tipos se muestran.

### Por qué zh no es medible (descriptivo)

| lista primaria | es | en | zh | ja |
|---|---|---|---|---|
| raíces de G_nueva | 350 | 350 | 350 | 350 |
| sin lista en el canal 2 | 106 | 0 | 76 | 23 |
| lista sin vecinos de G_nueva | 54 | 1 | 8 | 24 |
| **solo negativos** (ningún vecino del mismo documento) | 75 | 169 | **238** | 108 |
| solo positivos | 17 | 0 | 4 | 27 |
| **evaluables** | 98 | 180 | **24** | 168 |
| candidatos `sinonimo_explicito` | 287 | 773 | **2** | 580 |

- **Verificado:** en zh, casi todas las listas tienen solo vecinos de otros documentos. Además, las declaraciones de
  G_nueva generaron solo 2 aristas `sinonimo_explicito` entre recuerdos de G_nueva, frente a cientos en los otros
  idiomas. Sin esas aristas, los recuerdos de un mismo ensayo casi no se conectan.
- **Deducido, sin verificar:** puede influir que en zh cada pieza sea una frase de Lu Xun (mediana de 123
  caracteres, frente a 203–764 en los otros idiomas), o el estilo de los `syn` de la sesión aislada de zh. Mi
  estimación previa de 40–70 nodos por idioma falló en zh, y lo declaro.

### Qué deja esto (para que Dennys decida)

- **Lo que sí muestra:** con los pesos congelados y sin tocar nada, sobre textos y autores que el modelo nunca vio
  (Chesterton, AnCora nuevo, Aozora nuevo), la neurona lineal de 7 agujas mejora el canal 2 en es, en y ja, con
  IC95 lejos de 0 en las dos listas.
- **Lo que no muestra:** zh. La regla de potencia (§11) existe justamente para no aceptar un IC95 con 24 nodos, y no
  se acepta. G_nueva ya está **gastada** y no se reutiliza para medir.
- **Alternativas, que se fijarían antes de cualquier medición en un ciclo nuevo y con su propio protocolo:**
  1. una G_nueva₂ solo para zh, con piezas a nivel de párrafo (no de frase) y un tamaño calculado de antemano para
     llegar a ≥ 30 nodos;
  2. una prueba previa del número de nodos evaluables, usando solo la estructura del grafo (sin la verdad ni el
     modelo), antes de gastar el intento;
  3. revisar con la sesión aislada de zh por qué casi no hubo `syn` compartidos dentro de un mismo ensayo.

### Cómo reproducir

```
cd paso3_agujas/ciclo_3
python ../capa_V/corpus_v.py && python g_nueva/corpus_g_nueva.py   # mismos SHA-256 que el manifiesto
python prueba_final.py validar_gn es en zh ja                       # EXIT 0
python prueba_final.py final es     # un idioma por vez o de a dos pequeños: con 4 GB de RAM, es+en en paralelo no caben
python prueba_final.py resumen
python desglose_final.py            # informativo; exige reproducir exactamente lo guardado
```

Tiempos medidos: es 35 min (sola), en 40 min, zh 12 min y ja 11 min.

## Ciclo 3b: suplemento de potencia G_zh2, paso previo (sin medir)

Protocolo en `PROTOCOLO_CICLO_3.md` §13. En este commit **no se corrió `final_zh2`**: faltan las declaraciones ciegas
de una sesión aislada. Los resultados de es, en y ja, los pesos (`0356cb4`), `rareza_EV.json`, `core/` y `tests/` no
se tocaron.

### Corpus G_zh2 [V] (`g_zh2/corpus_g_zh2.py`, dos corridas con SHA-256 idénticos)

| | valor |
|---|---|
| documentos candidatos (fuera de E ∪ V ∪ G vieja ∪ G_nueva) | 317 (278 LuXunWorks, 39 Ac-heron) |
| excluidos | 2 por fragmentos ya presentes en corpus previos, 1 sin recuerdos |
| recuerdos | **400**: 339 de LuXunWorks (72 docs), 61 de Ac-heron (9 docs) |
| documentos usados / con ≥ 2 recuerdos | 81 / **80** (umbral ≥ 50) |
| largo mediana [mín, máx] | **186** [160, 348] (umbral 180–220); 0 recortados |
| fragmentos ≥ 12 compartidos con los previos / entre documentos | 0 / 0 |
| `sha_paquete` | `324d33d80a09…` |
| `sha_archivo_corpus` | `8125614c749c…` (no se sube: tiene la verdad) |

Los dos documentos excluidos por solapamiento:
- `热风/六十三“与幼者”`: repite la nota «本篇最初发表于一九一九年十一月一日» de otro ensayo de E ∪ V;
- `《自选集》自序`: cita una frase de `《野草》简介`.

**Nota sobre los corchetes 〔…〕 en G_zh2 (añadida el 06-12, sin regenerar nada)** [V]:
- El corte de notas editoriales quita solo las llamadas **numéricas** 〔n〕 y el bloque 注释.
- En `g_zh2/paquete_ciego/recuerdos_gn_zh2.jsonl` quedan **3 recuerdos** con corchetes no numéricos: 〔短柱天净纱〕 (1)
  y 〔颠倒阳春曲〕 (2). Son nombres de melodía (曲牌) que forman parte del propio texto de Lu Xun, en pasajes escritos
  como piezas cantadas («（唱）：〔…〕»). **No son notas editoriales**, y se dejan, igual que los 〔…〕 de los autores en
  ja.
- Cuando `g_zh2/paquete_ciego/LICENCIAS.md` dice «se quitaron las notas editoriales (注释) y sus llamadas 〔n〕», se
  refiere solo a esas llamadas numéricas. El paquete ciego, su manifiesto y sus huellas no se tocaron.

### Candado de `syn` (`validar_gn_zh2`): comprobación sobre archivos conocidos [V]

| declaraciones | términos 2–3 | pares compartidos | máx. % de recuerdos | resultado |
|---|---|---|---|---|
| `ciego_gn_zh` (G_nueva, gastada) | 0,07 % | 6 | 0,57 % | falla (a) y (b) |
| `ciego_gn_ja` (G_nueva) | 63,4 % | 1231 | 4,29 % | pasa |
| V zh (Paso 3) | 64,2 % | 952 | 3,88 % | pasa |

Pruebas negativas en seco, todas con código 1:
- falta una línea;
- `syn` como mini-frases acuñadas: fallan (a) y (b);
- `syn` separados con la coma china `，`: fallan (a) y (b), porque el motor corta solo por `,`;
- un comodín en el 12 % de los recuerdos: falla (c).

Con el archivo restaurado, la salida vuelve a código 0.

### Prueba en seco de `final_zh2` (`CICLO3_SECO=1`, todo en `/tmp/capa_V/final_zh2_seco`)

Los 335 recuerdos de V zh hacen de G_zh2: ids nuevos, sus mismas declaraciones ciegas, y fuera de E ∪ V para no
duplicarlos.

> **Este número no es evidencia de nada sobre zh:** V formó parte del entrenamiento del modelo congelado. La prueba
> en seco solo demuestra que el camino funciona de punta a punta.

- **Aborto:** con el umbral de `sinonimo_explicito` subido solo en memoria, sale con **código 2** y **sin archivo de
  resultado**. Un vigía sobre `open` comprobó que, antes del control, no se abrió para lectura ni
  `pesos_congelados_ciclo3.json` ni el corpus con la verdad; solo se calcularon sus huellas SHA-256 en binario.
- **Camino completo:**
  - base E ∪ V ∪ «G_zh2» con el conjunto exacto: 1344 conceptos, 335 de «G_zh2», 0 de la Guardia vieja, 0 de
    G_nueva;
  - control estructural: 234 listas y 1211 candidatos, de ellos 417 `sinonimo_explicito` → cumple;
  - lista primaria: 76 nodos y 25 documentos, Δ MRR@5 +0,213 [0,103; 0,314];
  - lista ampliada: 86 nodos y 26 documentos, +0,375 [0,242; 0,494];
  - K_c no truncó ninguna lista.
- **Segundo intento:** rechazado con código 1 («ya existe …: un solo intento»).

### Lo que falta (en este orden)

1. El auditor revisa este commit.
2. Una sesión aislada escribe `g_zh2/declaraciones_ciegas/ciego_gn_zh2.jsonl` con
   `paquete_ciego/INSTRUCCIONES_ESCRITOR_CIEGO_G_ZH2.md`.
3. `python g_zh2/prueba_zh2.py validar_gn_zh2`, que debe salir con código 0. Después, commit y push de las
   declaraciones.
4. `python g_zh2/prueba_zh2.py final_zh2`: una sola vez, unos 12 minutos.

Para reproducir el corpus:
`python ../capa_V/corpus_v.py && python g_nueva/corpus_g_nueva.py && python g_zh2/corpus_g_zh2.py`. Los SHA-256
deben coincidir con `g_zh2/manifiesto_g_zh2.json`.

## Ciclo 3b: `final_zh2` (intento único) y resultado final del Ciclo 3 en los 4 idiomas

### Orden ejecutado (§13.6)

1. **Auditoría en verde** del commit `89f1b3d`, que contiene el protocolo, el corpus, el paquete y los candados.
2. **Declaraciones ciegas** de una sesión aislada nueva:
   - rama `arena/6671c562-memorybiorag`, commit `e107bc3`, que solo añade `ciego_gn_zh2.jsonl`;
   - se trajo únicamente ese archivo, con SHA-256 `b9bcdc60bf66111e026e8b4288f89ddbd61245dfef45d79a899eea719a9d35aa`
     (coincide).
3. **Regeneración de los corpus.** El sandbox se había reiniciado, así que se regeneraron en `/tmp` el corpus del
   Paso 3, G_nueva y G_zh2. Todos los SHA-256 coinciden con `manifiesto_g_nueva.json` (4 idiomas) y con
   `manifiesto_g_zh2.json`. El paquete y los manifiestos regenerados quedaron idénticos a los subidos.
4. **`validar_gn_zh2`: EXIT 0.** Plantillas sin fallos (bridge, juego de 5 y `syn`, como mucho 1 vez cada uno) y
   candados de `syn` en verde:

   | candado | resultado | umbral |
   |---|---|---|
   | (a) términos de 2–3 caracteres | **100 %** (3474 de 2 y 126 de 3) | ≥ 50 % |
   | (b) pares compartidos | **3761** (636 términos compartidos) | ≥ 250 |
   | (c) término más frecuente | **4,75 %** (讽刺, en 19 recuerdos) | ≤ 8 % |

5. **Commit y push solo de las declaraciones** (`fa310d5`), **antes** de medir.
6. **`final_zh2`: EXIT 0**, corrido solo, en 560 s.
   - Comprobaciones previas: los commits de pesos `0356cb4`, manifiesto `89f1b3d`, ciego `fa310d5` y script
     `89f1b3d` están subidos, y las huellas SHA-256 de los 6 sellados y de las bases de control de zh coinciden.
   - Verificación de la base E ∪ V ∪ G_zh2: el conjunto es exacto, con 1744 conceptos, de ellos 400 de G_zh2, 0 de
     la Guardia vieja y 0 de G_nueva.
7. **Desglose informativo** (`g_zh2/desglose_zh2.py`): antes de desglosar reproduce exactamente el intento guardado
   (nodos, criterio y listas).

### Control estructural ciego (antes de leer la verdad o los pesos)

| | G_zh2 | G_nueva zh (Ciclo 3) | umbral |
|---|---|---|---|
| listas del canal 2 (sobre 400 raíces) | 374 | — | — |
| candidatos `sinonimo_explicito` | **2682** | 2 | ≥ 100 |
| candidatos totales | **3779** | — | ≥ 250 |
| truncadas por K_c = 100 | 0 | 0 | — |

**Cumple**, así que se midió.

### Lista primaria G_zh2 → G_zh2

| | valor |
|---|---|
| nodos / documentos | **218 / 65** |
| MRR@5 piso → modelo | 0,332 → 0,853 |
| **Δ MRR@5 [IC95]** | **+0,521 [0,446; 0,596]**: medible y cumple |
| Recall@5 | 0,355 → 0,825 |
| nDCG@5 | 0,308 → 0,811 |

**Lista ampliada** G_zh2 → E ∪ V ∪ G_zh2: 219 nodos / 65 documentos, Δ MRR@5 **+0,532 [0,453; 0,609]**
(0,306 → 0,838).

### Resultado final del Ciclo 3: los 4 idiomas, todos con los mismos pesos congelados (`0356cb4`)

Criterio del §10.2, en la lista primaria: IC95 inferior de Δ MRR@5 > 0, con ≥ 30 nodos y ≥ 10 documentos.

| idioma | conjunto evaluado | nodos/docs | MRR@5 piso → modelo | Δ MRR@5 [IC95] | Recall@5 | nDCG@5 | veredicto |
|---|---|---|---|---|---|---|---|
| es | G_nueva (`c0536f2`) | 98/37 | 0,736 → 0,954 | +0,218 [0,147; 0,289] | 0,719 → 0,896 | 0,661 → 0,895 | pasa |
| en | G_nueva (`c0536f2`) | 180/39 | 0,437 → 0,772 | +0,335 [0,272; 0,401] | 0,465 → 0,787 | 0,394 → 0,721 | pasa |
| ja | G_nueva (`c0536f2`) | 168/40 | 0,772 → 0,973 | +0,201 [0,143; 0,264] | 0,685 → 0,822 | 0,647 → 0,849 | pasa |
| **zh** | **G_zh2 (Ciclo 3b)** | **218/65** | 0,332 → 0,853 | **+0,521 [0,446; 0,596]** | 0,355 → 0,825 | 0,308 → 0,811 | **pasa** |

En la lista ampliada, Δ MRR@5 es: es +0,444 [0,356; 0,539], en +0,338 [0,275; 0,406], ja +0,325 [0,258; 0,396] y
zh +0,532 [0,453; 0,609].

Para trazabilidad, el intento zh sobre G_nueva queda tal cual: 24/13, no medible (`final_g_nueva_zh.json`). No se
borra ni se repite.

**Veredicto, con el §13:** el Ciclo 3 **pasa en los 4 idiomas**:
- es, en y ja en G_nueva;
- zh en el suplemento G_zh2, con los mismos pesos, la misma `rareza_EV`, el mismo criterio y un intento único.

Esto no lleva nada al motor: la exportación sigue pendiente del OK de Dennys.

### Desglose por tipo de arista, zh2 (informativo; `resultados/desglose_final_g_zh2.json`)

**Listas primarias.** De 400 raíces:
- 26 no tienen lista;
- 155 solo tienen negativos (ningún vecino del mismo documento);
- 1 solo tiene positivos;
- **218 son evaluables**.

En G_nueva zh eran 76 sin lista, 238 solo con negativos y 24 evaluables.

**Por tipo del primer vecino verdadero**, lista primaria:

| tipo | nodos | MRR@5 piso → modelo | Δ | Recall@5 | nDCG@5 |
|---|---|---|---|---|---|
| `sinonimo_explicito` | 210 | 0,332 → 0,860 | +0,528 | 0,335 → 0,819 | 0,302 → 0,813 |
| `co_ocurrencia` | 8 | 0,331 → 0,677 | +0,346 | 0,875 → 1,000 | 0,463 → 0,758 |

**Candidatos y top-5** de los nodos evaluables, lista primaria:

| tipo | candidatos (positivos, precisión) | top-5 piso (precisión) | top-5 modelo (precisión) |
|---|---|---|---|
| `sinonimo_explicito` | 1818 (310, 0,171) | 428 (95, **0,222**) | 428 (241, **0,563**) |
| `co_ocurrencia` | 741 (18, 0,024) | 380 (14, 0,037) | 380 (18, 0,047) |

En la lista ampliada, la precisión del top-5 en `sinonimo_explicito` pasa de 0,210 a 0,543, y en `co_ocurrencia` de
0,025 a 0,045. Como comparación, la precisión del top-5 en `sinonimo_explicito` en G_nueva fue: es 0,60 → 0,74,
en 0,31 → 0,51 y ja 0,63 → 0,79.

El control estructural contó 2682 candidatos `sinonimo_explicito` en las 374 listas. El desglose cuenta 1818
porque solo incluye los 218 nodos evaluables.

### Lectura (separando lo verificado [V] de lo deducido [D])

- **[V]** La causa que señaló el auditor era correcta. Con `syn` léxicos de 2–3 caracteres y fragmentos de
  ~186 hanzi, el canal 2 en zh pasó de 2 a 2682 candidatos `sinonimo_explicito` y de 24 a 218 nodos evaluables,
  sin tocar el motor ni los pesos.
- **[V]** El piso de zh2 es el más bajo de los 4 idiomas (MRR@5 0,332). Por eso el Δ es el mayor, aunque el MRR@5
  del modelo (0,853) queda dentro del rango de los otros (0,772–0,973).
- **[D]** Hay muchos `syn` temáticos compartidos entre documentos distintos (讽刺, 报纸, 审查…: precisión de los
  candidatos de 0,171). El orden del canal 2 los mezcla, y las agujas congeladas los separan: la precisión del top-5
  sube de 0,222 a 0,563.
- **Diferencias con las declaraciones de E ∪ V, para que se tengan en cuenta:**
  - **[V]** 282 de los 400 recuerdos de G_zh2 no tienen `dimensiones`. `validar` lo reporta solo como informativo
    y no es un candado; en V zh eran 0. El escritor siguió el contrato en lo exigido, pero no rellenó ese campo
    opcional.
  - **[V]** Las instrucciones de `syn` de G_zh2 son más estrictas que las que produjeron E ∪ V en zh: un 100 % de
    términos de 2–3 caracteres, frente al 64 % de V zh. El modelo se congeló sobre E ∪ V. Que pase con
    declaraciones algo distintas a las de entrenamiento indica [D] que las agujas no dependen de un estilo concreto
    de `syn`.
- **[V]** Ningún archivo sellado cambió, y `core/` y `tests/` están igual que en `0356cb4`.

### Cómo reproducir

```
cd paso3_agujas
python capa_V/corpus_v.py && python ciclo_3/g_nueva/corpus_g_nueva.py && python ciclo_3/g_zh2/corpus_g_zh2.py
python ciclo_3/g_zh2/prueba_zh2.py validar_gn_zh2   # EXIT 0
python ciclo_3/g_zh2/prueba_zh2.py final_zh2        # ya gastado: se niega porque el resultado existe en git
python ciclo_3/g_zh2/desglose_zh2.py                # informativo; exige reproducir exactamente lo guardado
```

Los SHA-256 tienen que coincidir con los manifiestos.
