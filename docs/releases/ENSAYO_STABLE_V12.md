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
