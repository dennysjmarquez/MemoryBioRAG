# Requisitos futuros: cortes y paquetes Stable auditables

**Estado: diseño pendiente; no autoriza publicar, crear tags ni aplicar migraciones.** DEV es la fuente de trabajo y Stable el producto distribuido. No mantener dos árboles fuente a mano. Un corte identifica un commit, no «todo lo nuevo en el disco»; pueden pasar muchas versiones DEV entre dos Stable. Ninguna instrucción de este documento requiere crear otra rama en un entorno de trabajo que no lo permita.

## Registros distintos, una sola política de selección

| Registro | Para qué sirve |
|---|---|
| Git | Fija lo que existía en el commit elegido: altas, modificaciones y bajas. |
| Nota de cambio | Explica impacto, compatibilidad, recursos, variables y migraciones; no selecciona archivos. Usar el changelog existente mientras no haga falta automatizar notas individuales. |
| `release_manifest.toml` | Política mantenida junto al código: qué es producto, qué se excluye por seguridad y qué recursos son obligatorios. `.gitignore` no sustituye esta política. |
| Expediente generado del corte | Prueba qué se incluyó realmente y qué cambió frente a Stable. Reusar `manifest.json`, `TREE_SHA256`, `report.md` y `release-manifest.json`; no mantener otra lista manual de rutas. |

## Contrato del futuro comando de preparación local

1. Recibir **commit DEV**, **tag Stable de base** y **versión Stable candidata** explícitos e independientes. Resolver los refs a hashes completos. Preparar a partir de un árbol aislado del commit, sin modificaciones ni archivos sin commit. Si la revisión de origen no es verificable, bloquear. El staging actual inspecciona el árbol de trabajo: no confundir esa capacidad con este requisito futuro.
2. Aplicar una única política de inclusión; reportar inclusión, generación, exclusión y bloqueo con motivo. Bloquear rutas ambiguas en alcance distribuible y recursos requeridos ausentes; no bloquear por documentación de investigación explícitamente excluida. El escaneo de secretos complementa las exclusiones, no ofrece garantía universal.
3. Comparar **el árbol Stable publicado** con **el árbol candidato ya transformado**, por ruta y hash: altas, cambios y bajas. No comparar tags de repositorios diferentes como si compartieran historial ni asumir que un diff DEV define el paquete. Si falta la base verificable, bloquear el diff; una primera publicación requiere un modo explícito distinto.
4. Preparar un **paquete completo** y su informe de diferencias, no un parche de archivos recientes. Registrar commit, base pública, versión candidata, hash del manifiesto y árbol, inventario por formato y hashes de artefactos. Si cambia cualquier entrada vinculada, regenerar y revisar; no sustituir el artefacto aprobado por otra build.
5. Probar instalación limpia y actualización desde una base Stable soportada, sobre SQLite desechable, con el entorno y configuración fijados. Comprobar recursos reales y comportamiento, no solo arranque. Para C3, cargar código y pesos empaquetados y distinguirlo del orden histórico; un fallback no cuenta como éxito. Validar por separado ZIP y wheel; no ofrecer un formato que omita componentes requeridos.
6. Pasar por `core.lifecycle` y el contrato de backup/recuperación ya existente; no duplicar migraciones. Declarar preparación requerida, compatibilidad, acción manual y evidencia. Probar migración aditiva, segunda ejecución idempotente, preservación de recuerdos e integridad y recuperación frente a fallo. Bloquear cambios destructivos o no recuperables hasta tener procedimiento ensayado y autorización explícita. Un aviso de versión no autoriza tocar la base.
7. Emitir un expediente local con resultado `READY` o `BLOCKED`, comandos y salidas de pruebas, motivos y alcance. **`READY` no publica.** Cualquier promoción posterior debe comprobar que coincide con el candidato y hashes aprobados, y exigir autorización separada. Sin publicación automática por tag ni traslado de memoria, secretos o archivos de una instalación viva.

## Pruebas de aceptación antes de declarar el flujo listo

- Un módulo nuevo incluido y un recurso obligatorio omitido: el primero aparece en el inventario; el segundo bloquea incluso si existe fallback.
- Archivos ignorados, privados o ajenos al producto no entran; cambios locales no alteran un candidato fijado. Mismo commit, política, herramientas y entradas reproducen el mismo árbol. No afirmar identidad binaria de paquetes sin medirla.
- El informe distingue alta, cambio y baja frente a un Stable conocido; una modificación posterior a la aprobación invalida el hash.
- Suite, gate canónico e invariancia de corpus según `AGENTS.md`, más instalación y actualización desde artefactos sin depender del checkout DEV. Registrar plataforma y límites; no afirmar cobertura no ejecutada.

Punto de partida: [cierre v36.3 y bloqueo de C3](CIERRE_VERSION_36_3.md#hallazgo-de-empaquetado-que-debe-resolverse-antes-de-stable), [operación y ciclo de vida](ACTUALIZACIONES_Y_CICLO_DE_VIDA.md) y protocolo de publicación de `AGENTS.md` §11. No se implementó ni se publicó el flujo en este cambio documental.

## Primera implementación: corte inmutable y diff local

`stage_stable.py` ofrece el modo de corte con los cuatro argumentos siguientes:

```sh
python scripts/stage_stable.py --source-commit "$DEV_SHA" \
  --stable-repo "$CLON_STABLE" --base-tag "$BASE_STABLE" --version "$CANDIDATO"
```

Usar un clon local cuyo origen y tag se hayan verificado; el script no
consulta la red ni autentica el origen por su cuenta. Resuelve refs a commits
completos y comprueba cada blob del archivo Git. Ignora cambios locales al
construir desde el commit, conserva el checkout y no cambia refs. El informe
registra SHA DEV, SHA de política, tag y SHA de base y diferencias del árbol
transformado por ruta y contenido. El modo anterior de vista previa de
trabajo sigue disponible, no es el flujo recomendado para un corte formal.

Con C3 presente, el staging comprueba que el cargador funciona en el árbol
aislado, sin depender de recursos DEV; si falla, bloquea. Esto no es aún la
prueba de instalación de cada formato ni el smoke que distingue su orden del
histórico. El empaquetado sigue siendo el paso local posterior con el hash
revisado. Faltan el ensayo automático por formato y la actualización
completa desde una instalación Stable de referencia. No se cambió el
lifecycle: prepara `database-schema`, verifica esquema, integridad y FK,
y solo después registra y relee el identificador exacto de actualización.
`PRAGMA user_version` controla compatibilidad de esquema; no es el tag de
producto ni el marcador de actualización. No se implementaron migraciones
nuevas ni se ejecutó el actualizador sobre una base viva.
