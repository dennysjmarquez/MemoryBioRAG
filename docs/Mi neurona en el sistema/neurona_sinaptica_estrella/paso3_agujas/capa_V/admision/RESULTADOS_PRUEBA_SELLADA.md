# Prueba sellada sobre la Guardia: resultados (1-12)

Protocolo `PROTOCOLO_PRUEBA_SELLADA.md`, aprobado por Dennys tal cual (lista S_tem, X_min, X_contenido). Pesos
congelados y controles en seco en el commit `8ba7fef`, antes de abrir. La advertencia de potencia quedó escrita antes
(`NOTA_PREVIA_APERTURA.md`), y Dennys eligió abrir tal cual. **Un solo intento; la Guardia queda gastada.**
Datos: `resultados/sellada_{es,en,zh,ja}.json` y `resultados/sellada_resumen.json`.

## Veredicto

**Ninguna aguja queda admitida, y la combinación tampoco.** Todas fallan en en. Fuera de en, X_contenido y la
combinación pasan en es, zh y ja; X_min en zh y ja; S_tem solo en zh.

## Integridad

- Base con los 1690 recuerdos en cada idioma; conjunto exacto verificado en la tabla, Guardia dentro (es 289, en 379,
  zh 346, ja 296), 0 bridges rechazados, reloj simulado verificado y medición sin modificar la base.
- Mismo script y mismas huellas (corpus, ciego, laboratorio, `core/`) que en los controles; los pesos se leyeron del
  commit subido. No se reajustó nada en G.

## C3.5: diferencia del MRR frente al piso, en G (IC95 por documento)

| | es | en | zh | ja |
|---|---|---|---|---|
| nodos · documentos | 41 · 19 | 47 · 16 | 38 · 13 | 53 · 22 |
| MRR del piso | 0,775 | 0,742 | 0,748 | 0,660 |
| S_tem | +0,031 [−0,033; 0,110] ✗ | +0,009 [−0,080; 0,122] ✗ | +0,083 [0,017; 0,177] ✓ | +0,040 [−0,021; 0,113] ✗ |
| X_min | +0,066 [−0,030; 0,165] ✗ | −0,008 [−0,102; 0,117] ✗ | +0,137 [0,062; 0,236] ✓ | +0,242 [0,157; 0,334] ✓ |
| X_contenido | +0,116 [0,026; 0,209] ✓ | −0,008 [−0,126; 0,129] ✗ | +0,117 [0,065; 0,174] ✓ | +0,254 [0,170; 0,343] ✓ |
| **combinación** | +0,138 [0,039; 0,240] ✓ | +0,006 [−0,094; 0,132] ✗ | +0,147 [0,071; 0,243] ✓ | +0,247 [0,161; 0,343] ✓ |

## C3.3: AUC en los pares G–G (umbral 0,60)

| | es | en | zh | ja |
|---|---|---|---|---|
| S_tem | 0,836 | 0,867 | 0,760 | 0,641 |
| X_min | 0,756 | 0,732 | 0,834 | 0,810 |
| X_contenido | 0,840 | 0,756 | 0,886 | 0,866 |

Todas superan 0,60: el fallo es siempre de C3.5, nunca de C3.3.

## Informativo

- **Lista ampliada** (vecinos de E ∪ V como negativos), combinación: es +0,326, en +0,040 [−0,062; 0,175], zh +0,347,
  ja +0,480.
- **AUC con negativos duros (en):** S_tem 0,660, X_min 0,630, X_contenido 0,653.
- **ρ con el grado:** |ρ| ≤ 0,07, salvo S_tem en ja (−0,20).

## Lectura

- [V] **en no confirma** ninguna mejora en G. Las estimaciones puntuales son ~0 (combinación +0,006), no solo IC
  anchos. Con 16 documentos el IC es amplio, pero el centro tampoco acompaña: en E∪V cruzado era +0,135. Coincide
  con la observación aparte de en (§12 de `RESULTADOS_CAPA_V.md`).
- [V] La nota previa anticipaba los fallos de potencia de S_tem (es, ja) y de X_min (es), y se cumplieron. Lo de en
  no estaba anticipado.
- [V] Las agujas separan bien «mismo documento» en en (AUC 0,73–0,87), pero eso no mejora el orden del canal 2
  frente al piso. Es el mismo patrón que tenían las B en en.
- [D] La regla «en cada idioma» deja la admisión en manos del idioma más débil. Admitir por idioma (una puerta por
  idioma, idea del §9.2) sería otro criterio: habría que fijarlo de antemano y confirmarlo con **datos sellados
  nuevos**, porque esta Guardia ya se usó.

## Qué no se hace (protocolo §9)

No se repite con otros parámetros, no se reinterpreta el criterio y no se admite nada en el motor.
