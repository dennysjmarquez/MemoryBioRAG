# Auditoría 4A.3 — qué se puede concluir y qué falta

Esta nota no modifica v1.3 ni autoriza un veredicto. La operación y la revisión se hacen en esta rama por el mismo agente: revisión reproducible, no certificación independiente.

## Evidencia reutilizada

Los 96 JSON de `resultados/brazos/` y `resultados/seleccion_validacion.json` documentan una selección sin brazos aptos. G0 queda por defecto. Solo el criterio 4 excluye G6, G12 y E12. Para el recuento diagnóstico se agrupan rondas numéricamente consecutivas con `reinicio=true` dentro de cada corrida; el total de dichas marcas coincide con `stats.memoriza` en las 96 corridas. Una ronda sin marca corta la racha. Resultado (disparos/episodios): G0 42/21, G6 175/89, G12 223/105, G24 252/101, E0 24/4, E6 93/34, E12 85/27, E24 104/43. Cambiar solo el recuento no habilita a los tres brazos. La alerta mide una brecha, no demuestra memorización. Los artefactos no retienen los rankings de todos los retadores vetados.

## Dos QA diferentes

- **Regresión del motor:** snapshot `snapshots/qa_escape_qcr_20260811.db`, gate oficial intacto y copia aislada. No comparar el resultado oficial con los números de otra base. El informe local aportado muestra que la primera neurona subió R@1 de 90,40 % a 93,83 % (33 altas, 3 bajas), con Recall@5 idéntico por permutar los mismos cinco. El gate rojo de esa corrida se refiere a Recall@5 por categoría en una base distinta y no demuestra daño causado por la neurona. No se necesita la DB privada para esta auditoría.
- **Calidad del canal 2:** medir por raíz qué vecinos elegibles entran, dónde queda el objetivo y qué se entrega en `asociaciones_enriquecidas`; separar orden manual, ancla de Ciclo 3 y residual permitido. El benchmark global del canal 1 no valida el orden anidado. Los artefactos de Ciclo 3 y 4A.3 siguen siendo evidencia de laboratorio, no de integración.

## Contrato previo para una prueba sintética de integración

Mismas raíces, candidatos pertinentes, configuración y modelo congelado. Probar igualdad exacta de salida al añadir nodos activos y aristas sin extremos en las raíces consultadas, y al permutar el orden de inserción, sin cambiar identidades ni datos pertinentes. Registrar N, cantidad de aristas incidentes, tiempo y orden efectivo; no asumir costo O(1). Comparar el fallback con el orden manual de la misma entrada. Un empate sin desempate estable es un caso de prueba, no un fallo medido aquí. Si el objetivo es conservación estructural del top-5 como en canal 1, permutar los mismos cinco lo garantiza pero renuncia al rescate desde fuera; si se permite cambiar la membresía, reportar entradas/salidas por caso y no prometer esa garantía.

Pendiente: prueba sintética, contraste de calidad con material autorizado y QA oficial. No se vuelven a correr las 96 corridas para este diagnóstico. Cualquier enmienda experimental se fija antes de medir; no abrir Guardia J1, J2, A7 ni ejecutar 4A.4 bajo esta nota.
