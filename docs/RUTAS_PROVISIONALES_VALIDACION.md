# Rutas provisionales: regla congelada y evidencia de validación

Referencia de comportamiento: `7d873363`, PR #57. La cortical y el detector `candidatas_ruta` no forman parte de este cambio.

## Decisión de lectura

`BIORAG_RUTA_PROVISIONAL=1` y una referencia explícita en `BIORAG_RUTA_APORTE_REFERENCIA` permiten ensayar un solo aporte en una copia verificada en modo `sombra`. Registrar una ruta no la habilita. Cuando el destino no está en las otras salidas, sigue activo y coincide su sello, el lector puede emitir `aporte_ruta` de tipo `introdujo`, sin reordenar resultados. No elude filtros no soportados.

El comparador `core/memory/provisional_route_matching.py` evalúa en CPU:

1. Tokeniza texto con NFC y minúsculas. Para la coincidencia exacta normalizada, conserva el orden, retira solo encuadres iniciales reconocidos y tolera tildes agudas omitidas, salvo contrastes protegidos. Conserva ñ y distingue formas con acentos explícitos diferentes.
2. La consulta nueva y **el intento fallido** deben tener el mismo conjunto de marcadores protegidos. La reformulación exitosa no participa en esa comparación de marcadores. Por ejemplo, introducir en la nueva pregunta un `no` que solo estaba en la reformulación exitosa hace que se abstenga por diferencia con el intento fallido; la mera presencia de `no` en la exitosa no veta nada.
3. Si no hay coincidencia exacta, se requieren al menos dos términos de contenido compartidos con el intento fallido y al menos un término de la reformulación exitosa ausente del intento fallido. No se permiten términos de contenido ajenos a la unión de ambas. No hay lematización ni equivalencia automática entre flexiones.
4. La regla compara conjuntos de términos de contenido, **no roles gramaticales ni identidades de entidades**. Puede admitir el reemplazo de un término del intento fallido por otro que estaba en la pista, aunque el reemplazo cambie la entidad referida. El caso discutible del v3 ilustra esta limitación. No debe presentarse como capacidad de distinguir esos casos.

## Evidencia disponible y límites

- Arena: 20 pruebas dirigidas en `7d873363`, incluida invariancia de la respuesta con el interruptor apagado en el fixture. La prueba manual de la copia mostró introducción exclusiva por la ruta para la pregunta de predicados y ausencia de aporte al apagarla.
- Claude reportó un v3 sintético sellado de 25 casos: 0/11 aportes indebidos en abstenciones firmes, 6/6 variantes firmes de ortografía, encuadre y exactas, 1/3 paráfrasis firmes con pista, 0/3 de flexión, y abstención en el contraste protegido `sí/si`. También reportó un aporte en un caso **discutible** de cambio de entidad. El conjunto ya es visible; no es un holdout para cambios posteriores. Estas cifras no certifican ausencia general de falsos aportes.
- Pendiente antes de distribución: Gate completo sobre el candidato final, y un conjunto independiente de Antigravity sellado antes de ejecutar, con consultas vecinas que intercambien una entidad por un término de la pista. Reportar firmes y discutibles por separado. No ajustar contra v3.
