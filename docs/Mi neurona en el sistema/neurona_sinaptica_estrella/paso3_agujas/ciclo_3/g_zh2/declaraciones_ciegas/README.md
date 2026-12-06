# Declaraciones ciegas de G_zh2 (Ciclo 3b)

Aquí va el archivo que escribe la **sesión aislada**: `ciego_gn_zh2.jsonl`, con una línea por cada recuerdo de
`../paquete_ciego/recuerdos_gn_zh2.jsonl`. El contrato está en `../paquete_ciego/INSTRUCCIONES_ESCRITOR_CIEGO_G_ZH2.md`.

Cuando llegue, y antes de cualquier medición:

1. `python ../prueba_zh2.py validar_gn_zh2`, que debe salir con código 0;
2. commit y push del archivo;
3. solo entonces, `python ../prueba_zh2.py final_zh2`: **un solo intento**, sin repetición. Si el control
   estructural ciego no se cumple, aborta antes de leer la verdad o los pesos, sin escribir resultado.
