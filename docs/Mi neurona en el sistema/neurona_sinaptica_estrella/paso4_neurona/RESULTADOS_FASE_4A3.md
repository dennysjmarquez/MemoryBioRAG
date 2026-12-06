# Paso 4, Fase 4A.3: 96 corridas y selección en Validación (§9)

**Protocolo:** `PROTOCOLO_PASO4.md` v1.3 (`5aadbb3`). **Código congelado:** `3f2acc2` (`CONGELADO_4A2.md`).
**Exámenes:** J1 v1.2 sellados (`94792e4`).

**No se abrieron** la Guardia J1 como métrica, J2, J2(D), A7 ni el examen en `D`. Las corridas guardan de la Guardia
solo los ids de su memoria final, sin ninguna cifra. Se ejecutó cada corrida una sola vez y la selección una sola
vez, con candado.

Datos: `resultados/brazos/<idioma>/<brazo>_s<semilla>.json` (96 archivos) y
`resultados/seleccion_validacion.json`. Todas las cifras de este informe salen de esos json.

## 1. Ejecución [V]

- **Mundos:** tras el reinicio del entorno se reconstruyeron W es, en, zh y ja, y D zh, con `mundos.py`. Todos
  verificados contra lo sellado (mismo SHA-256 de la base y mismos recuerdos: es 1751, en 1661, zh 1744 y ja 1744).
  Los `resultados/mundo_*.json` solo cambiaban en los tiempos de reloj (`t_*`) y se restauraron sin cambios.
- **Corridas:** `PYTHONHASHSEED=0 python simulacion_p4.py correr <l>` en zh, ja, es y en, en ese orden. Las 96
  corridas terminaron con EXIT 0.
- **Huellas:** las 96 comparten las huellas de código de `3f2acc2`; `seleccion_p4.py` exige que coincidan.
- **Tiempo:** la ronda evaluada más lenta tardó **1,01 s** (E24 zh), dentro del presupuesto de ≤ 3 s. La corrida
  más larga tardó 21,2 s (E24 ja, semilla 2713).
- **Estabilidad numérica:** 0 divergencias en las 96 corridas.

## 2. Selección §9 [V]

Preguntas de Validación: es 159, en 224, zh 235 y ja 201. `Δ` = MRR@5(X) − MRR@5(G0), con la agregación v1.3
(emparejado por semilla, media de las semillas, media de cada idioma y luego de los 4). IC95 por bootstrap por
documento de B (2000 remuestreos, semilla 2711).

| brazo | Δ conjunto | IC95 | Δ es | Δ en | Δ zh | Δ ja | Δ por semilla (2711/2712/2713) | memoriza (G0 = 42) | criterios cumplidos | ¿reemplaza a G0? |
|---|---|---|---|---|---|---|---|---|---|---|
| G6 | +0,00110 | [+0,00007; +0,00227] | 0 | +0,00149 | +0,00137 | +0,00152 | +0,00105 / +0,00136 / +0,00088 | 175 | 1, 2, 3 | **no** (falla 4) |
| G12 | +0,00209 | [+0,00049; +0,00409] | 0 | 0 | +0,00759 | +0,00077 | +0,00152 / +0,00102 / +0,00374 | 223 | 1, 2, 3 | **no** (falla 4) |
| G24 | +0,00049 | [−0,00035; +0,00142] | 0 | 0 | +0,00163 | +0,00033 | +0,00043 / +0,00008 / +0,00097 | 252 | 2, 3 | **no** |
| E0 | 0 | [0; 0] | 0 | 0 | 0 | 0 | 0 / 0 / 0 | 24 | 2, 4 | **no** |
| E6 | +0,00080 | [−0,00009; +0,00191] | +0,00070 | 0 | +0,00248 | 0 | +0,00071 / +0,00142 / +0,00026 | 93 | 2, 3 | **no** |
| E12 | +0,00130 | [+0,00019; +0,00266] | +0,00035 | 0 | +0,00118 | +0,00365 | +0,00176 / +0,00062 / +0,00151 | 85 | 1, 2, 3 | **no** (falla 4) |
| E24 | +0,00064 | [−0,00038; +0,00179] | +0,00035 | −0,00074 | +0,00213 | +0,00083 | +0,00088 / −0,00020 / +0,00124 | 104 | — | **no** |

Criterios: 1 = IC95 inferior conjunto > 0; 2 = Δ ≥ 0 en cada idioma; 3 = Δ > 0 en cada semilla; 4 = `memoriza`(X) ≤
`memoriza`(G0).

**Resultado de la regla: ningún brazo es apto. Queda G0** (`elegido: G0`). Semilla servida: 2711 en los 4 idiomas.
G0 tiene H = 0 y nace en cero exacto, y su entrenamiento no usa azar, así que sus 3 semillas son idénticas (mismo
MRR@5 en Validación). Al empatar las 3, la regla toma la menor.

**MRR@5 de Validación de lo servido** (media de las 3 semillas):

| brazo | es | en | zh | ja |
|---|---|---|---|---|
| G0 | 0,3290 | 0,3136 | 0,2600 | 0,4027 |
| G6 | 0,3290 | 0,3151 | 0,2614 | 0,4043 |
| G12 | 0,3290 | 0,3136 | 0,2676 | 0,4035 |
| G24 | 0,3290 | 0,3136 | 0,2616 | 0,4031 |
| E0 | 0,3290 | 0,3136 | 0,2600 | 0,4027 |
| E6 | 0,3297 | 0,3136 | 0,2625 | 0,4027 |
| E12 | 0,3294 | 0,3136 | 0,2612 | 0,4064 |
| E24 | 0,3294 | 0,3129 | 0,2621 | 0,4036 |

