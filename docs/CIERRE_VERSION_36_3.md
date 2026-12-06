# Bitácora integral v36 — cierre v36.3 (DEV)

## Identidad, alcance y decisión

- **v36.2 / 36.2.0**: versión del motor en la que se midió el cierre. La
  referencia operativa es `0e403a7b168f7e85cf58261a3c30d63f02d78fcf`.
- **Producción v1**: [corte operativo](releases/PRODUCCION-v1.md), no un tag;
  listo para desplegar con la configuración congelada, no desplegado aquí.
- **v36.3 / 36.3.0**: numeración DEV de la bitácora, configuración de ejemplo
  y dossier. No cambia la fórmula, el esquema, los valores por defecto ni
  los umbrales; los resultados históricos conservan su versión medida.
- **Stable**: última publicación verificada `v1.2`. No se eligió el próximo
  tag, no se creó candidato, no se hizo merge ni push a ese canal.
- La [guía de v36.2](CORE_V36_2.md) conserva las correcciones contextuales y
  sus límites. Este dossier no reemplaza el historial de v36.0/v36.1 ni
  adjudica a v36.3 los ensayos de versiones anteriores.

## Qué queda activo y cómo se revierte

| Pieza | Decisión | Operación y alcance |
|---|---|---|
| Canal 2 / C3 | Activo (`BIORAG_CANAL2_MODO=ancla_c3`) | Siete señales congeladas; ordena asociaciones enriquecidas, no el ranking principal. `historico` + reinicio MCP vuelve al orden anterior. `manual_estable` es control de laboratorio. |
| Fuerza de vínculo | Activa (`BIORAG_NEURONA_ASOCIATIVA=1`) | Solo propone el peso inicial una vez que la regla autoriza el nacimiento. Conserva existencia, tipo, refuerzos y fallback histórico por ruta. `0` afecta nacimientos futuros, no reescribe aristas. |
| Reranqueo neuronal | Disponible (`BIORAG_NEURONA=1`) | Distinto de C3 y de Fuerza. Sin campeón válido queda la fórmula base; el snapshot oficial no tenía campeón entrenado. `0` deshabilita reordenamiento y práctica sin borrar el estado. |
| Filtros de pertinencia y pista fuera del top‑5 | **No se activan** | Laboratorio, sin variable para activarlos en producción. No se entrena una neurona para este filtro. |

Los interruptores están en [`.env.example`](../.env.example); las entradas
correspondientes en inglés están también en la [plantilla Stable](../release/env.example.template),
que por sí sola no publica ni modifica una instalación. Validar el entorno del
servidor MCP efectivo, no solo el archivo de ejemplo. No se alteran los datos
ni se activa un daemon con este cierre.

## Evidencia, en el orden de las decisiones

### 1. Asociaciones, pistas y recuperación de fuentes

C3 mejora o empeora por caso: se mantuvo la comparación por parejas y no se
compensó una pérdida de fuente protegida con una ganancia en otro episodio.
El top‑5 es por raíz; una asociación entrega un resumen de orientación, no
una cita automáticamente válida. `context_window=2` amplía hasta dos saltos
*dentro* de una llamada. En los ensayos de seguimiento se fijaron hasta tres
llamadas: inicial y como máximo dos seguimientos. No es un límite universal
sobre la cantidad de consultas que puede decidir hacer un agente.

- `gzip`: el título único condujo al documento correcto en dos llamadas
  cuando se permitieron al menos tres candidatos; top‑1 no lo rescató. Dos
  pilotos derivados no aportaron rescates independientes adicionales; en
  negativos derivados, el control de duplicados redujo falso respaldo de
  1/2 a 0/2. No se integró un catálogo obligatorio: la auditoría de títulos
  únicos observó 5/851 en snapshot y 5/1357 en una copia privada, sin
  publicar contenidos de esta última.
