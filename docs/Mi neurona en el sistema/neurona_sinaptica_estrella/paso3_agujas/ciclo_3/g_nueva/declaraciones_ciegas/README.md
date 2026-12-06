# Declaraciones ciegas de G_nueva

Aquí van los archivos que escribe la **sesión aislada**: `ciego_gn_es.jsonl`, `ciego_gn_en.jsonl`,
`ciego_gn_zh.jsonl` y `ciego_gn_ja.jsonl`, con una línea por recuerdo de `../paquete_ciego/recuerdos_gn_<l>.jsonl`.
El contrato está en `../paquete_ciego/INSTRUCCIONES_ESCRITOR_CIEGO_G_NUEVA.md`.

Cuando lleguen, y antes de cualquier medición:

1. `python ../../prueba_final.py validar_gn es en zh ja`, que debe salir con código 0;
2. commit y push de los cuatro archivos;
3. solo entonces, `python ../../prueba_final.py final <l>`: **un solo intento por idioma**, sin repetición.
