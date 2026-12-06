# Piloto exploratorio: Fuerza de vínculo y recuperación por MCP

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --json /tmp/qa-fuerza-mcp.json
```

Un episodio sintético en español, repetido para separar la ruta de sesión de la
ruta de comunicaciones. Las copias parten de la misma base temporal con cinco
vecinos competidores preexistentes; se ejecuta la fase real de nacimiento de
co-ocurrencia sobre entradas controladas, no todo el pipeline de consolidación.
Por brazo se comprueba que nace exactamente el mismo enlace tipado y que los
pesos preexistentes no cambian. La lectura posterior usa MCP stdio y C3 fijo.

| Ruta | Peso histórico → neuronal | Pista top‑5 | Fuente recuperada | Llamadas |
|---|---|---|---|---|
| Sesión | .50 → .90 | sí → sí | sí → sí | 2 → 2 |
| Comunicaciones | .40 → .90 | no → sí | no → sí | 3 → 2 |

El control de sesión conserva su acierto protegido. En comunicaciones la pista
entra primera y desplaza una nota distractora. En ambos brazos la política sigue
los marcadores explícitos del resumen en orden de C3, hasta dos veces tras la
consulta inicial. La traza identifica cada pista seguida, los resultados y la
fuente verificada por concepto y fragmento. No genera ni verifica una respuesta
final ni mide latencia o coste monetario. Ambos pesos neuronales llegan al tope:
no se estima aquí la distribución ni el comportamiento sin señal.

No son dos episodios independientes ni un resultado confirmatorio. La sonda
rápida del QA por defecto y el gate de 921 casos siguen separados de este piloto.
El siguiente paso es congelar episodios nuevos, incluyendo controles sin señal y
casos protegidos con competencia real por el último puesto, antes de medir
confirmación; una pérdida protegida no se compensa con ganancias agregadas.

## Primera corrida con casos congelados

[Protocolo y reproducción](../scripts/fixtures/fuerza_vinculo/README.md) fijados
antes de correr (`831a295`). [Trazas completas](../scripts/fixtures/fuerza_vinculo/resultado.json).

| Caso de sesión | Agujas | Peso histórico → neuronal | Puesto de la pista gold | Fuente | Llamadas |
|---|---|---|---|---|---|
| Liravia | 5 ceros | .500 → .634 | 1 → 1 | sí → sí | 2 → 2 |
| Ordelia | 5 ceros | .500 → .634 | fuera → fuera | no → no | 3 → 3 |

Mismos nacimientos tipados y pesos preexistentes intactos; sin cruces de .50,
saturación ni entradas o salidas de top‑5. La neurona **sí cambia el peso con
las cinco agujas a cero**: .634 no es un fallback al histórico. No se observó
una ganancia de fuente (ni pérdidas; 1/2 en cada brazo, cinco llamadas en cada
uno). La cobertura del quinto puesto **no se cumplió**: Ordelia no empezó con
su gold visible en el control. Liravia conserva su acierto en el primer puesto,
lo que no sustituye la protección cerca del corte. Ningún caso fue retocado.

La validación no confirma mejora bajo los criterios congelados. El resultado
previo de comunicaciones sigue siendo exploratorio; esta corrida solo cubre
sesión. Para otra corrida hará falta una fixture nueva que cubra el quinto
puesto con un acierto histórico verificable, comunicaciones y señal no nula
sin saturación. No se cambió configuración, producción, README principal ni
ilustración; tampoco se ejecutó el gate canónico.

## Segundo lote congelado: comunicaciones

Fixture y protocolo congelados en `0d4f6b2`. [Trazas completas](../scripts/fixtures/fuerza_vinculo/resultado_comunicaciones.json).

| Caso | Nacimiento histórico → neuronal | Puesto gold | Fuente | Llamadas |
|---|---|---|---|---|
| Melvara | .400 → .860 | 5 → fuera | sí → no | 2 → 2 |
| Vardena | .400 → .634 | fuera → 2 | no → sí | 1 → 2 |

Ambos nacimientos cruzaron .50 sin saturar. Melvara tuvo señal léxica,
semántica y de rareza no nula; Vardena tuvo las cinco agujas a cero. En
Melvara la pista nueva desplaza la pista gold preexistente y la fuente deja
de recuperarse. En Vardena la pista nueva lleva a la fuente correcta. Son
**una ganancia y una pérdida**, con tres llamadas históricas frente a cuatro
neuronales. **No pasa el criterio de protección**, aunque el total de fuentes
sea idéntico. La pérdida es de visibilidad y recuperación, no de borrado ni
reescritura de la arista protegida. No se cambiaron producción, el umbral ni C3.

## Protección en sombra: preservar miembros, no puestos

Regla congelada en `53f09e1`: conservar el peso neuronal si, y solo si, para
cada extremo `top5(histórico) ⊆ top5(neuronal)`. No usa la pista gold. El
simulador abre los brazos temporales en solo lectura, calcula los dos extremos
con el renderizador y C3 congelados y exige que el orden de la raíz coincida
con lo que realmente sirvió MCP. Proyecta el recorrido ya observado del brazo
seleccionado; no aplica un tercer peso ni cambia producción.

| Caso | Histórico: fuente / llamadas | Neuronal: fuente / llamadas | Sombra: peso / fuente / llamadas |
|---|---|---|---|
| Melvara | sí / 2 | no / 2 | .400 / sí / 2 |
| Vardena | no / 1 | sí / 2 | .400 / no / 1 |
| Tevrana (tres competidores) | no / 1 | sí / 2 | .634 / sí / 2 |

[Traza Melvara y Vardena](../scripts/fixtures/fuerza_vinculo/fuerza-sombra-comunicaciones.json) ·
[Traza Tevrana](../scripts/fixtures/fuerza_vinculo/fuerza-sombra-sombra_plazas_libres.json).
Tevrana es un control derivado, no evidencia independiente. La inclusión
protege pertenencia, no orden ni recuperación bajo presupuesto: un vecino
puede conservarse en la lista pero caer fuera de los seguimientos. Tampoco se
ha probado el efecto acumulado de varios nacimientos, refuerzo posterior, ni
coste de inferencia en consolidación. Antes de integrar, probar esos límites
con casos nuevos y medir el coste; no ampliar el top‑5 ni tocar C3 para dar
por resuelta la pérdida.

```sh
for fixture in comunicaciones sombra_plazas_libres; do
  python3 scripts/qa_fuerza_vinculo_mcp.py --sombra \
    --fixture "scripts/fixtures/fuerza_vinculo/$fixture.json" \
    --json "/tmp/fuerza-sombra-$fixture.json"