- Tevrana, nacimiento real de un enlace: peso histórico .400, sin fragmento
  en una llamada; rama en sombra .634, pista #2 y fragmento verificado en dos
  llamadas sin expulsiones en ambos extremos. Fixture sintética conocida,
  con plazas libres: no demuestra confirmación independiente.
- Top‑5 lleno: una sonda real MCP conservó los cinco y recuperó un fragmento
  por la pista #6. El negativo sin fragmento no pasó el verificador. En una
  variante con una arista adicional, la expansión normal de dos saltos ya
  resolvió el caso en una llamada; no se acredita al selector.
- Transferencia sintética: un rescate nuevo en Muelle, un fallo en Archivo
  parafraseado y una llamada sin beneficio en el negativo de Muelle. En el
  corpus mixto de 9 casos, la pista elevó fuentes de 4/6 a 5/6 (`tempfile`) y
  también falso respaldo en negativos de 1/3 a 2/3 (`budget`); 11 → 13
  llamadas. Este último citaba limpieza al preguntar un precio. No se activó.

Fuentes: [protocolo y resultados MCP](PILOTO_FUERZA_VINCULO_MCP.md),
[seguimiento congelado](../scripts/fixtures/seguimiento_fuente/README.md) y
[trazas de pista adicional](../scripts/fixtures/pista_adicional/).

### 2. Fuerza de vínculo y comunicaciones

La neurona puede elevar un nacimiento histórico .400 sobre .50. Elegible
por peso no significa servido por C3 ni evidencia. En el piloto externo v3,
20 mensajes fabricados produjeron 46 aristas; acabaron elegibles 1 histórica,
46 neuronales, 15 p25 y 10 p50. No eran 46 vecinos servidos ni una tasa
natural. El v4 informó 5 vecinos objetivo con capacidad frente a 0 en
histórica, pero su comparación contra el top‑5 previo no demostraba
conservación de identidades finales. El empate de totales no basta.

- Se prepararon comparaciones por raíz, con identidad tipada y top‑5 final
  histórico, una copia por episodio y escenarios de estrés y recortes
  separados. Se incluyeron controles p25/p50, híbrido y subumbral .449. No
  se adoptó un percentil ni se desactivó la neurona por defecto.
- Los pilotos detectaron pérdidas y rescates: Melvara (pérdida) y Vardena
  (ganancia); el contraste de referencias incremental obtuvo 4/4 frente a
  2/4 histórico y 3/4 neuronal, nueve llamadas cada uno, sin integración.
- El selector disjunto encontró 81 pares elegibles bajo sus exclusiones,
  no 200 independientes. Se fijaron 40+40 y el corte se documentó al
  completar 34 de los 40 de desarrollo. La línea base no cambia: seis
  restantes y eventual confirmación son trabajo v1.1. Incluso cero de
  40 no certificaría un límite superior del 3 %.
- Grado elegible ≥6 no implica cinco plazas ocupadas. Con las cinco
  identidades protegidas y el tamaño fijo, una sexta no cabe en el mismo
  top‑5; la pista en sombra es otro canal de decisión, no un cambio de cupo.

### 3. Dormidos y ruido de recuperación

