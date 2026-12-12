# QA de prepublicación cortical — 11755a0

Evaluado `11755a09db52e549d7977c12b735c35ed2481949` sobre el snapshot oficial `qa_escape_qcr_20260811.db`, usando exclusivamente copias. Función experimental en sombra, no un cambio en la búsqueda habitual.

- El primer intento desde `git archive` (20:08:25–20:13:45 UTC, 2026-12-08) falló en dos E2E del actualizador porque el origen de pruebas no era un repositorio Git. No llegó al control canónico.
- Checkout Git desechable del mismo commit (20:14:02–20:34:02 UTC): **1276 pruebas y 86 subpruebas aprobadas**; pasaron las fases previas a la evaluación canónica. Límite explícito de 1200 s alcanzado después de `915/921`, sin dictamen. Ningún caso se excluyó.
- Repetición `./scripts/run_qa_suite.sh --qa-only` sobre copia fresca (20:34:11–20:47:29 UTC, 798 s): **921/921, salida 0, GATE OK**. Métricas clásicas del gate: 875 consultas positivas, Recall@5 100 %, Recall@1 93.03 %, MRR 0.9566, 0 falsos positivos en 40 negativos. El MRR 0.9707 de la vista complementaria no es el MRR clásico del gate.
- Smoke del paquete instalado ya verificado: `biorag evidencia-sombra` devuelve un solo JSON con salida 0 y deja intacto el respaldo de prueba.

## Límite del dictamen

Se cubrieron las fases del protocolo oficial en corridas separadas, no una única ejecución monolítica verde. Queda pendiente la prueba conjunta de evidencia real sobre la copia local del usuario con su pedido, política y confirmaciones. El resumen real anterior aprobó rutas, colisiones y revocación pero omitió el modo conjunto. El banco real aún no contiene casos relevantes fuera del pool bruto (`0/0`). La QA canónica no sustituye estos dos controles. No se publicó, activó ni modificó la base viva, Master ni Stable.
