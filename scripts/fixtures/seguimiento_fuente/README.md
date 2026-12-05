# Piloto congelado: mención frente a fuente

Cuatro episodios sintéticos: mención, título con prefijo compartido, fuente
no presente y dos documentos incompatibles con el mismo título sin contexto
para desambiguar. Ninguno usa la base privada ni gold durante la búsqueda.
Una consulta inicial top‑1, dos seguimientos como máximo. Comparar seguimiento
normal top‑1, top‑3 conservando primer resultado, y top‑3 con comprobación:
aceptar exactamente un encabezado «Expediente NOMBRE.» que iguale la consulta
normalizada; múltiples coincidencias o ausencia se abstienen, solo dentro de
lo recuperado (no implica unicidad global). El redactor extractivo es común,
y no cita la raíz que solo menciona el expediente. Verificar fuente y fragmento
solo al puntuar. Exigir algún rescate frente a normal y frente al control
pareado top‑3, sin perder fuentes ni aumentar falsos respaldos. No editar
corpus según resultados. No extrapolar a títulos libres, a agentes LLM ni
atribuir la mejora al canal 2: el caso a aislar es el seguimiento.

El piloto aísla el seguimiento usando solo la mención en el texto de la raíz.
El redactor cita literalmente el candidato elegido; el baseline no cita su
propia raíz, pero no verifica el encabezado de otros candidatos. Se exige el
mismo pool MCP top‑3 en el primer seguimiento del control y la variante.

Primer intento abortado sin informe: la extracción de menciones podía incluir
la prosa posterior al nombre y enviar una clave inválida a MCP. Corrección
común a todos los brazos: extraer una palabra tras «expediente», que es el
formato de alias de esta fixture; el encabezado se compara completo. No se
modificaron las preguntas, documentos ni criterios.

## Segundo lote congelado: `validacion_top3.json`

Documentos sintéticos con alias nuevos, derivados de las mismas categorías;
no es una confirmación independiente. Bravena aumenta la coincidencia de la
mención con la pregunta para buscar una fuente fuera del puesto 1. Mantener la
política anterior, el mismo presupuesto y el pool top‑3 pareado. Criterios:
una ganancia contra ambos controles, cero pérdidas de fuentes y no aumentar
falsos respaldos. No cambiar C3, Fuerza, el ranking ni el gate.