done
```

## Sombra con presupuesto y nacimientos consecutivos

Casos congelados en `6756399`. [Trazas, vecinos, seguimientos y tiempos](../scripts/fixtures/fuerza_vinculo/resultado_sombra_presupuesto.json).

| Caso | Histórico | Neuronal | Sombra por pertenencia |
|---|---|---|---|
| Maldria | fuente sí / 3 llamadas | no / 3 | neuronal: no / 3 |
| Serquena | no / 1 | sí / 2 | neuronal: sí / 2 |
| Ulmeria (4 nacimientos) | no / 1 | sí / 2 | histórico: no / 1 |

Maldria retiene todos los vecinos, pero la pista gold cae del segundo al tercer
seguimiento: `mica → zircón` pasa a `mica → topacio`. La regla incumple la
protección de fuente. Serquena confirma una ganancia en otro episodio. En
Ulmeria el lote neuronal desplaza un vecino histórico; la regla rechaza el
grado de cambio del lote completo. **No** se simuló una política incremental
capaz de aceptar algunos de esos cuatro nacimientos y rechazar otros.

Mediciones diagnósticas locales: nacimientos históricos 1,58–4,02 ms;
neuronales 2,09–3,98 ms. El render por brazo en caliente observado fue
2,03–5,16 ms; primera invocación 95,15 ms incluyendo arranque. No incluyen el
coste de una integración real ni permiten estimar percentiles de producción.

**No integrar la regla por pertenencia.** Como hipótesis de laboratorio,
proteger además las dos primeras pistas accionables según la política medida
(no los dos primeros vecinos sin más). Validar con casos nuevos y una secuencia
incremental; el marcador explícito es un recurso de la fixture, no una definición
universal de utilidad. No cambiar C3 ni apagar Fuerza por estos resultados.

## Segunda regla en sombra: preservar seguimientos y decidir por nacimiento

Por cada enlace, partir de la misma copia del estado ya aceptado y ejecutar el
nacimiento histórico y el neuronal en dos copias temporales. Rechazar el peso
neuronal si elimina un vecino del top‑5 histórico o una de sus dos primeras
pistas accionables, evaluando todos los extremos del episodio. No usar gold al
decidir. Arrastrar solo la copia elegida al paso siguiente. Comprobar el recorrido
final por MCP y cotejarlo con el plan de seguimiento del renderizador. No se
modificó producción.

| Caso | Decisiones | Histórico: fuente / llamadas | Incremental: fuente / llamadas |
|---|---|---|---|
| Maldria | histórico | sí / 3 | sí / 3 |
| Serquena | neuronal | no / 1 | sí / 2 |
| Ulmeria | neuronal ×3, histórico ×1 | no / 1 | sí / 2 |

[Traza reproducible](../scripts/fixtures/fuerza_vinculo/resultado_enlace_a_enlace.json).
En Ulmeria, los pesos elegidos son .855, .881, .881 y .400. En Maldria se
protege la consulta `zircón`. No se midió coste de producción: las simulaciones
con copias en caliente tomaron 18,57–42,92 ms por paso; la primera, 122,21 ms.

Es una **repetición diagnóstica de casos conocidos**, no confirmación. La política
reconoce marcadores artificiales. Una garantía local por paso no prueba la
protección frente a una secuencia histórica que haya divergido previamente.
Validar ambos límites con casos nuevos antes de integrar.

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --enlace-a-enlace \
  --fixture scripts/fixtures/fuerza_vinculo/sombra_presupuesto.json \
  --json /tmp/fuerza-incremental.json
```

