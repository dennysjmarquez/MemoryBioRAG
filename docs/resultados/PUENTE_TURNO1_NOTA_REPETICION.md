# Turno 1: motivo de la repetición

Se conservan dos registros separados. En `puente_manual_turno1.json`, el brazo sin sugerencia ofreció el destino correcto en dos llamadas. La salida original del brazo con sugerencia, recibida después de una copia truncada, seguía siendo JSON inválido por comillas internas no escapadas; no se reparó ni ejecutó. No hay ahorro pareado en ese intento.

El usuario repitió el mismo turno con sesiones nuevas, mismo protocolo y copias limpias. `puente_manual_turno1_repeticion.json` conserva las respuestas válidas: dos ofertas correctas, dos llamadas por brazo, cero ahorro. El modelo declaró uso de la sugerencia en el brazo que la recibió. No son dos casos independientes; la repetición no reemplaza el error del primer intento.
