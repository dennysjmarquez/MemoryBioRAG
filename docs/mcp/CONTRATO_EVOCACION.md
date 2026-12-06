# Contrato de evocación para agentes

BioRAG da continuidad al trabajo: permite recuperar una decisión y también seguir pistas cuando no recordamos cómo se nombró. No es un registro perfecto de lo vivido. Distingue el contenido recuperado, la inferencia y lo que aún no sabes.

## Política propuesta para el prompt y los recordatorios

```text
AL RECIBIR una tarea:
  SI la evidencia de la conversación basta:
    responde; no fuerces una consulta para cumplir un ritual.
  SI la tarea depende de recuerdos anteriores:
    SI la pista es un período: usa desde y hasta.
    SI la pista es un tema: empieza con recordar y sustantivos concretos.
    SI la pista es una propiedad del recuerdo: considera dimensiones válidas.

AL LEER resultados:
  SI el contenido responde con evidencia: úsalo y detén la búsqueda.
  SI solo aparece un vecino: trátalo como pista; no como confirmación.
  SI sabes que buscas algo pero no te sale la palabra:
    prueba una ráfaga con pistas distintas: objeto, lugar, momento,
    persona, problema o expresión equivalente, según el caso.
    Examina el contenido recuperado; no tomes el primer puesto como prueba.
  SI ya hubo ráfaga y no alcanza: cambia de pista, no repitas la misma llamada.
  SI ninguna pista útil queda: di «no lo recuperé con esta búsqueda».

AL CERRAR:
  no escribas por un aviso ni por un resultado vacío;
  conserva solo aprendizaje duradero cuando la tarea lo autorice.
```

## Qué no debe perder la ráfaga

La ráfaga emula la **punta de la lengua**: explorar pistas alternativas hasta que una permita reconocer el recuerdo. No se reduce a repetir sinónimos ni se convierte en el primer paso de toda tarea. Tampoco es de solo lectura: el motor busca también candidatos dormidos y puede reactivarlos, actualizar su peso y crear enlaces. Puede reactivar candidatos antes de que el agente vea el resultado final; no prometas que solo se despiertan los visibles ni que una lista de enlaces vacía significa que no hubo cambios.

Ejemplo: «No recuerdo el nombre de la sesión; sí recuerdo que fue de madrugada y trataba de un respaldo». Si conoces el intervalo, empieza por fechas. Si no basta, prueba pistas como el objeto que se restauraba, la herramienta y el síntoma. No inventes el ambiente si los registros no lo describen.

## Límites del cambio

Este documento no activa instrucciones nuevas ni cambia el motor, el ranking, C3, las reglas de despertar ni los plugins. Antes de sustituir el texto activo, probar en copias aisladas: respuesta con evidencia ya presente, recuperación cronológica, consulta temática directa, recuerdo dormido rescatado con una pista alternativa y ausencia sin escritura solicitada. Registrar tanto la recuperación como los cambios de estado; no medir solo si la respuesta suena convincente.
