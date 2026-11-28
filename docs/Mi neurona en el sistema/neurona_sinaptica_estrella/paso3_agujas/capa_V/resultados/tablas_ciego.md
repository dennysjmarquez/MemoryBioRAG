# Capa V — escritor `ciego`

| idioma | pares E | pares V | positivos V | nodos V evaluables | MRR piso | bridges rechazados | tipos en V |
|---|---|---|---|---|---|---|---|
| es | 10422 | 766 | 80 | 51 | 0,821 | 0 | co_nombre 14, co_ocurrencia 116, co_semantica 4, pmi_hebbiano 526, sinonimo_explicito 106 |

## C3.5 — diferencia de MRR (piso + aguja − piso), IC95 por documento (formato nuevo: ajuste cruzado E↔V; formato del mecánico: E→V)

| aguja | es | ¿cumple en todos? |
|---|---|---|
| S_tem | 0,070 [0,035; 0,107] ✓ | no |
| S_tono | -0,002 [-0,019; 0,018] | no |
| S_sk | 0,164 [0,121; 0,209] ✓ | no |
| X_min | 0,210 [0,165; 0,254] ✓ | no |
| X_max | 0,247 [0,198; 0,296] ✓ | no |
| X_concepto | 0,206 [0,157; 0,254] ✓ | no |
| X_sk | 0,220 [0,172; 0,268] ✓ | no |
| X_contenido | 0,243 [0,194; 0,293] ✓ | no |
| B_flag | 0,097 [0,060; 0,134] ✓ | no |
| B_weight | 0,097 [0,060; 0,134] ✓ | no |
| B_angulos | 0,177 [0,131; 0,226] ✓ | no |
| Cat | -0,003 [-0,020; 0,014] | no |
| R | 0,105 [0,066; 0,146] ✓ | no |
| *S+X* | 0,219 [0,166; 0,274] ✓ | no |
| *12_limpias* | 0,217 [0,162; 0,272] ✓ | no |
| *12_limpias+R* | 0,231 [0,178; 0,283] ✓ | no |

## Secundarios de C3.5


**lista ampliada**

| aguja | es |
|---|---|
| S_tem | 0,090 [0,057; 0,126] ✓ |
| S_tono | 0,011 [-0,005; 0,029] |
| S_sk | 0,199 [0,150; 0,247] ✓ |
| X_min | 0,245 [0,196; 0,293] ✓ |
| X_max | 0,282 [0,232; 0,330] ✓ |
| X_concepto | 0,249 [0,196; 0,301] ✓ |
| X_sk | 0,255 [0,202; 0,305] ✓ |
| X_contenido | 0,276 [0,225; 0,325] ✓ |
| B_flag | 0,110 [0,079; 0,144] ✓ |
| B_weight | 0,110 [0,079; 0,144] ✓ |
| B_angulos | 0,211 [0,166; 0,257] ✓ |
| Cat | -0,008 [-0,026; 0,010] |
| R | 0,121 [0,077; 0,170] ✓ |
| S+X | 0,265 [0,209; 0,321] ✓ |
| 12_limpias | 0,262 [0,206; 0,318] ✓ |
| 12_limpias+R | 0,281 [0,226; 0,334] ✓ |

**verdad con puente por entidad rara — CIRCULAR para X, S_sk y B; no admite**

| aguja | es |
|---|---|
| S_tem | 0,072 [0,036; 0,107] ✓ |
| S_tono | -0,002 [-0,019; 0,016] |
| S_sk | 0,171 [0,126; 0,219] ✓ |
| X_min | 0,216 [0,169; 0,264] ✓ |
| X_max | 0,252 [0,203; 0,302] ✓ |
| X_concepto | 0,212 [0,165; 0,260] ✓ |
| X_sk | 0,227 [0,179; 0,276] ✓ |
| X_contenido | 0,248 [0,197; 0,300] ✓ |
| B_flag | 0,096 [0,062; 0,130] ✓ |
| B_weight | 0,096 [0,062; 0,130] ✓ |
| B_angulos | 0,174 [0,129; 0,225] ✓ |
| Cat | -0,004 [-0,019; 0,011] |
| R | 0,100 [0,064; 0,139] ✓ |
| S+X | 0,228 [0,172; 0,284] ✓ |
| 12_limpias | 0,226 [0,171; 0,282] ✓ |
| 12_limpias+R | 0,239 [0,184; 0,294] ✓ |

**Potencia (nodos E + V del ajuste cruzado · documentos; mínimo 30 · 10)**

- es: primaria|mismo_doc 252 · 95; primaria|con_puente 260 · 102; ampliada|mismo_doc 256 · 95; ampliada|con_puente 269 · 106

## C3.3 — AUC con arista (mismo documento), IC95 · duros · al azar · C3.7 ρ con el grado

| aguja | es AUC · duros · azar · ρ | máx−mín |
|---|---|---|
| S_tem | 0,851 [0,799] ✓ · 0,839 · 0,832 · -0,11 | 0,000 |
| S_tono | 0,559 [0,501] · 0,564 · 0,547 · -0,09 | 0,000 |
| S_sk | 0,774 [0,695] ✓ · 0,787 · 0,717 · -0,13 | 0,000 |
| X_min | 0,769 [0,685] ✓ · 0,771 · 0,768 · -0,10 | 0,000 |
| X_max | 0,903 [0,849] ✓ · 0,838 · 0,879 · -0,08 | 0,000 |
| X_concepto | 0,838 [0,778] ✓ · 0,834 · 0,760 · -0,11 | 0,000 |
| X_sk | 0,812 [0,728] ✓ · 0,824 · 0,791 · -0,10 | 0,000 |
| X_contenido | 0,902 [0,848] ✓ · 0,836 · 0,868 · -0,08 | 0,000 |
| B_flag | 0,731 [0,650] ✓ · 0,619 · 0,706 · -0,05 | 0,000 |
| B_weight | 0,731 [0,650] ✓ · 0,619 · 0,706 · -0,05 | 0,000 |
| B_angulos | 0,813 [0,721] ✓ · 0,731 · 0,747 · -0,07 | 0,000 |
| Cat | 0,531 [0,449] · 0,526 · 0,514 · -0,24 | 0,000 |
| R | 0,613 [0,532] ✓ · 0,613 · 0,580 · -0,01 | 0,000 |

## Regla de parada

Faltan idiomas: en, zh, ja.
