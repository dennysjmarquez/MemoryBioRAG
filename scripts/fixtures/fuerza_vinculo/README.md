# Protocolo congelado antes de correr

Dos episodios sintéticos nuevos, ambos de sesión. El primero repite el par de
palabras compartidas en los distractores para intentar quitar señal léxica. El
segundo reserva cuatro plazas manuales, dejando la fuente protegida competir
por el quinto puesto contra el nacimiento. No retocar los textos tras ver resultados.

- Validez: mismo enlace nuevo tipado, grafo previo intacto, raíz aislada y misma
  política con máximo 3 llamadas. Cualquier excepción invalida la corrida.
- Cobertura: informar si se observan agujas todas cero, peso bajo el tope y
  gold histórico exactamente quinto. Si faltan, no dar esa comprobación por cumplida.
- Protección: cero pérdidas de pistas gold visibles históricamente. Informar
  pérdidas de fuente aparte; ninguna mejora neta puede compensarlas.
- Utilidad: contar solo concepto fuente con el fragmento esperado; exigir al
  menos una ganancia pareada y cero pérdidas de fuente para evidencia favorable
  en estos casos. No generalizar fuera de esta fixture ni cambiar producción.

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --fixture scripts/fixtures/fuerza_vinculo/confirmacion.json --json /tmp/fuerza-confirmacion.json
```

## Segundo lote congelado: comunicaciones

`comunicaciones.json` aplica el mismo criterio. Melvara usa cuatro enlaces
manuales sin marcadores y un gold automático preexistente: el nacimiento de
comunicaciones queda bajo .50 en el control. Vardena intenta producir señal
no nula sin tope con vocabulario compartido y términos propios recurrentes.
Registrar si ambas condiciones se cumplen, sin ajustar la fixture tras correr.

## Sombra de preservación de vecinos

Rejugar `comunicaciones.json` y congelar `sombra_plazas_libres.json` antes de
correr. Tevrana es un control derivado de Vardena con tres competidores, no una
validación independiente. Seleccionar el peso neuronal solo si en **ambos**
extremos se conserva el conjunto histórico visible. Exigir conservar Melvara,
mostrar explícitamente qué ocurre con Vardena y comprobar si queda una ganancia
con plazas libres. No usar gold al decidir. No aplicar la regla en producción.

## Presupuesto y secuencia (congelado)

`--sombra --fixture scripts/fixtures/fuerza_vinculo/sombra_presupuesto.json`
comprueba una posible pérdida por orden (Maldria), un episodio nuevo sin
saturación de plazas (Serquena) y cuatro nacimientos por comunicaciones
(Ulmeria). Evaluar la secuencia como comparación de lotes completos, no como
simulación de una decisión incremental por enlace. Informar coste diagnóstico
de cada nacimiento y del renderizado en ambos brazos; una sola ejecución no
establece un presupuesto de producción. Exigir cero pérdidas de fuente y al
menos una ganancia; si Maldria no produce competencia por el presupuesto, la
cobertura de ese riesgo queda pendiente, sin retocar el caso.

## Pistas sin marcador explícito

`sombra_natural.json`: regla congelada de seguimiento, última palabra de al menos
cinco letras en el resumen. Dos episodios sintéticos con prosa y referencias
nombradas, no política universal. Comparar histórico, neuronal e incremental
con el mismo máximo de tres llamadas. Exigir cero pérdidas de fuente y alguna
ganancia; no retocar al ver resultados. Esta fixture no prueba acumulación.

## Veto y secuencia sin marcadores

`sombra_natural_secuencia.json` adapta los mecanismos de Maldria y Ulmeria
con otros identificadores y resúmenes en prosa. No son casos independientes.
Congelar antes de correr. Comparar la política incremental al histórico
completo, informar si hay veto por presupuesto y si hay alguna ganancia neta
sin pérdidas de fuente. No ajustar los textos después de observar resultados.

## Política de referencias (repetición diagnóstica)

`sombra_referencias.json` conserva los cuatro casos en prosa ya observados y
cambia solo la política, igual en los tres brazos: seguir referencias nombradas
a documentos. Exigir conservar Valdoria e Ildavia y permitir al menos un
rescate que el histórico no consiga. El resultado no es confirmatorio ni
cubre referencias indirectas, otros idiomas o falsos patrones documentales.

## Validación nueva de referencias

`validacion_referencias.json`: episodios inéditos directos (cinco nacimientos),
indirectos y ambiguos. No cambiar la política congelada. Comparar contra la
secuencia histórica completa, con máximo tres llamadas por caso. Exigir cero
pérdidas de fuentes históricas y al menos un rescate nuevo. Registrar aparte
si se alcanza la referencia indirecta, si el patrón ambiguo consume una llamada
irrelevante y si hay divergencia con varios pesos aceptados. Pasar el conteo de
fuentes no exonera esos límites ni autoriza integración.

## Resolución contra títulos (diagnóstico)

`sombra_documentos.json` repite Belmora y Eldavia. Congelar antes de ejecutar.
Reconocer menciones directas o «bajo el nombre», pero solo seguir una referencia
si coincide con exactamente un título entre nodos activos; no consultar gold.
Exigir rescate en Belmora y preservar Eldavia sin gastar una llamada en
`provisional`. Este diseño usa toda la fixture para armar el catálogo y no
constituye una implementación ni una medición de coste en producción.

## Validación inédita del catálogo

`validacion_documentos.json`: un título duplicado (abstenerse de seguirlo),
una ficha con título único (recuperar el fragmento si se vuelve visible) y
un encabezado fuera del vocabulario (informar omisión). Medir la construcción
local una vez por fixture, no extrapolar a producción. Las tres ramas reciben
el mismo catálogo. No modificar el resolver tras observar los casos.
