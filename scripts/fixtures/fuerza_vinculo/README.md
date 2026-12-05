# Protocolo congelado antes de correr

Dos episodios sintéticos nuevos, ambos de sesión. El primero repite el par de
palabras compartidas en los distractores para intentar quitar señal léxica. El
segundo reserva cuatro plazas manuales, dejando la fuente protegida competir
por el quinto puesto contra el nacimiento. No retocar los textos tras ver resultados.

- Validez: mismo enlace nuevo tipado, grafo previo intacto, raíz aislada y misma
  política con máximo 3 llamadas. Cualquier excepción invalida la corrida.
- Cobertura: informar si se observan agujas todas cero, peso bajo el tope y
  gold histórico exactamente quinto. Si faltan, no dar esa comprobación por cumplida.
- Protección: cero pérdidas de pistas gold visibles históricamente. Informar
  pérdidas de fuente aparte; ninguna mejora neta puede compensarlas.
- Utilidad: contar solo concepto fuente con el fragmento esperado; exigir al
  menos una ganancia pareada y cero pérdidas de fuente para evidencia favorable
  en estos casos. No generalizar fuera de esta fixture ni cambiar producción.

```sh
python3 scripts/qa_fuerza_vinculo_mcp.py --fixture scripts/fixtures/fuerza_vinculo/confirmacion.json --json /tmp/fuerza-confirmacion.json
```

## Segundo lote congelado: comunicaciones

`comunicaciones.json` aplica el mismo criterio. Melvara usa cuatro enlaces
manuales sin marcadores y un gold automático preexistente: el nacimiento de
comunicaciones queda bajo .50 en el control. Vardena intenta producir señal
no nula sin tope con vocabulario compartido y términos propios recurrentes.
Registrar si ambas condiciones se cumplen, sin ajustar la fixture tras correr.
