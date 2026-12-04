# Paso 4, Fase 4A.2: código congelado (antes de correr ningún brazo)

**Protocolo:** `PROTOCOLO_PASO4.md` v1.3 (commit previo `5aadbb3`). **No se ha corrido ningún brazo** y no se ha leído
ninguna métrica de entrenamiento, de Validación, de la Guardia J1 ni de J2. No se tocan `core/`, `tests/` ni
`paso3_agujas/`; `core/memory/neurona.py` solo se importa (molde, solo lectura).

## Huellas SHA-256 del código congelado

| archivo | qué hace | SHA-256 |
|---|---|---|
| `simulacion_p4.py` | datos (25 entradas con máscara, en orden del ancla), modelo residual, rangos sobre `mostrados`, `_meter`, `_evaluar_y_decidir`, `_calibrar`, ListNet (`_paso`), (5,20)-ES, simulación del §8 y corridas de brazos (Fase 4A.3) | `d25e59f67bca09b96a607b777415c56a9b6cf655b8381a926af9e6038bad52f2` |
| `seleccion_p4.py` | regla del §9 en Validación (Fase 4A.3) | `b34c46002ddf953d443d64f058a9333e340c035197e21cbf2b04662017cd1721` |
| `veredicto_p4.py` | examen J1 en `D`, `M_D`, Guardia J1, J2, J2(D) y A1–A9 (Fase 4A.4, **solo con luz verde aparte**) | `376cff241d81920d948a93d5333c6ed9ee71602aaae8da51af77ad176e81fdff` |
| `examen_j1.py` (sellado en 4A.1, se importa) | generador del examen, rasgos con máscara, indicadores | `74d4673fa22929f51d1ab00b229262c00570277a4f073b1ace0f72debe1cb8f4` |
| `mundos.py` (sellado en 4A.1, se importa) | rutas y partición de los mundos | `4889e5c8d174b3e01fc7281724b88a30ceedc4eb94393173a68898a30fc4289f` |
| `core/memory/neurona.py` (molde, solo lectura) | `_cfg()` y `_sano` se importan; el resto se replica | `da5943dab2d32c512c303a8fe8e3ab78cb01a8e87bcf180dbfdfc0f1eb38abe7` |

Cada corrida, la selección y el veredicto guardan estas huellas en su json. La selección exige que las 96 corridas
compartan las mismas.

## Cómo se ata el código al protocolo y al molde

- **Constantes:** `simulacion_p4.py` exige al importar que sus constantes coincidan con `neurona._cfg()`: 8 nodos,
  7 preguntas, 1200/300, 150/40, 30 pasos, lr 0,03, L2 1e-3, PACIENCIA 12, despertar 150, `tope_nodo` 4,
  `tol_campeon` 1 y 3 s.
- **Huellas heredadas (§0)**, comprobadas al cargar: pesos `92a5caf9b4f35bd2…`, rareza `d903258848822eb1…`,
  `ciclo3.py` `c8346fd20bf5305e…` y `unidades3.py` `a448dc98dbffe855…`. También se exige que las bases W/D y los
  exámenes sean los sellados.
- **Exactitud del rango:** el puesto de B se calcula de forma vectorizada sobre `mostrados` (≤ 2
  `sinonimo_explicito`, manual arriba, corte en 5). Al cargar, se exige que coincida con `examen_j1.puesto_servido`
  para el ancla en todas las preguntas.
- **Nacimiento en cero exacto:** antes de cada corrida, un assert comprueba que el retador recién nacido ordena
  igual que el ancla en todas las preguntas.
- **Sin métricas de Guardia en 4A.3:** las corridas guardan el estado final (campeón, ε y memorias finales), los
  rangos de Validación y los conteos del ciclo. Ninguna cifra de la Guardia J1.
- **Candados de intento único:** cada `brazo × semilla × idioma`, la selección y el veredicto se niegan a correr si
  su resultado ya existe en disco o en la historia de git. Un resultado solo se escribe al terminar (`.tmp` y luego
  `os.replace`).

## Fase 4A.1b: ensayo en seco (sin mirar cifras) [V]

Registro: `resultados/seco_4A1b.json`.

| ensayo | qué comprueba | resultado |
|---|---|---|
| `simulacion_p4.py seco zh 40` | rango vectorizado == `C.mostrados` con θ al azar, con H ∈ {0, 6, 12, 24} y ε ∈ {0; 0,5} (400 preguntas); gradiente analítico == diferencias finitas (H = 6); los 8 brazos corren 40 rondas recortadas, el entrenamiento se ejecuta y mueve al retador, y el estado final es sano | OK; ronda más lenta: G24 0,08 s, E24 0,55 s |
| `seleccion_p4.py seco` | la regla del §9 completa sobre 96 corridas falsas (rangos sorteados) | OK |
| `veredicto_p4.py seco zh 40 30` | examen J1 en `D` con 40 B (en `/tmp`), `M_D`, Guardia J1, J2, J2-G, J2(D), estabilidad, A4, A5, A8 y lectura, con **verdades falsas** (documentos y respuestas sorteados) | OK |

En seco no se imprimió ni se guardó ninguna métrica: los ensayos solo devuelven OK, tiempos y tamaños.

## Mundos tras el reinicio del entorno

El entorno se reinició y borró `/tmp`. Para la 4A.2 y la 4A.3 se regeneraron los corpus y se reconstruyeron los
mundos con `mundos.py`, que exige reproducir exactamente lo sellado.
- W zh, W ja y D zh: reconstruidos con verificación OK y el mismo SHA-256 de la base. W es y W en se están
  reconstruyendo, con las mismas exigencias.
- `mundos.py` reescribe `resultados/mundo_*.json` solo con los tiempos de reloj nuevos (`t_*`). Esos cambios se
  descartan (`git checkout`), así que los json sellados no cambian.
- Regenerar los corpus no cambió ningún archivo de `paso3_agujas/`.

## Qué sigue

- **Fase 4A.3:** `python simulacion_p4.py correr <l>` para es, en, zh y ja (8 brazos × 3 semillas), y después
  `python seleccion_p4.py elegir`. Commit, informe y reporte al auditor.
- **Fase 4A.4** (`veredicto_p4.py examen_D <l>` y `veredicto_p4.py veredicto`): no se ejecuta sin luz verde aparte.