## Primer lote nuevo sin marcador explícito

Fixture y política congeladas en `738f330`. [Traza por caso](../scripts/fixtures/fuerza_vinculo/resultado_sombra_natural.json).
La política toma la última palabra de al menos cinco letras del resumen; no
conoce el gold. Ildavia conservó su fuente (2 → 2 llamadas). Tersuna recuperó
una fuente nueva (2 → 2; serpentina falló, dolerita devolvió el fragmento).
La protección eligió el peso neuronal en ambos casos, así que este lote no
prueba un veto con pistas naturales ni efectos acumulados. No es autorización
para integrar ni evidencia sobre el ranking principal de `recordar`.

## Veto y secuencia en prosa sin marcadores

Casos derivados de estrés congelados en `7019c51`. [Traza por caso](../scripts/fixtures/fuerza_vinculo/resultado_sombra_natural_secuencia.json).

| Caso | Histórico | Neuronal | Incremental |
|---|---|---|---|
| Valdoria | sí / 3 llamadas | no / 3 | sí / 3; un veto de presupuesto |
| Caldruna | no / 3 | sí / 2 | no / 3; cuatro vetos de presupuesto |

En Valdoria, conservar la pista gold en top‑5 no basta: la consulta `topacio`
reemplaza a `zircón` en el segundo seguimiento. El veto restaura `zircón` sin
usar gold. En Caldruna, la misma regla protege `independiente`, una consulta
que no devuelve la fuente: impide el rescate que sí consigue `ónice`. Las cuatro
decisiones se tomaron contra el estado aceptado anterior, con comparación final
contra todo el brazo histórico. Como los cuatro pesos elegidos fueron los
históricos, este caso no prueba una divergencia acumulada en prosa.

No hubo pérdida frente al histórico, pero tampoco ganancia en este lote. No
integrar la política de última palabra tal como está. La siguiente hipótesis
es distinguir una referencia concreta a un documento de una palabra genérica
antes de reservar un seguimiento; validar primero sin usar gold y en casos
nuevos. El control Tersuna anterior sigue siendo una ganancia observada, no
compensa el límite de utilidad aquí. Sin cambios de producción ni de C3.

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --enlace-a-enlace \
  --fixture scripts/fixtures/fuerza_vinculo/sombra_natural_secuencia.json \
  --json /tmp/fuerza-natural-secuencia.json
```

## Política de referencias a documentos

Repetición diagnóstica congelada en `ea484ec`. La política de laboratorio
sigue solamente referencias nombradas a un documento en el resumen. Los tres
brazos usan la misma política y el mismo presupuesto. No usa gold.

| Caso | Histórico: fuente / llamadas | Neuronal | Incremental |
|---|---|---|---|
| Ildavia | sí / 2 | sí / 2 | sí / 2 |
| Tersuna | no / 2 | sí / 2 | sí / 2 |
| Valdoria | sí / 3 | no / 3 | sí / 3 |
| Caldruna | no / 2 | sí / 2 | sí / 2 |

El incremental conserva los dos aciertos históricos y rescata dos fuentes, con
nueve llamadas por brazo histórico e incremental. En Caldruna conserva tres
pesos neuronales y veta el cuarto: vuelve a existir divergencia acumulada en un
caso en prosa. El patrón se propuso después de observar estos episodios; los
resultados son diagnósticos, no certificación. No ampliar a producción: faltan
referencias nuevas, ambiguas e indirectas, otros idiomas y medición de coste en
consolidación real. No cambia C3, Fuerza ni el ranking principal.

[Traza completa](../scripts/fixtures/fuerza_vinculo/resultado_sombra_referencias.json).

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --enlace-a-enlace \
  --fixture scripts/fixtures/fuerza_vinculo/sombra_referencias.json \
  --json /tmp/fuerza-referencias.json
```

## Validación inédita con la regla de referencias congelada

Casos congelados en `f459984`. [Trazas](../scripts/fixtures/fuerza_vinculo/resultado_validacion_referencias.json).

