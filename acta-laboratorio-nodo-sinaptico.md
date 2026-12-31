# Acta del laboratorio: nodo sináptico

Ensayo en SQLite sintético, no en la base del usuario ni en el MCP de producción.

| Caso | Modo de creación | Repetición controlada (tope: 3 `recordar` por brazo) |
|---|---|---|
| Bahía | Puente configurado a mano | 1 `recordar` con lector vs. 2 sin lector; 0 lecturas adicionales; destino correcto en ambos. |
| Llanura | Captura automática vía `feedback` sobre declaración de Athena | 1 `recordar` con lector vs. 2 sin lector; 0 lecturas adicionales; destino correcto en ambos. |

## Llanura: captura y reutilización

Athena declaró `imán` como pista de `riego_llanura_imán` y `nos quedamos cortos de piezas de recambio` → `faltantes de repuestos` como puente de intención. El servidor verificó la evidencia registrada; no dedujo la equivalencia por sí solo. El campeón confirmado fue `inventario_llanura_imán`, y la ruta quedó en `guardada_en_observacion`.

En la primera prueba de reutilización se mantuvieron las expresiones del lado de entrada del puente: todavía no se había probado el lado inverso. El lector aportó el campeón en el primer `recordar` y se abstuvo en el negativo de riego y en la pregunta sin señal de atracción. En la repetición controlada, el brazo apagado tomó «imán» de los resultados de la primera ronda y recuperó el campeón con `Llanura inventario faltantes de repuestos imán` en la segunda. No fue una prueba ciega: el campeón ya era conocido.

## Prueba posterior: lado «faltantes de repuestos»

Consulta: «En Llanura, para detectar faltantes de repuestos, ¿qué usamos para separar las piezas por atracción?».

En ambos brazos el campeón salió primero por búsqueda normal y `aporte_ruta` quedó vacío. La consulta comprueba que no se duplicó el resultado; **no permite observar una recuperación exclusiva del atajo ni atribuirle ahorro en el lado alternativo**.

El SHA-256 del script congelado se verificó antes de ejecutar. Cada comparación partió de copias idénticas; los resultados ordinarios iniciales coincidieron y la base original, incluida la ruta guardada, quedó intacta. Promoción, caducidad y competencia entre rutas quedan fuera del corte.
