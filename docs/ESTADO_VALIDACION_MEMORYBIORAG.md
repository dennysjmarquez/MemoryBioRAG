# MemoryBioRAG: estado de validación técnica

**Veredicto: listo para evaluación técnica, no certificado externamente.**
Este documento separa resultados reproducibles de requisitos aún abiertos.
No implica aprobación de Google ni autoriza una activación en producción.

| Frente | Evidencia disponible | Qué falta para cerrar |
|---|---|---|
| Regresión canónica | Gate aprobado: 921 casos cargados, 875 consultas de recuperación, R@5 100 %, 0/40 falsos positivos. C3 y Fuerza activos; ranker no entrenado. | Repetir en la configuración final si cambia el motor o se activa el ranker. |
| Recuperación por pistas | Tevrana: fragmento verificado en dos llamadas frente a no recuperado por el histórico. | Validación independiente: rescate nuevo, cero pérdidas protegidas y sin aumento de falso soporte, con máximo tres llamadas. |
| Nacimientos en comunicaciones | Contraste pareado en sombra. El selector encontró 81 pares disjuntos en este snapshot bajo las exclusiones del piloto. | Completar desarrollo y, si hay candidata, confirmación. Ampliar la muestra con otro snapshot autorizado para evaluar el límite de pérdidas. |
| Dormidos | De 103 raíces, 4 cambiaron top‑5 tras despertar y 1 perdió un vecino; ningún manual perdido. | Verificar por MCP la fuente y la abstención en la llamada posterior al despertar. |
| Comparación competitiva | Piloto con HippoRAG oficial: hubo victorias y derrotas por caso. | Misma máquina, BioRAG completo, escalas 1×/10×/100× y medición pareada de evidencia, recursos, costo y latencia; controles BM25 y denso. |

## Regla de publicación

Publicar manifiestos y versiones, configuración, comandos, resultados por
caso sin contenido privado, pérdidas y resultados negativos. No publicar una
candidata como ganadora si no supera los criterios fijados antes de evaluar.
Para una certificación externa se necesita un evaluador y un alcance definidos;
un gate interno aprobado no los sustituye.

- [Protocolo de comparación y gate oficial](PROTOCOLO_COMPARACION_MEMORIA_ASOCIATIVA.md)
- [Comunicaciones, auditoría de dormidos y seguimiento por MCP](PILOTO_FUERZA_VINCULO_MCP.md)
- [Auditoría de ruido y evidencia](TRIAGE_RUIDO_RECORDAR.md)
