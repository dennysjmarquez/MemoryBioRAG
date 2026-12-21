# Despliegue de rutas en el MCP habitual

**Candidato parcial, no instalar.** Se implementó únicamente entrega experimental en stdio. `BIORAG_RUTAS_MODO=off` (por defecto) conserva el comportamiento anterior. `deteccion` vincula la observación al objeto de sesión MCP real y devuelve `candidatas_ruta` sin argumentos de veredicto; no abre permisos ni escribe candidatas o rutas. En este modo no se conecta el flujo latente que aprende por otras señales; el catálogo y la búsqueda base no se alteran. `BIORAG_RUTAS_CORRECCION=0` suprime la nueva emisión. SSE no habilita este flujo. Seleccionar un modo no implementado en stdio falla al construir el servidor. Ninguno de estos controles sustituye las comprobaciones de restauración, aislamiento y compatibilidad de un despliegue.

## Verificación focal con datos inventados

```
python3 -m pytest tests/test_normal_mcp_route_detection.py tests/test_pilot_bridge_stdio.py tests/test_route_verdict_mcp.py -q -ra --tb=short
```

Se usa el catálogo normal sobre stdio real, sin ejecutar el main habitual ni lanzar daemon o modelo. Se comprueba igualdad byte a byte entre selector implícito y `off` explícito en los marcos probados; la candidata aparece en la reformulación, no altera el JSON base, no expone `confirmar_ruta` y no deja filas de veredicto ni custodias. Esto no equivale a igualdad de todo el contrato respecto del baseline, suite completa, Gate final ni prueba del cliente OpenCode.

## Pendiente antes de decidir instalación

- `sombra`: persistencia privada separada del sistema que consume `sueno`, justificación humana, auditoría y estados terminales sin promoción. Probar que cambiar modo/reiniciar no pueda promover el historial de sombra.
- `promocion`: consentimiento explícito del modo y confirmación inequívoca vinculada a una candidata vigente; recibo de promoción verificable por ruta, independiente del acuse de registro. Nunca anunciar éxito por un mero acuse. Medir sugerencia/rescate/uso verificado por separado y permitir revisión y revocación con evidencia local, sin exportar frases o identificadores.
- Preparar instrucciones del agente y procedimiento de respaldo consistente y restauración en copia. Revisar `.route-owners`, exclusiones de exportación y funciones del núcleo tocadas. Antes de proponer despliegue, suite completa, Gate y comparación raw contra el baseline sobre el commit final exacto.
- Criterio futuro del piloto: siete días o diez promociones; una ruta mala se revoca, dos detienen el piloto. Una promoción sin permiso, fuga de ámbito o resultado no verificable detiene de inmediato. No activar por defecto ni actualizar la instalación habitual sin autorización aparte.
