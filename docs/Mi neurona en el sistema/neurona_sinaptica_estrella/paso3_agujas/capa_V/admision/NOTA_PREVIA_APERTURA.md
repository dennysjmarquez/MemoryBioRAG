# Nota previa a la apertura de la Guardia (escrita sin haber visto ningún dato de G)

Protocolo: `PROTOCOLO_PRUEBA_SELLADA.md`, aprobado por Dennys tal cual, con la lista definitiva S_tem, X_min y
X_contenido (X_max fuera por redundante). Script: `prueba_sellada.py`. Pesos: `pesos_congelados.json`.

## Controles en seco (V hace de Guardia; la Guardia real no se leyó ni se ingirió)

- La base de control se construye con el mismo código que la sellada (`hijo_construir` del laboratorio, sin
  modificar) y verifica en la tabla el conjunto exacto E ∪ V (es 1401, en 1311, zh 1344, ja 1394) con 0 recuerdos de
  la Guardia.
- **Control 2 ✓ en los 4 idiomas.** Pesos congelados ajustados solo con E, guardados en JSON, releídos y evaluados en
  V: reproducen exactamente, al sexto decimal, el C3.5 E→V publicado (nodos, MRR, dif e IC95) de las tres agujas, y
  también el nº de aristas, pares y positivos.
- **Control 1 ✓ en los 4 idiomas.** El camino sellado completo (listas, potencia, C3.5 primaria y ampliada, C3.3,
  C3.3 con negativos duros, ρ y decisión) con V como Guardia reproduce lo publicado de E→V.
- La medición usa `buscar=0` (sin el Top-K del buscador, que solo usa R, fuera de esta prueba); que los controles
  reproduzcan lo publicado confirma que no cambia nada de lo que se mide.
- Pesos finales: ajustados con todos los pares E–E y V–V de cada idioma.

## Advertencia de potencia (visible antes de abrir)

G se evalúa en una sola dirección y tiene el tamaño de V (~50–75 nodos por idioma). La selección usó el cruzado
E↔V, con el doble de nodos. Con una sola dirección, el resultado publicado de E→V habría dado:

| E→V publicado: dif [IC inferior] | es (51 nodos) | en (68) | zh (58) | ja (75) |
|---|---|---|---|---|
| S_tem | +0,030 [−0,042] ✗ | +0,067 [+0,021] ✓ | +0,040 [−0,005] ✗ | +0,045 [−0,003] ✗ |
| X_min | +0,040 [−0,012] ✗ | +0,057 [+0,005] ✓ | +0,171 [+0,096] ✓ | +0,170 [+0,122] ✓ |
| X_contenido | +0,114 [+0,043] ✓ | +0,086 [+0,016] ✓ | +0,182 [+0,097] ✓ | +0,207 [+0,154] ✓ |
| combinación [piso, S_tem, X_min, X_contenido] | +0,123 [+0,052] ✓ | +0,119 [+0,044] ✓ | +0,205 [+0,121] ✓ | +0,211 [+0,162] ✓ |

Lectura fijada ahora: si en G S_tem o X_min no cumplen, el resultado significa «no confirmado con la potencia de la
Guardia», no «demostrado que no sirve». El criterio del protocolo no cambia por esta nota.
