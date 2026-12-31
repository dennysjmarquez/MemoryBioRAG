# V2.1 — decisión de viabilidad antes de la captura

**No iniciar la captura.** Esta adenda, anterior a datos prospectivos,
registra el resultado de la [sonda histórica](SONDA_VIABILIDAD_RUTAS_V2_1.md).
No sustituye el [prerregistro v2](PROTOCOLO_RUTAS_EPISODICAS_V2.md) por un
examen más pequeño ni autoriza ejecución. No se reajustan umbrales o mínimos.

| Ventana UTC (2026, fin exclusivo para bloques completos) | Búsquedas examinadas | Candidatos que pasan el filtro parcial | Admitidos con consultas de enseñanza |
|---|---:|---:|---:|
| 4 jun–30 jul (56 días) | 586 | 0 | 0 |
| 30 jul–24 sep (56 días) | 1.014 | 0 | 0 |
| 24 sep–31 oct (cola parcial, sin extrapolación) | 1.093 | 2 | 1 |
| 4 jun–24 sep (112 días, deduplicado) | 1.600 | 0 | 0 |
| 168 días | No computable | — | — |

La cabecera parcial (3 jun) aportó una búsqueda y ningún candidato. El
operador informó 138 registros no parseables sin fecha asignable. De los dos
candidatos únicos de la cola, uno se admitió en enseñanza; el otro ya mostraba
el objetivo en su primera página. Sin tercera formulación preparada, no se
verificó fallo base en ella ni antes ni después de `sueno`. Tampoco se evaluó
N1/N2. Por ello **no se conoce el número de elegibles completos en el
historial**; uno fue admitido entre los dos candidatos parciales revisados.
No se ejecutaron consultas reservadas con rutas, no se inició la captura y
no se estiman tasas futuras con estos resultados incompletos.

## Decisión y condiciones que se conservan

La sonda no justifica ampliar a 112 días, inventar una duración de 168 días
ni bajar el mínimo de 20 admitidos. El ajuste es **suspender el inicio de la
captura**, sin fijar otra duración. Para reconsiderarlo, primero hace falta
un ejecutor de preflight fiel al v2 y una estimación de viabilidad que complete
sus etapas. No repetir v1 ni incorporar casos vistos en un banco confirmatorio.

- Negativos: aplicar [N1, regla mecánica de plausibilidad](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md#n1-negativo-plausible--regla-mecánica)
  sobre todo el dominio pertinente; según [N2](PROTOCOLO_RUTAS_EPISODICAS_PRERREGISTRO.md#n2-la-comprobación-de-cero-sugerencias-es-resultado-no-filtro),
  las sugerencias en negativos son un resultado, nunca un filtro de selección.
- Si en un examen válido la regla actual emite errores en **menos de cinco
  negativos**, reportar tasa, numerador, denominador y **límite superior
  Wilson bilateral del 95 %** como hallazgo descriptivo. La comparación
  sigue siendo no concluyente; no prueba que una alternativa sea mejor.
- La copia inicial excluye como objetivos y controles elegibles los recuerdos
  creados durante la captura. Registrar ese costo como conteo de exclusión;
  alargar la ventana no reincorpora esos recuerdos y puede aumentar el desfase
  de la copia frente a la operativa.