| Caso | Histórico: fuente / llamadas | Incremental: fuente / llamadas |
|---|---|---|
| Nerelda, referencia directa y cinco nacimientos | no / 1 | sí / 2 |
| Belmora, referencia indirecta | no / 1 | no / 1 |
| Eldavia, referencia ambigua | sí / 2 | sí / 3 |

Cero pérdidas y un rescate en tres episodios, respetando tres llamadas por caso,
pero seis llamadas incrementales frente a cuatro históricas. Nerelda acepta
*.820, .860, .860, .860* y veta el quinto peso, conservando *.400*. Belmora
no genera seguimientos: el patrón no alcanza la referencia indirecta.
Eldavia gasta una consulta en `provisional` antes de recuperar la fuente con
`turmalina`. Un resultado satisfactorio en fuentes no demuestra cobertura de
referencias naturales ni coste aceptable en producción. No se integra todavía,
no se cambia C3 y no se ejecuta el gate canónico en esta corrida.

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --enlace-a-enlace \
  --fixture scripts/fixtures/fuerza_vinculo/validacion_referencias.json \
  --json /tmp/fuerza-validacion.json
```

## Resolver referencias contra documentos existentes

Diagnóstico congelado en `30ca3f5`: indexar títulos reconocibles de nodos
activos en la fixture, seguir una mención solo si resuelve a un título único,
y compartir el resolver entre el simulador y el recorrido MCP. La decisión
no consulta la fuente esperada ni su fragmento. No se añade una llamada MCP
para consultar el catálogo; su construcción tiene un coste no medido aquí.

| Caso | Histórico con resolver | Incremental con resolver |
|---|---|---|
| Belmora | no / 1 llamada | sí / 2, `obsidiana` |
| Eldavia | sí / 2 | sí / 2, `turmalina`; no se sigue `provisional` |

[Traza](../scripts/fixtures/fuerza_vinculo/resultado_sombra_documentos.json).
La hipótesis resuelve ambas lagunas observadas en la repetición, pero no
confirma generalización: los casos son conocidos, el catálogo es sintético y
esta comparación no incluye títulos duplicados o referencias reales que no
siguen el formato reconocido. Probar esos casos antes de considerar una
integración; no introducir este escaneo en consolidación de producción.

## Catálogo: títulos duplicados y formatos nuevos

Casos congelados en `f90ebe3`. [Traza](../scripts/fixtures/fuerza_vinculo/resultado_validacion_documentos.json).

| Caso | Histórico | Incremental |
|---|---|---|
| Nocedra, dos informes Almandino | sin fuente / 1 | pista visible, no la sigue por título duplicado / 1 |
| Lusmera, Ficha Selenita | sin fuente / 1 | recupera la fuente / 2 |
| Mavenda, Cuaderno Rodonita | sin fuente / 1 | pista visible, formato no reconocido / 1 |

Se observó un rescate y ninguna pérdida de fuente frente al histórico. Este
lote no tiene aciertos históricos protegidos; no demuestra protección. El
resultado de Nocedra es abstención de seguimiento, no una evaluación de
abstención de respuesta. En Mavenda el resolver no cubre un título válido para
la fixture. Construcción de catálogo en fixtures de 4–5 recuerdos activos:
0,78–1,76 ms (una medición por caso); no se extrapola a producción. Antes de
integrar, evaluar un catálogo reutilizable sobre corpus representativo, con
latencia, colisiones y cobertura, sin ampliar la lista por cada caso fallido.

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --enlace-a-enlace \
  --fixture scripts/fixtures/fuerza_vinculo/validacion_documentos.json \
  --json /tmp/fuerza-validacion-documentos.json
```

## Auditoría de cobertura en bases existentes

Solo lectura, transacción de lectura consistente y salida agregada. Se compara
el patrón original con un catálogo de columna dedicada (`titulo`/`title`/`título`)
o un H1 Markdown, `<title>` o `<h1>` al inicio del contenido en los primeros
512 caracteres. `concepto` no se hace pasar por título. Sin guardar títulos,
contenido ni identificadores de la copia privada.

| Base | Activos | Patrón original | Títulos explícitos únicos | Colisiones detectadas | Construcción mediana original / explícito |
|---|---:|---:|---:|---:|---:|
| Snapshot QA | 851 | 0 | 5 (0,59 %) | 0 | 2,58 / 2,86 ms |
| Copia local de memoria previamente auditada | 1.357 | 0 | 5 (0,37 %) | 0 | 4,98 / 5,32 ms |

Ninguna de las dos tiene columna reconocida de título. Nueve construcciones
por catálogo; búsqueda exacta en memoria ~0,10–0,11 μs por operación, sin
extracción de referencias ni consultas MCP. Las consultas del microbenchmark
se generan a partir de claves conocidas y una ausente: **no estiman utilidad**.
Cero colisiones en cinco claves no implica ausencia de ambigüedad. Tampoco se
midieron otros formatos, títulos no marcados o costes de consolidación.

