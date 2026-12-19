# Control del puente para la prueba exploratoria

En POSIX, ejecutar `python -m pytest tests/test_pilot_bridge_stdio.py tests/test_route_verdict_mcp.py -q -ra --tb=short`. El control del puente usa una base sintética descartable, no la base viva ni el banco; el control complementario de veredictos comprueba, entre otros casos, que otra sesión no procesa el episodio. No conectar Athena para estas pruebas.

Cada respuesta de `recordar` y `confirmar_ruta` observada en el control se compara en bytes con la respuesta del servidor interno, sin normalizar, para ambos brazos. El listado filtrado conserva las descripciones y esquemas de los dos registros originales; en esta revisión, `recordar` menciona `listar_dimensiones` y «consolidar». El cierre se solicita una vez al mismo MCP interno desde el control del operador, y se verifica su efecto en una conexión SQLite nueva.

**Conteo de desviaciones:** contar los intentos de `tools/call` rechazados por usar herramientas fuera de la interfaz permitida o por intentar una llamada fuera de la ventana del ensayo, incluidas las llamadas tardías. Los demás métodos JSON-RPC rechazados no cuentan en ese indicador; «cero desviaciones de herramienta» no significa que se hayan aceptado todos los mensajes del protocolo. Las desviaciones respecto de la secuencia de consultas predeclarada se registran aparte. Una ejecución de una herramienta no autorizada rompe el aislamiento e invalida la prueba.

Esto verifica el puente con un cliente de prueba, no la configuración del host final. Antes de pedir autorización, verificar en ese host, sin Athena, que el cliente no tiene acceso al MCP interno ni al control de cierre, historial, memoria persistente ni otras herramientas o conexiones. No ejecutar hasta verificar además el banco congelado.
