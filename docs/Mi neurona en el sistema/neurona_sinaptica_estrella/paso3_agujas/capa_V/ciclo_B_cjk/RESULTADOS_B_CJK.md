# Ciclo B en CJK: resultado en zh (27-11)

Protocolo: `PROTOCOLO_B_CJK.md`, subido en `e341830` **antes** de medir. Script: `medir_B_cjk.py`. Resultado:
`resultados/b_cjk_zh.json`. Base reconstruida aparte (`/tmp/capa_V/ciclo_B/zh`) con las mismas huellas que
`../resultados/v_ciego_zh.json`, verificada en la tabla (E ∪ V exacto, cero de la Guardia). 723 s.

## Controles [V]: los tres pasan

| control | resultado |
|---|---|
| 1. Reproducción: con el criterio original, mismos números que `v_ciego_zh.json` (13 agujas y 3 combinaciones: Δ MRR, IC95, AUC) | ✓ idénticos |
| 2. Aislamiento: con el criterio nuevo, todas las agujas que no son B (y S+X) quedan iguales | ✓ idénticas |
| 3. es intacto: bridges de `ciego_es.jsonl` que cumplen la condición de bridge CJK | 0 |

## Resultado [V]

Criterio nuevo (único intento): un bridge CJK toca si comparte ≥ 3 bigramas y ≥ 25 % de sus bigramas.

| aguja (zh) | original: Δ MRR [IC95] · AUC | **nuevo: Δ MRR [IC95] · AUC** | AUC duros (nuevo) | ρ grado | éxito (§6) |
|---|---|---|---|---|---|
| B_flag | +0,025 [0,006; 0,049] · 0,525 | **+0,098 [0,063; 0,137] · 0,610** | 0,582 | −0,02 | ✓ |
| B_weight | +0,025 [0,006; 0,049] · 0,525 | **+0,098 [0,063; 0,137] · 0,610** | 0,582 | −0,02 | ✓ |
| B_angulos | +0,025 [0,006; 0,049] · 0,525 | **+0,101 [0,063; 0,143] · 0,611** | 0,585 | −0,02 | ✓ |

- Pares V con B_flag = 1: **0,4 % → 7,2 %**.
- Potencia: 227 nodos, 81 documentos (igual que §8).
- Combinaciones: S+X no cambia (+0,281); 12 limpias +0,285 → +0,285; 12 + R +0,286 → +0,291.

## Lectura

- [V] **H-B se sostiene en zh:** con un criterio equivalente al de es, las tres B cumplen C3.5 (IC inferior 0,063) y
  C3.3 (AUC ≥ 0,60). El Δ MRR en zh (+0,098) queda como el de B_flag en es (+0,097).
- [V] **Por poco en AUC:** 0,610–0,611, justo sobre el mínimo de 0,60; con negativos duros baja a 0,58 (informativo,
  no es criterio). B aporta poco por encima de S+X: las combinaciones casi no se mueven.
- [V] B_flag y B_weight coinciden en zh y en es: todos los bridges del escritor tienen el mismo peso, así que B_weight
  no añade nada a B_flag.
- [D] El criterio nuevo pasa a ser el de B para CJK en este Paso 3 y se aplicará igual a ja cuando tenga su archivo
  ciego. No se ha cambiado `laboratorio_capa_L.py`; si se admite B, el cambio se hará allí con su propio commit y
  volverá a medirse zh con el laboratorio, que debe dar estos mismos números.
- Ninguna aguja queda admitida: faltan en y ja y la prueba sellada.