**No integrar este catálogo como requisito general.** El problema observado
es la cobertura, no el coste del diccionario. Antes de una comparación de
fuentes en corpus real, verificar si hay metadatos explícitos de ingestión o
aliases de documentos con procedencia que se puedan evaluar sin inventarlos.
No usar la cobertura como prueba de eficacia ni cambiar producción.

```sh
python3 scripts/auditar_catalogo_pistas.py snapshots/qa_escape_qcr_20260811.db
python3 scripts/auditar_catalogo_pistas.py /ruta/a/una/copia-local.db
```

## Seguimiento: procedencia y alias que ya conserva la ingestión

Se revisó `core/mcp_server/write.py` (`_aprender_impl`) y la inserción de
`largo_plazo` en `core/memory/consolidation.py`: el flujo ordinario conserva
concepto, contenido, sinónimos, categoría y claves; no tiene un campo de
identidad documental o procedencia de archivo. No se infiere que ningún
importador pueda escribir esa información dentro del contenido.

| Señal existente | Snapshot QA (851 activos) | Copia local (1.357 activos) | Qué acredita |
|---|---:|---:|---|
| Sinónimos no vacíos | 821 | 1.326 | Alias de búsqueda; no identidad documental |
| Activos vinculados a Concept Hubs | 7 | 1.130 | Agrupación de conceptos; no procedencia documental |
| Hubs con más de un activo | 2 | 8 | La pertenencia no implica un documento único |
| Episodios de aprendizaje léxico / formas indexadas | 0 / 0 | 0 / 0 | Sin cobertura utilizable en estas bases |
| Claims / revisiones contextuales con tabla de procedencia | no hay tablas | 0 / 0 | Infraestructura contextual, no catálogo de ingestión |

Conteos agregados en SQLite `mode=ro`. `source` de episodios léxicos,
procedencia de claims y origen de aristas no equivalen al origen de un
recuerdo documental. No convertir los alias existentes en evidencia de
identidad. **Resultado de decisión: cerrar este camino de catálogo obligatorio**.
Si se retoma, definir un contrato opcional de ingestión con identificador y
alias atribuibles a la fuente, empezando con datos nuevos y sin backfill
inferido. No introducir ni activar ese contrato en este cambio. La protección
continúa como experimento reproducible; Fuerza y C3 siguen sin modificaciones.

## Revisión del experimento externo de comunicaciones (v3)

Se inspeccionaron como datos `riesgo_comunicaciones.py` y su JSON en el ZIP
SHA‑256 `6d95bc1e47b6950537ab6bda530b8285241a65a3baffe866a59f4b5db93af883`;
no se ejecutó código del ZIP. Hay 46 aristas nuevas por brazo en una copia del
snapshot con 20 mensajes **fabricados** para provocar nacimientos. La tabla
reportada cuenta pesos finales ≥ .50 (1 histórico, 46 neuronal, 15 p25,
10 p50), **no** 46 vecinos efectivamente servidos. Todos los mensajes se
procesan juntos; puede haber refuerzos posteriores dentro del lote, así que
1/46 histórico no prueba un nacimiento inicial ≥ .50. Los conteos de top‑5
(2/10/7/6) miran solo raíces con al menos seis aristas elegibles preexistentes
y comparan cada brazo con la base previa, no directamente con el brazo
histórico. No se verifica igualdad de identidades tipadas ni se etiqueta
utilidad de los desplazados. Cero manuales desplazados no protege otras
pistas útiles. El control de mensajes reales sin nacimientos, reportado en
la conversación, no aparece en ese JSON ni en ese script.

El riesgo existe por construcción: comunicaciones nace históricamente en
.40 y la función neuronal válida mapea a [.50,.90] tras el tope. Esto prueba
un cambio de elegibilidad por peso, no la frecuencia real de desplazamiento
ni una pérdida de fuente particular. AUC .914 distingue aristas manuales de
pares muestreados sin arista en la misma base; estos últimos no son negativos
verificados. Percentiles en calibración no son prueba independiente ni
preservan evidencia por consulta. No promover p25 por estos conteos.

### Próximo contraste en sombra: capacidad frente a similitud

Comparar histórico, actual, p25/p50 y una **puerta de capacidad** para
comunicaciones: admitir el peso neuronal de un enlace solo si en cada
extremo no consume una plaza que el histórico ya ocupa. Procesar decisiones
secuencialmente y comparar también contra el histórico acumulado; dos vecinos
que por separado caben pueden competir juntos. Mantener C3 y refuerzos
congelados. La puerta de capacidad es la versión conservadora de un veto
por expulsión, no garantiza que una pista quede dentro de los dos seguimientos.
Control adicional de peso subumbral: SQLite confirma que .449 sigue por
debajo de .50 tras un +.05, mientras que .450 ya cruza; ambos cruzan tras
dos incrementos. Esto preserva el momento del cruce bajo **ese refuerzo
aislado** frente a .40, no con otros refuerzos o decaimiento. Tampoco puede
recuperar una pista en el primer nacimiento. No proponerlo como parche validado.

