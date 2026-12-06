# Paso 4: cierre (R2, ancla congelada sola) sin ejecutar la Fase 4A.4

**Decisión del dueño (Dennys), 2026-12:** el Paso 4 se cierra con el resultado **R2**: la Neurona Sináptica Estrella
(canal 2) queda como el **ancla congelada del Ciclo 3, sola, sin retador residual**. La Fase 4A.4 (veredicto del §12)
**no se ejecuta**.

## Por qué ya no hace falta la 4A.4

1. **La selección de la 4A.3 dejó G0** (`RESULTADOS_FASE_4A3.md`, `resultados/seleccion_validacion.json`).
   - Ningún brazo con capa oculta ni con ES cumplió los cuatro criterios del §9. G6, G12 y E12 superaban 1–3, pero
     disparaban el detector de memorización de 2 a 5 veces más que G0. `NOTA_AUDITORIA_4A3.md` confirma que contar
     por episodios no cambia el resultado.
   - Lo que ganaban era mínimo: +0,001 a +0,002 de MRR@5 en Validación, unas 100 veces menos que el Ciclo 3.
2. **R1 era imposible.** Con G0 y la semilla 2711, en es, en y zh termina sin campeón (lo servido es exactamente el
   ancla). Solo en ja serviría un campeón (ε = 0,5). R1 exige un aporte en los 4 idiomas (A1). Por eso la 4A.4 solo
   podía acabar en R2: ejecutarla no cambiaba la decisión.
3. **R2 ya está en producción:**
   - **Estrella C3:** el ancla congelada ordena los vecinos del canal 2 en el MCP desde `7ce08f2` y está activa por
     defecto (`BIORAG_CANAL2_MODO=ancla_c3`). Lo describe el `README.md` de esta carpeta.
   - **Neurona asociativa:** «Fuerza de vínculo» ya está cableada (`425cdd3`) y decide el peso de nacimiento de las
     coocurrencias nuevas al consolidar.
4. **Se conserva el material reservado.** Como la 4A.4 no se ejecuta, la Guardia J1, J2, J2(D) y la puerta A7 nunca se
   abrieron. Siguen sin gastar para un ciclo futuro que tenga un protocolo propio.

## Qué queda congelado

| qué | dónde | estado |
|---|---|---|
| Protocolo v1.3 | `PROTOCOLO_PASO4.md` (`5aadbb3`) | sin cambios |
| Exámenes J1 v1.2 (es, en, zh, ja) | `examen/examen_j1_*.json.gz` (`94792e4`) | sellados; Guardia sin abrir |
| Código de la simulación, la selección y el veredicto | `CONGELADO_4A2.md` (`3f2acc2`) | congelado; `veredicto_p4.py` nunca se ejecutó en real (solo el ensayo en seco con verdades falsas) |
| 96 corridas y selección | `resultados/brazos/`, `resultados/seleccion_validacion.json` (`1c026d3`) | candado de intento único |
| Modelo servido | `paso3_agujas/ciclo_3/pesos_congelados_ciclo3.json` | ancla lineal de 17 entradas, ε = 0 |

## Lo que se aprendió

- **El ancla lineal se lleva casi toda la señal aprendible.** Con las 25 entradas (17 rasgos con máscara + 8
  indicadores) y Estudio de 370 a 732 preguntas por idioma, un retador no lineal encima del ancla apenas encuentra
  algo que aprender. Lo poco que encuentra coincide con más disparos de memorización. Es una interpretación [D].
- **Gradiente o ES es indiferente** en este problema: ningún E_H difiere de su G_H (todos los IC95 contienen el 0).
- **El escudo funcionó:** el examen sin etiquetas, el detector `memoriza`, la triple puerta de `_calibrar` y la
  selección en un tercer grupo impidieron servir un retador que memorizaba. No hubo divergencias numéricas. La ronda
  más lenta tardó 1,01 s, dentro del presupuesto de 3 s.

## Si algún día se reabre

Para mejorar el canal 2 harían falta **otras entradas**, no otro modelo sobre las mismas 25: por ejemplo, señales que
dependan de la pregunta o los experimentos de pista opcional que ya existen en el repositorio. Cualquier intento
necesita un protocolo nuevo fijado antes de medir.
- Puede usar la Guardia J1 y J2, que siguen sin abrir, como prueba única.
- No puede reutilizar Validación para seleccionar de nuevo, porque ya se usó en la 4A.3.

La prueba sintética de integración que plantea `NOTA_AUDITORIA_4A3.md` es un control del motor, independiente de
este cierre.