El [control de despertar](PILOTO_FUERZA_VINCULO_MCP.md#control-separado-despertar-y-volver-a-leer-c3)
comparó 103 raíces adyacentes a dormidos: 19 con despertar profundo, 11 de
15 dormidos distintos, 4 raíces con entrada de recién despertado a C3 y
1 pérdida no manual. Normal no despertó ninguno. No se demostró pérdida
de una fuente verificada en ese caso. Nacimiento y despertar son cambios
distintos; se evalúa también el recuerdo posterior al despertar.

El [triaje de ruido](TRIAGE_RUIDO_RECORDAR.md) distingue pool de candidatos,
resultados servidos y soporte. Se compararon desactivar asociados, omitir
paráfrasis y modo estricto; las reproducciones en snapshot y copia no
fueron intercambiables. Se descartó imponer un umbral global por estos casos.

### 4. Relevancia de citas: dos caminos cerrados sin activar

| Ensayo | Resultado y decisión |
|---|---|
| Léxico, replay del mixto | El rescate `tempfile` se mantuvo y `budget` volvió a abstenerse (5/6 vs 4/6, 1/3 falsos en ambos). Era un replay conocido, no confirmación. |
| 16 consultas sobre 4 extractos CPython nuevos | Predictor sin acceso al gold, no auditoría externa. Base 4/8 respaldos, 2/8 falsos en negativos; gate léxico de seguimiento 3/8 y 2/8; gate en todas las citas, 0/8 y abstención en 16/16. |
| Corroboración no léxica con señales del motor | En mismos 16: base 4/8 y 2/8 frente a 0/8 y 0/8; abstención 16/16, coste 17 → 24 llamadas. No superó la condición de conservar respaldo. |

`sqlite3` (valor predeterminado de `arraysize`) sí respondía; `queue`
(capacidad, no duración de retención) no. Ambos **.5055** de base archivada;
con convergencia quedaron .5515 y .5542, respectivamente. La puntuación de
recuperación no equivale a que la frase conteste. Los dos falsos respaldos
negativos eran la misma pregunta repetida, no observaciones independientes.
Guardias y comandos: [estado de validación](ESTADO_VALIDACION_MEMORYBIORAG.md)
y [fixtures de pertinencia](../scripts/fixtures/pertinencia_ciega/).

### 5. Gate oficial, comparación externa y límites de escala

- [Métricas canónicas](../scripts/fixtures/pertinencia_ciega/gate_921_motor.json):
  v36.2, salida 0, 921 cargados, 875 de recuperación, R@5 100 %, R@1 93.03 %,
  MRR .9566, cero fallos de recuperación y 0/40 falsos positivos; dos fallos
  ambiguos separados. Snapshot SHA‑256
  `104dd2902aaf24c3ce93624492ea95a719acbdcca50f4f6bc123ac8317749796`.
  El gate no acredita pertinencia de todas las citas, campeón entrenado ni
  una instalación viva. Las 27 pruebas dirigidas protegen los casos del cierre.
- [HippoRAG oficial](PROTOCOLO_COMPARACION_MEMORIA_ASOCIATIVA.md): pin
  `d5c8329422e0a0b834a15874545cb6a74b4f9b26`; en el piloto de 33 documentos,
  recuperó 4/6, 3/6, 3/6 frente a 3/6 de BioRAG por semilla. HippoRAG ganó
  `tempfile` y un `collections`; BioRAG ganó `json`. Ambos respaldaron 3/6
  por semilla y tuvieron 1/3 falso soporte negativo. Distintas máquinas;
  no inferir superioridad, costo equivalente ni ventaja de velocidad.
- La comparación v1.1 debe fijar versión, semillas, corpus y casos, añadir
  distractores/hubs/duplicados/permutaciones definidos como irrelevantes,
  verificar estabilidad frente a crecimiento, y medir por separado costo
  y latencia en 1×/10×/100× sobre la misma máquina. Una consulta local por
  extremo todavía puede crecer con el grado del hub; no se promete O(1).
  BM25, denso y grafo aleatorio son controles; no sustituyen el brazo oficial.

## Si más adelante se prepara un paquete Stable

**`biorag update` no empaqueta.** Actualiza una instalación Git por avance
fast-forward: DEV sigue su upstream instalado; Stable sigue la política y
el tag oficial aprobado. Tiene verificación de destino, respaldo y
preparación por lifecycle, y una ruta documentada de rollback/recuperación.
No convierte ni sincroniza automáticamente DEV con Stable. Un aviso MCP
no ejecuta la actualización. Para inspección local se puede usar
`biorag update --dry-run` con el canal correspondiente; no se ejecutó aquí.

**¿Entran los archivos nuevos?** Solo si son parte del árbol de trabajo
fuente y el [manifiesto](../release_manifest.toml) los selecciona como
producto, sin exclusión ni bloqueo. `stage_stable.py` evalúa el árbol de
trabajo, no solo HEAD; para un candidato reproducible partir de un commit
limpio y revisar el inventario. Un archivo por estar en una instalación
viva, estar recién creado, estar en DEV o ser un experimento no se copia
por ese motivo. El empaquetador no lee la memoria viva para transferirla;
snapshots, recuerdos, credenciales y datos privados no son artefactos del
producto. Verificar en `manifest.json` y `tree/` que estén los módulos y
recursos requeridos y que no haya material involuntario. El README DEV no
se publica tal cual: `release/README.template.md` y
`release/env.example.template` generan los archivos del candidato.

Orden futuro, **sin ejecutar publicación**:

1. Elegir con el dueño un tag Stable libre `vX.Y`, distinto si corresponde
   de la numeración DEV, y correr suite completa + QA canónica en copias.
2. `python scripts/stage_stable.py --version "$STABLE_TAG"`. Revisar
   `.staging/stable/preview/report.md`, `manifest.json`, `tree/` y
   `TREE_SHA256`. No seguir ante `BLOCKED`; `READY` no autoriza publicar.
3. Con el mismo candidato revisado:
   `python scripts/release_stable.py --version "$STABLE_TAG" --stage-dir .staging/stable/preview --confirm-tree-sha256 "$(cat .staging/stable/preview/TREE_SHA256)"`.
   Relee el árbol preparado, no los archivos DEV cambiados después.
   Genera ZIP fuente y wheel bajo `.stable-release/stable/releases/`;
   comprobar hashes e instalación. El wheel no sustituye al ZIP cuando
   se necesitan los plugins y la skill que solo se incluyen en la fuente.
4. Revisión, nota inglesa de release y permiso separado del dueño antes
   de cualquier publicación. Seguir el [README DEV](../README.md) y
   [AGENTS.md §11](../AGENTS.md#11-publicar-al-repo-público-memorybiorag-stable--protocolo-del-agente).

Para criterios de backup, preparación y recuperación consultar
[Actualizaciones y ciclo de vida](ACTUALIZACIONES_Y_CICLO_DE_VIDA.md).

### Hallazgo de empaquetado que debe resolverse antes de Stable

En DEV, `core/memory/anchor_c2.py` carga los artefactos congelados y el
módulo `ciclo3.py` debajo de `docs/Mi neurona en el sistema/…`; este módulo
trae dependencias transitivas del laboratorio. El manifiesto Stable excluye
`docs/**`. Por lo tanto, **el pipeline actual no debe darse por capaz de
transportar C3 solo porque copia el módulo de `core/` y muestra el switch**.
El fallback histórico podría ocultar la ausencia de los recursos. Antes de
solicitar un release Stable con C3, aislar las dependencias de inferencia,
seleccionar solo esos archivos y comprobar sus hashes y carga efectiva en
el `tree/` y en cada formato ofrecido. Verificar además un caso de Canal 2
que distinga C3 del histórico. No incluir toda la carpeta de experimentos
para resolverlo. Este hallazgo no afecta el checkout DEV validado y no se
cambió el manifiesto ni se preparó un paquete en este cierre.

### Comprobaciones de este cambio documental

- Consistencia `VERSION` / `pyproject.toml` con el lector del empaquetador.
- Sintaxis Bash de ambos archivos de entorno de ejemplo.
- 28 pruebas dirigidas (metadatos de paquete más las 27 guardias del cierre).
- No se reejecutó el gate 921 para atribuirlo a v36.3: la evidencia archivada
  identifica expresamente v36.2. No se ejecutó ni certificó staging Stable.

Ruta de trabajo futura: [requisitos para cortes Stable auditables](REQUISITOS_CORTES_STABLE.md).