**Comparaciones informativas que pide el §9:**
- **¿H > 0 aporta sobre H = 0?** G6 y G12 tienen un IC95 por encima de 0, pero el efecto es minúsculo: +0,001 y
  +0,002 de MRR@5, unas 100 veces menos que las ganancias del Ciclo 3, de +0,2 a +0,5. Además, disparan el detector
  de memorización 4 y 5 veces más que G0 (175 y 223 frente a 42). La regla, fijada antes de correr, no los deja pasar.
- **¿ES o gradiente?** Ningún E_H difiere de su G_H:

| comparación | Δ conjunto | IC95 |
|---|---|---|
| E0 − G0 | 0 | [0; 0] |
| E6 − G6 | −0,00030 | [−0,00165; +0,00094] |
| E12 − G12 | −0,00080 | [−0,00270; +0,00103] |
| E24 − G24 | +0,00015 | [−0,00105; +0,00134] |

## 3. Resumen operativo del ciclo (suma de las 3 semillas; sin métricas de la Guardia) [V]

| brazo | ascensos (es/en/zh/ja) | retiros | memoriza = reinicios | con campeón al final (de 3) | ε servidos al final |
|---|---|---|---|---|---|
| G0 | 12 / 0 / 9 / 6 | 3 / 0 / 6 / 3 | 3 / 30 / 6 / 3 | 0 / 0 / 0 / **3** | ja: 0,5 ×3 |
| G6 | 10 / 2 / 9 / 15 | 6 / 0 / 5 / 3 | 60 / 26 / 44 / 45 | 0 / 1 / 3 / 3 | en 1; zh 0,2, 0,5, 1; ja 2, 1, 1 |
| G12 | 5 / 2 / 10 / 18 | 5 / 1 / 2 / 4 | 53 / 38 / 53 / 79 | 0 / 1 / 3 / 3 | en 1; zh 0,5, 1, 0,5; ja 2, 1, 1 |
| G24 | 8 / 0 / 10 / 7 | 5 / 0 / 3 / 0 | 76 / 29 / 50 / 97 | 0 / 0 / 3 / 3 | zh 1, 1, 0,5; ja 2, 1, 1 |
| E0 | 6 / 4 / 5 / 3 | 0 / 4 / 3 / 3 | 0 / 0 / 0 / 24 | 2 / 0 / 0 / 0 | es 0,05, 0,1 |
| E6 | 10 / 7 / 11 / 5 | 5 / 4 / 1 / 2 | 44 / 2 / 1 / 46 | 2 / 0 / 2 / 2 | es 0,1, 0,5; zh 0,5 ×2; ja 0,5, 0,2 |
| E12 | 9 / 4 / 17 / 5 | 6 / 3 / 3 / 1 | 23 / 0 / 0 / 62 | 1 / 0 / 1 / 3 | es 0,2; zh 0,5; ja 0,2 ×3 |
| E24 | 10 / 9 / 19 / 10 | 3 / 5 / 3 / 5 | 37 / 3 / 1 / 63 | 2 / 1 / 2 / 2 | es 0,5 ×2; en 1; zh 1, 0,5; ja 0,5 ×2 |

Rondas evaluadas por corrida: es 35, en 51, zh 54 y ja 67. Veto del campeón: 5 casos en total (E6 es 1, E24 zh 2,
G6 zh 2).

**Lectura:**
1. **El escudo funcionó como estaba diseñado.** Los brazos con capa oculta ascienden a menudo con un margen en
   Estudio, pero el detector de memorización los reinicia muchas veces. Lo que sobrevive en Validación apenas mueve
   el MRR@5 (≤ 0,008 en un idioma, ≤ 0,002 en el conjunto).
2. **Hay muy poca señal por aprender encima del ancla.** Con las 25 entradas (17 rasgos con máscara + 8 indicadores)
   y el tamaño de Estudio de cada idioma, el ancla lineal del Ciclo 3 parece haberse llevado casi toda la señal
   aprendible. Esto concuerda con lo visto en el Ciclo 3 (rasgos lineales suficientes) y con el Paso 3 (agujas que no
   aportan). Es una interpretación [D], no algo medido.
3. **G0 en ja** termina con campeón (ε = 0,5) en las 3 semillas. Es lo único que la configuración elegida serviría
   distinto del ancla, y solo en ja. En es, en y zh, G0 termina sin campeón: lo servido es el ancla.

## 4. Qué implica para la Fase 4A.4 (no ejecutada)

La configuración que pasaría al veredicto (§12) es **G0, semilla 2711**: en ja, un campeón con ε = 0,5; en es, en y
zh, el ancla sola.
- **A1:** con 3 idiomas sin campeón, es casi seguro que no pase en los 4 idiomas. El protocolo lo anticipa: «A2–A9
  en verde pero A1 en rojo, o ningún ascenso → R2: ancla congelada sola». Es una previsión [D]. No se ha medido nada
  de la Guardia ni de J2.
- **Qué se haría en 4A.4, solo con luz verde aparte:** `veredicto_p4.py examen_D <l>` ×4 (necesita reconstruir D es,
  D en y D ja) y después `veredicto_p4.py veredicto`, una sola vez.
- **Alternativa que dejo al auditor:** declarar R2 por la regla del §9 sin consumir la Guardia J1 ni J2, y guardarlas
  para un ciclo futuro. Esto requeriría su decisión expresa, porque el protocolo prevé ejecutar la 4A.4 de todos
  modos.

## 5. Estado

- `core/`, `tests/`, `paso3_agujas/`, los exámenes sellados y los `mundo_*.json` sellados están sin cambios
  (verificado con `git diff`).
- No se tocó `neurona.py`.
- No se ejecutó ningún comando de 4A.4.
