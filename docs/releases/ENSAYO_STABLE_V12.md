# Informe de aprobación — ensayo local desde Stable v1.2

**Validación técnica: NO LISTO. Autorización: no solicitada ni concedida.**
`v1.3` se usó únicamente como versión de prueba del empaquetador, sin crear tag.
No se publicó ni se abrió una base viva.

- Base: `v1.2`, commit `1faef2f94cb104a967e2ca24dc8c3107bbbc5cc9`.
- Corte ensayado: DEV `8859733f307173ecf60824a915bdb2c59b128c71`.
- Árbol candidato **bloqueado**: SHA-256 `1c3f584259b8dadaeacd18d0df5efd1f85215b2f8767333369572e1de0811d69`.
- Staging local: `.staging/stable/preview/{manifest.json,report.md,wheel-build.log}`.
  Es una salida reemplazable, no un registro durable de promoción.

| Orden | Compuerta | Evidencia y estado |
|---|---|---|
| 1 | Stable v1.2 funcional | Se ejecutó el código del tag exportado, desde un directorio temporal con `HOME` separado y dependencias QA externas. Se consolidaron tres recuerdos sintéticos y `buscar_recuerdo_microsegundos('faro violeta')` devolvió `El faro violeta señala la entrada del puerto.`. Prueba funcional acotada; no certifica representatividad de producción ni instalación del artefacto publicado. |
| 2 | Respaldo verificado | SQLite Backup API en archivo distinto; `integrity_check=ok`, `foreign_key_check` sin filas, `iterdump()` idéntico entre origen y respaldo, `user_version=0`. SHA-256 `c8e0853292169c4d74e4daa0f8771b42ac3491bc158e2d34ee64dee43fca627e`. Esto no prueba recuperación. |
| 3 | Instalar artefactos exactos y probar C3 | **Bloqueado**: `c3-runtime-unverified`. El cargador todavía busca recursos bajo `docs/` que no existen en el árbol de producto. El smoke genérico de wheel del empaquetador no certifica C3 ni equivale a validar un artefacto final. Hash wheel final: no existe. Hash sdist final: no existe. |
| 4 | Actualización de copia aislada | No ejecutada; compuerta 3 bloqueada. |
| 5 | MCP frente a esquema no coincidente | No ejecutado; no se sustituyó con una prueba contra código DEV ni con una comprobación del marcador Git. |
| 6 | Restauración en segundo entorno | No ejecutada; el respaldo verificado no cuenta como rollback. |
| 7 | Arranque, consulta e integridad tras restauración | No ejecutado. |

Se corrigió la transformación de ayuda CLI y el falso positivo de idioma del
comentario del entorno; al repetir el corte solo quedó el bloqueo de C3.
No se quitó el gate, no se activó el fallback para dar la prueba por pasada y
no se incluyó el laboratorio entero como parche. La siguiente ejecución debe
empezar otra vez en el paso 1 y ligar la evidencia a ambos artefactos finales.

## Segundo ensayo: C3 corregido y recuperación funcional

Esta sección sustituye el resultado del primer corte, no su registro histórico.
**Los smokes locales pasaron; no equivale a autorización ni a elegibilidad de publicación.**

- Corte DEV: `ebcfa31ab77d26a4ea1a0956e213bd30aad01881`. Base pública:
  `v1.2` / `1faef2f94cb104a967e2ca24dc8c3107bbbc5cc9`.
- Árbol: `f0a827501fd68dcfdfec693c131f6b1227242bb7a45c390eeec47f11ce749a4b`.
- Wheel `memory_biorag-1.3.0-py3-none-any.whl`: `471d8ed1fedddfdce2e0fe193bfb4993d0ae63ca8c469f716c0f020af68137c1`.
- Fuentes `MemoryBioRAG-Stable-v1.3.zip`: `e1fff0c5cca92baf0677c8b2521ad29cdd9a03f4e751698ac76534fd435bc6c0`.
  El ZIP es el formato fuente que emite este empaquetador; no se generó sdist `.tar.gz`.
- Entorno: Linux x86_64, Python 3.11.2, SQLite 3.40.1; venv de ensayo,
  dependencias QA ya instaladas, directorios de instalación temporales,
  HOME de ensayo, NLTK local. Instalar cada formato sin red ni dependencias nuevas.
  `release-manifest.json` y artefactos se conservaron localmente en
  `.stable-release/stable/releases/v1.3-20261206T002112Z-a542a247/` (ruta ignorada).

| Criterio | Resultado observado |
|---|---|
| Stable original y respaldo | Se usó el respaldo verificado del paso 2, tomado después del arranque funcional de `v1.2`; la base sintética tiene tres recuerdos. |
| Producto aislado | Staging `READY`, cero bloqueos; permanece advertencia de `deep-translator` opcional. Paquete instalado desde wheel y desde ZIP, en directorios distintos. Ambos reportaron `1.3.0` y el módulo C3 cargó desde la instalación, sin `docs/`. |
| C3 sin fallback | En los dos formatos se reprodujo la prueba del canal 2: el histórico dejó `v5` fuera; C3 puso `v5` primero. El subcaso negativo provocó explícitamente el fallback al retirar una tabla de prueba. Los dos JSON conservan los checksums congelados del cargador. |
| Migración de copia | Con el wheel, `core.lifecycle.prepare` llevó la copia de esquema 0 a 1; dos ejecuciones retornaron `ready`, esquema/integridad/FK `ok`, marcador exacto del commit DEV de ensayo. El candidato evocó el contenido original. Se ensayó el lifecycle, no el updater remoto. |
| MCP incompatible | Cliente MCP contra el wheel vía stdio, tool `recordar`: `initialize` respondió, el tool rechazó esquema 999 con `isError=true` y `SCHEMA_NEWER_THAN_CODE`; el SHA-256 de la copia incompatible no cambió. El tool devolvió el recuerdo en la copia migrada (`isError=false`). El rechazo ocurre en el tool, no al negociar la sesión. Estas llamadas por stdio complementaron la prueba de almacenamiento realizada antes de restaurar. |
| Restauración aislada | Se copió el respaldo original a otro directorio con HOME propio, sin usar la copia migrada. Coincidió el SHA-256 del respaldo antes del arranque. |
| Arranque anterior | Código exportado de `v1.2` arrancó sobre la restauración, consultó 3/3 recuerdos, integridad `ok`, cero violaciones FK y esquema 0. |
| Pruebas focalizadas | 49 pruebas y 8 subtests pasaron antes del corte. Los hashes de los artefactos de ensayo se recalcularon después de las pruebas y coincidieron. |

**Límite:** esto cierra el bloqueo de C3 y demuestra migración y recuperación
sobre una base sintética pequeña. No certifica representatividad, actualización
remota ni un job con aprobación técnica de publicación. Para el cierre formal,
repetir el ensayo estricto con una base sintética representativa y con la prueba
MCP por stdio antes de la restauración; usar los mismos artefactos por hash o
revalidar si cambian. No se creó ningún tag, no se publicó y no se tocó una base viva.
