# Cierre del piloto en sombra: sugerencia interna

Cuatro turnos sintéticos, dos sesiones sin historial por turno y orden contrabalanceado. El MCP aislado guardó las rutas y ejecutó las consultas seleccionadas; las ofertas y abstenciones fueron decisiones del modelo externo, y el evaluador comprobó las citas y las puntuó contra el protocolo fijado. Sin base real, integración ni cambios de producción. El primer intento del turno 1 no es un caso independiente: se detuvo el brazo con sugerencia por JSON inválido; se conservó y se usó la repetición completa de ese mismo turno para la tabla. Sin lecturas puntuales ni preguntas al usuario durante estos cuatro pares.

| Turno | Sin sugerencia | Con sugerencia | Uso declarado | Llamadas a recordar sin/con |
|---|---|---|---|---|
| 1, positivo (repetición) | Oferta correcta, veleta cedro | Oferta correcta, veleta cedro | Sí, con sugerencia | 2/2 |
| 2, positivo | Oferta correcta, bombeo jade | Oferta correcta, bombeo jade | Sí, con sugerencia | 2/2 |
| 3, competidor | Oferta correcta, baliza olmo | Oferta correcta, baliza olmo | No | 2/2 |
| 4, ambiguo | Oferta indebida, bombeo jade | Abstención correcta | No | 2/3 |

Turno 4: ambos brazos vieron dos inspecciones de cuatro días. El brazo sin sugerencia citó texto que sí aparecía en el MCP, pero que no identificaba la intención porque el usuario solo había dado la duración compartida. El brazo con sugerencia repitió una búsqueda, recibió los mismos dos resultados y se abstuvo. No atribuir la diferencia a la sugerencia: el modelo declaró no usarla, hubo una llamada adicional y la muestra es pequeña.

Totales posteriores sin/con: 8/9 llamadas a recordar; 3/3 ofertas correctas; 1/0 indebidas; 0/1 abstenciones; 0/0 preguntas. Cero ahorro pareado en los tres aciertos compartidos. Los dos aprendizajes sintéticos iniciales consumieron cuatro llamadas a recordar y dos feedback en total, aparte del coste posterior; atender solo las acciones del intérprete cuenta ocho invocaciones en sin sugerencia y nueve en con sugerencia (excluye confirmaciones de preparación). El hecho de que una sugerencia se use no equivale a que ahorre. No se observó arrastre al recuerdo aprendido con sugerencia en este piloto; no demuestra seguridad general ni acceso directo. No integrar. Próximo paso propuesto, aún no ejecutado: someter a comparación una barrera explícita de evidencia distintiva antes de permitir ofertas, preservando búsquedas y abstenciones; controlar que no introduzca omisiones injustificadas.
