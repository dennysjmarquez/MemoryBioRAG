# Rutas por pistas: regla de trabajo

Estado: regla aprobada para construir un candidato experimental; no es un resultado ni autorización de despliegue.

- La ruta conserva las claves estrictas existentes. El servidor elige determinísticamente hasta cuatro fragmentos (pueden ser cero) de la pregunta anterior a la recuperación, declarada literal por el agente; el servidor no autentica esa procedencia. No usa la consulta técnica ni el texto del destino para inventar pistas.
- Al confirmar una recuperación elegible, cada fragmento candidato se prueba por separado contra la búsqueda ordinaria, sin aportes de ruta. Si el destino ya es visible, el fragmento es redundante y no se conserva. Si la comprobación falla o no está disponible, no se guarda el fragmento; no se rechaza la ruta estricta. La comprobación debe ser aislada y no causar aprendizaje ni escrituras de búsqueda sobre la base operativa.
- Se mide la distinción entre preguntas guardadas y destinos competidores; la frecuencia en el corpus es señal complementaria. Una palabra ausente del corpus no es automáticamente débil ni automáticamente decisiva. El ensayo incluye vocabulario ausente, pistas redundantes, ambigüedad, otra entidad y negación.
- Solo se ofrece si el destino no era visible. Como máximo un aporte separado, con tipo propio para pistas, motivo verificable y contadores diferenciados de las claves estrictas. Ante evidencia débil, competencia o contradicción, abstenerse. El rechazo se atribuye a la oferta, sin castigar el recuerdo ni pausar automáticamente la ruta.
- Antes del ensayo ciego se fijan la fuente de equivalencias locales, umbrales, muestra y criterio de éxito, formato de solo conteos y sellos de juegos independientes escritos por los revisores. El filtro de 20+20 no equivale a validación final. El informe incluirá fallos.

No cambia ranking, cortical, `candidatas_ruta` ni valores por defecto. Sin base real, Athena, modelos externos ni fusión. Los cambios de prompts y skills se revisan por separado.