Congelar primero casos con fuentes verificables y controles protegidos,
mensajes naturales y de estrés por separado. Registrar identidades tipadas,
refuerzos, elegibilidad y selección C3 por ambos extremos, y seguir las pistas
por MCP hasta fragmento. Exigir **cero pérdidas de fuente protegida** y al
menos un rescate nuevo con el presupuesto fijo. No integrar parches, no
reescribir pesos existentes y no alterar el valor por defecto en esta revisión.

## Piloto externo v4 y condiciones para ampliarlo

[Paquete del autor](https://drive.google.com/file/d/1OEl8KfSDk9V9q5_h6PoSZhb67MN7OW2D/view),
SHA‑256 `32bc7892464afe41aad379a8118d3a10d7b608b4556105c12c26bc2a5229f847`.
Resultados externos, no reproducidos aquí. Se borraron enlaces manuales,
se adelantaron recuerdos por `rowid` en copias y se llamó a la función real
que consolida comunicaciones. «Rescate» aquí es recuperar el vecino conocido
en top‑5 C3, no encontrar un fragmento por MCP.

| Política | Vecinos objetivo (27) | Señuelos en top‑5 | Pérdidas frente al top‑5 inicial | Nacimientos con peso final ≥ .50 (73) |
|---|---:|---:|---:|---:|
| Histórica | 0 | 0 | 1 | 0 |
| Neurona | 8 | 4 | 5 | 73 |
| p25 | 6 | 2 | 5 | 36 |
| p50 | 4 | 1 | 4 | 24 |
| Capacidad | 5 | 4 | 1 | 56 |
| Capacidad o p50 | 7 | 4 | 4 | 66 |
| Capacidad y p25 | 3 | 2 | 1 | 23 |

Capacidad obtuvo dos objetivos en 24 saturadas y tres en tres escasas;
en las escasas también admitió tres señuelos, frente a cero con p25. En el
brazo de textos «naturales» (recortes concatenados, no tráfico observado),
la histórica acabó con 136/334 nacimientos ≥ .50; en saturadas todas las
políticas empataron en los conteos informados. El coste de ~70 ms extra por
nacimiento es una estimación externa, no una medición local.

El código coteja cada brazo contra su top‑5 **previo**, no contra el top‑5
**final histórico** por raíz. Dos conteos de una pérdida pueden corresponder
a vecinos distintos: el empate no demuestra cero pérdidas adicionales
pareadas. Además, la puerta comprueba una inserción provisional, no los
refuerzos posteriores. Los percentiles se calibran sobre el snapshot que
contiene las aristas objetivo. No tratar estos resultados como confirmación.

### Diseño propuesto antes de la corrida de 200 casos

1. Congelar hash de snapshot, código, semilla, mensajes, reloj, orden de
   consolidación, política y presupuesto MCP (una llamada inicial y hasta
   dos seguimientos). Separar 100 saturadas para desarrollo y 100 para
   confirmación, sin reutilizar raíces ni enlaces del piloto en confirmación;
   comprobar también solapamiento de extremos y tandas. Confirmar primero que
   hay suficientes unidades independientes; 575 pares no son 575 raíces.
   Excluir de la calibración las aristas de confirmación. Medir aparte con
   orden original, sin mover `rowid`, y no mezclar escasas con saturadas.
2. En desarrollo elegir entre capacidad, híbrida y p25: descartar pérdida
   protegida o aumento de falso soporte en la submuestra verificada; entre
   las restantes elegir más objetivos recuperados, desempatar por menos
   pérdidas pareadas, menos señuelos y finalmente capacidad, p25, híbrida
   en ese orden. Congelar una sola candidata antes de abrir confirmación.
3. Guardar por caso los top‑5 ordenados e identidades tipadas, más fragmento
   esperado, llamadas y veredicto donde se ejecute MCP. Pérdida adicional =
   vecino servido al final por histórica y ausente en candidata; no compensar
   con ganancias. Exigir cero pérdidas manuales y protegidas. Para la tasa
   de raíces con cualquier pérdida adicional, exigir límite superior exacto
   unilateral 95 % ≤ 3 %: 0/100 da 2.95 % **solo si las unidades son
   independientes**. Si comparten tanda o nodos, diseñar episodios independientes
   o analizar por bloques y declarar inconcluso si falta precisión.
4. Exigir mejora en objetivos con McNemar exacto bilateral (`p < .05` sobre
   victorias y derrotas discordantes), sin atribuir potencia fija solo al
   8 % neto. Separar textos de estrés, recortes y mensajes reales. En el
   estrato natural exigir ausencia de regresión observada en rescates,
   retención y falso soporte; no llamar a eso no inferioridad estadística.
   La submuestra MCP, fijada y etiquetada sin ver brazos, debe conservar las
   fuentes protegidas, no aumentar falso soporte y recuperar al menos un
   fragmento adicional. Un candidato top‑5 o un señuelo no equivale por sí
   solo a soporte. Publicar todos los resultados, incluso si no hay ganador.

Pasar esta prueba justificaría una validación en un segundo snapshot, no
activación automática. La lista de 100 raíces no está etiquetada en esta
revisión; el ZIP trae el generador, no las etiquetas de utilidad adjudicadas.

### Corrida independiente en Arena

El runner `scripts/qa_comunicaciones_200.py` adapta el piloto v4: una copia
por brazo y episodio, consolidación real y top‑5 C3 final **pareado** por
identidad (concepto, tipo). No usa el código ni los resultados de la fase de
confirmación que quedaron en la sesión externa. El control `.449` y p50
son exploratorios; no pueden ser elegidos en esta corrida. El filtro de
selección observado aquí usa ausencia de pérdida manual adicional y no
incremento del conteo de señuelos, **proxy conservador, no falso soporte
verificado**. Confirmación se abre solo si hay candidata. Los recortes no
son tráfico real. Faltan etiquetas independientes y validación MCP.

```bash
python -m pip install -r requirements.txt networkx==3.6.1
python scripts/qa_comunicaciones_200.py --snapshot snapshots/qa_escape_qcr_20260811.db \
    --out /tmp/com-200 --freeze-only
python scripts/qa_comunicaciones_200.py --snapshot snapshots/qa_escape_qcr_20260811.db \
    --out /tmp/com-80 --n 40 --freeze-only
python scripts/qa_comunicaciones_200.py --snapshot snapshots/qa_escape_qcr_20260811.db \
    --out /tmp/com-80 --n 40
```

El intento de congelar 100+100 encontró **81 pares disjuntos** bajo este
selector y exclusiones v4, no 200. Eso no es un límite universal del corpus
ni equivale al número de aristas manuales. Se reservan 40+40 y se reporta la
menor precisión: aun con 0/40, el límite binomial unilateral sería 7,22 %
bajo independencia, insuficiente para el gate de 3 %. El manifiesto local
conserva identidades y su SHA‑256 es
`586671eabe40efba4f3f7b76661a31a0774ecfceef083d6132e1703d58b66a09`.
Para 100+100 con el mismo aislamiento hace falta ampliar el conjunto de
snapshots o justificar otro diseño antes de abrir resultados, no reciclar
raíces y contar los pares como independientes.

**Escala:** un eventual algoritmo de capacidad debe consultar los vecinos
locales de ambos extremos, no examinar todo el corpus por nacimiento. Dos
raíces de grado muy alto todavía pueden encarecer el ranking C3; cuatro
consultas no significan tiempo constante. El runner usa copias SQLite y
emparejamiento global solo para QA, no en la ruta en producción. El `LIMIT
200` es una limitación preexistente en comunicaciones, no un parámetro de
la puerta. Reordenar `rowid` aísla la decisión de peso una vez elegibles los
nodos, pero no valida la cobertura natural. El control sin moverlos mide
esa diferencia. Antes de producción, medir misma carga y grado local a
1×/10×/100× con índices, hubs y distractores; no ajustar la política al
tamaño del snapshot.

### Control separado: despertar y volver a leer C3

`python scripts/qa_despertar_c3.py snapshots/qa_escape_qcr_20260811.db`
recorre las 103 raíces activas adyacentes a algún dormido. Por raíz restaura
la misma copia y ejecuta la expansión real de un salto (`activos` frente a
`profundo`); luego consulta C3. No cambia producción ni el snapshot.

| Resultado | Conteo |
|---|---:|
| Dormidos en snapshot | 15 |
| Raíces con despertar profundo | 19/103 |
| Dormidos distintos despertados | 11/15 |
| Raíces con un recién despertado en top‑5 C3 | 4/103 |
| Raíces con pérdida de un vecino del top‑5 normal | 1/103 |
| Raíces con pérdida de vecino manual | 0/103 |

El control normal no despertó nodos. El caso con pérdida demuestra que
proteger plazas al nacimiento no protege frente a cambios posteriores de
estado. No se sabe si el vecino perdido sustentaba una respuesta. La prueba
fuerza una raíz conocida y no mide ranking inicial, recuperación de
fragmentos por MCP ni interacciones con refuerzos o nuevos nacimientos.
Mantener este estrato separado de los casos activos. Al evaluar evidencia,
comparar también en el siguiente recuerdo tras el despertar, no solo en
la respuesta que lo provocó.

### Paso de top‑5 a evidencia MCP

Antes de ver los brazos, el adjudicador fija por pregunta: consulta inicial,
identidad de fuente, fragmento literal, fuentes protegidas y si el caso
requiere abstención. Un enlace manual borrado aporta una verdad de grafo,
no una etiqueta de evidencia. Congelar también un selector de seguimiento
común que solo vea pistas servidas y nunca el fragmento esperado. Límite:
una llamada inicial y hasta dos seguimientos. Comparar los resultados por
pregunta; no descontar una pérdida con un rescate en otra.

Para dormidos, la llamada inicial comparte consulta y presupuesto entre
control normal y profundo. El seguimiento vuelve a la ruta normal en
cada copia, observando el estado dejado por la primera llamada. Registrar
fragmento, falso soporte, abstención y pérdidas protegidas, además del
cambio de estado y top‑5. La auditoría de un salto no sustituye esta prueba.

#### Reproducción MCP: capacidad con un único nacimiento y plazas libres

```bash
python scripts/qa_fuerza_vinculo_mcp.py --sombra \
  --fixture scripts/fixtures/fuerza_vinculo/sombra_plazas_libres.json \
  --json /tmp/capacidad-mcp.json
```

Fixture congelado SHA‑256
`1b97340ea728ca64c24e0e6fdccf5aa9e57ffeb92cefe157c247633ada193189`.
Corrida local exit 0: en Tevrana, comunicaciones creó el mismo enlace en
ambos brazos. Histórica (.400) no llegó a la fuente en una llamada. La
puerta en sombra eligió el peso neuronal (.634): el índice entró segundo,
los tres vecinos históricos permanecieron en la raíz y no hubo salidas en
el otro extremo. El recorrido MCP recuperó el fragmento literal **«Se libera
girando el seguro rojo.»** en dos llamadas. La sonda verifica que el top‑5
local coincide con el servido por MCP.

Es una reproducción de un caso sintético congelado ya conocido, no una
nueva muestra ni una demostración en raíces saturadas. Con un único
nacimiento, comparar el brazo tentativo con el histórico realiza el veto
de plazas; no valida la equivalencia en tandas con refuerzos, despertares
ni nacimientos simultáneos. No evalúa falsos soportes en negativos.

#### Lectura parcial de desarrollo: grado elegible no equivale a top‑5 lleno

En los primeros seis episodios completos, capacidad recuperó dos vecinos
objetivo adicionales tanto con claves como con recortes; son los mismos
dos episodios, no cuatro éxitos independientes. No hubo pérdidas pareadas
observadas en esos seis. Sí hubo tres señuelos adicionales en claves
(cero en recortes). Es una alerta de exposición, no un conteo de falso soporte.
Los dos rescates tenían solo 3 y 2 vecinos servidos por el histórico,
respectivamente, aunque pasaban el filtro SQL de grado ≥6 al seleccionar
la muestra. No son evidencia de rescate con cinco plazas ocupadas.

Con cinco vecinos distintos servidos y la obligación de conservar los cinco,
es imposible añadir un sexto al mismo top‑5. Para ese estrato, la alternativa
que merece prueba aparte es mantener el top‑5 intacto y ofrecer una pista
separada para un seguimiento explícito, dentro de las tres llamadas y sin
tratarla como evidencia. Otra opción es recuperar mejor desde los cinco ya
servidos. Congelar esa política y negativos antes de probarla; exigir
fragmento, cero pérdidas protegidas y no aumentar falso soporte. No usar
casos vistos del desarrollo como confirmación.

#### Dos saltos de contexto no son dos consultas adicionales

El contrato MCP de `recordar` admite `context_window=0..2`: los niveles
cuentan aristas de expansión desde cada resultado dentro de **una llamada**.
La evocación por cadena tiene un control separado (`BIORAG_MAX_SALTOS_CADENA`,
3 por defecto); no interpretar el límite de la herramienta como un límite
universal de grafo. El control Tevrana usó `context_window=0` y dos llamadas:
una para la raíz, otra para el fragmento. No dependió de ampliar profundidad.

Para la pista fuera de top‑5, comparar (A) histórico y (B) mismo top‑5 con
una pista opcional que **compite por** los dos seguimientos permitidos, no
que añade un tercero. En la prueba principal ambos usan `context_window=0`
para atribuir el efecto. Hacer un contraste separado con `context_window=2`
en ambos brazos y reportar contexto, llamadas y fragmento: si el histórico
ya devuelve la fuente al ampliar contexto, no contarla como rescate de la
pista en ese contraste. La pista adicional nunca es evidencia por sí misma.
