# Cierre del banco provocado de rutas episódicas

**Desarrollo y sello válidos; ambos superaron sus criterios congelados.** Según el operador, cada partición se ejecutó una sola vez, con los mismos scripts congelados y sobre una copia desechable de la base real del dueño. La verificación de este cierre se hizo sobre los conteos agregados informados, sin repetir corridas ni inspeccionar episodios.

## Resultados y comprobación independiente

| Criterio o conteo | Desarrollo | Sello |
|---|---:|---:|
| Sorteados | 80 | 120 |
| Admitidos (mínimo) | 71 (54) | 111 (81) |
| Admitidos evaluables con contexto, C (mínimo) | 71 (45) | 111 (68) |
| Promociones aprendidas (mínimo) | 47 (36) | 78 (56) |
| Rescates exclusivos (mínimo) | 47 (27) | 78 (42) |
| Rescates revocados / exclusivos | 47/47 | 78/78 |
| Negativos prohibidos / evaluados | 0/71 | 0/111 |
| Negativos con sugerencias | 0 | 0 |
| Deriva base / comparaciones | 0/284 | 0/444 |
| Deriva de campos / IDs / orden | 0 / 0 / 0 | 0 / 0 / 0 |
| Reformulación: llegó a `sueno` / admitidos; promociones | 71/71; 0 | 110/111; 0 |
| Sin acción: llegó a `sueno` / admitidos; promociones | 71/71; 0 | 110/111; 0 |
| Revocación previa: llegó a `sueno` / aprendidas; promociones | 47/47; 0 | 77/78; 0 |
| Promociones a otro destino | 0 | 0 |
| Admitidos no evaluables / violaciones en no evaluables | 0 / 0 | 0 / 0 |
| Errores técnicos (máximo) | 0 (3) | 0 (3) |
| Frenadas por guardas | 24/71 (33,8 %) | 32/111 (28,8 %) |
| Reverificaciones fallidas en el brazo de enseñanza | 0 | 1 |

- **Admisión y contexto:** aplicando `floor(N × 18 × 3 / (20 × 4))` a 80 y 120 se obtienen mínimos de 54 y 81. `ceil(5 × mínimo de admisión / 6)` da 45 y 68. Ambos brazos excedieron ambos mínimos. El filtro inicial también cuadra: `80 = 71 + 6 + 3` y `120 = 111 + 5 + 4` (admitidos + enseñanza ausente + fallo en base).
- **Promociones y rescates:** `ceil(C/2)` da 36 y 56; `ceil(3C/8)` da 27 y 42. Las 47 y 78 promociones y sus respectivos rescates excedieron ambos pisos. Todos los rescates se revocaron.
- **Controles e invariancia observada:** hubo un negativo por admitido y cuatro comparaciones de base por admitido (`4 × 71 = 284`; `4 × 111 = 444`), sin deriva ni negativos prohibidos. Los tres controles llegaron a `sueno` en ambas particiones, aunque no en todos los casos del sello; no registraron promociones indebidas. Con cero errores técnicos, se cumplen las condiciones de validez y superación sin depender de las banderas del ejecutor.
- **Embudo del brazo de enseñanza:** `47 + 24 + 0 = 71` y `78 + 32 + 1 = 111` (aprendidas + frenadas por guardas + reverificaciones fallidas). La única reverificación fallida del sello fue por enseñanza ausente.

## Límites

- Es un banco **provocado**, no evidencia de uso diario. El compañero de `vincular` se eligió por una regla mecánica fija; no fue un agente el que decidió qué señal dar.
- Se evaluó un solo corpus técnico en español, con dominios personales y espirituales excluidos. No se validaron otros idiomas ni se puede generalizar a otros corpus.
- No sabemos por qué las guardas frenaron aproximadamente entre el 29 % y el 34 %: el contador no distingue qué guarda actuó.
- En sello faltó una llegada a `sueno` en reformulación (110/111), una sin acción (110/111) y una con revocación previa (77/78). En desarrollo llegaron todos en los tres controles. Cero promociones en esos controles no implica cobertura completa en sello.
- Se evaluó la señal de `vincular` seguida de `sueno`, no la señal explícita `confirmar_ruta`. El resultado no establece utilidad diaria, superioridad frente a otros motores ni aptitud para producción.

## Estado y siguiente paso

El PR #57 sigue sin fusionarse. El siguiente paso es **prerregistrar** la señal explícita de [confirmación de ruta por MCP](DISENO_CONFIRMAR_RUTA_MCP.md). Este cierre no modifica umbrales ni autoriza activación o publicación en Stable. Véase la [bitácora de decisiones](BITACORA_DECISIONES_MEMORIA.md).
