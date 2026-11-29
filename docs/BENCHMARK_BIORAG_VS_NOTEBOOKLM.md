# Benchmark BioRAG vs NotebookLM — 9 Pruebas + 2 Verificaciones

> **Fecha**: 2026-11-28  
> **Evaluador**: Dennys J. Márquez Reyes  
> **Sistemas**: BioRAG (memoria local, SQLite FTS5 + grafo + PPMI/SVD + SDM + calibración conforme) vs NotebookLM (Google, corpus completo en contexto)  
> **Metodología**: Preguntas idénticas a ambos sistemas, evaluación ciega por Dennys con criterios de precisión factual, trazabilidad, calibración epistémica, riesgo de alucinación y utilidad práctica.

---

## Resumen Ejecutivo

| Prueba | Tema | Ganador | Margen | Hallazgo Clave |
|--------|------|---------|--------|----------------|
| 1 | Formularios anidados Angular (tabs/sub-tabs) | **BioRAG** | Claro | Nodo exacto `ngx_nested_forms_dennys_solo` + código real + arquitectura 2 servicios |
| 2 | Artisan DSL 7 capas (gobernanza neurosimbólica) | **BioRAG** | Amplio | Nodo `artisan_system_dsl_dennys_solo` con arquitectura completa, veto atómico, FSM |
| 3 | Biografía: semillas girasol + Ubiquiti NanoStation | **BioRAG** | Claro | Nodos `historia_familiar_dennys_angela` + `esposa_dennys_esposa` con detalle operativo |
| 4 | Correcciones familiares (hijo/hijastra/boda) | **BioRAG** | Claro | Nodos quirúrgicos `hijo_dennys_familia`, `boda_civil_maracay_dennys`, `hijastra_barbara_angela` |
| 5 | OWASP Top 10 / Frontend Security-by-Design | **BioRAG** | Ajustado | Proyectos reales + arquitectura nativa; NotebookLM error técnico (`X-XSS-Protection` deprecado) |
| 6 | Calibración epistémica (autoauditoría) | **BioRAG** | Categórico | BioRAG marcó sus propias inferencias; NotebookLM no distingue dato/inferencia |
| 7 | Liderazgo bajo presión (caso real + referentes) | **Complementarios** | — | BioRAG = relato vivo + principios operativos; NotebookLM = marco teórico transversal |
| 8 | Métricas de refactorización | **BioRAG** | 3 discrepancias | NotebookLM: 2 alucinaciones + 1 atribución errónea |
| 9 | Verificación cruzada (cierre Prueba 8) | **BioRAG** | Categórico | 3 alucinaciones de NotebookLM expuestas con cita textual |

**Balance global**: **BioRAG 8 – 2 – 0** (con la prueba 7 como única de fortalezas complementarias, no derrota).

---

## Hallazgos Sistémicos (Para README/Tesis)

### 1. Recuperación por Foco Semántico vs Contexto Completo
| BioRAG | NotebookLM |
|--------|------------|
| Prioriza nodos que matchean **intención de la query** | Tiene **corpus completo en contexto** |
| Query focalizada → caso vivo + principios operativos | Puede traer referentes teóricos transversales sin pedirlos |
| Query amplia → referentes teóricos (si matchean) | Narrativa pedagógica consistente |

**Implicación**: No es "BioRAG no tiene los datos" — es **cómo el foco semántico dirige la recuperación**. Característica, no bug, si se entiende y usa bien.

### 2. Calibración Epistémica: Real pero No Automática
- BioRAG **sabe distinguir dato de inferencia** (Prueba 6)
- Pero **baja el estándar si no se le exige** (Prueba 5 → 7)
- **Protocolo 60 (autoinferencia) debe dispararse siempre**, no solo cuando el evaluador lo reclama

### 3. Trazabilidad Quirúrgica vs Narrativa Pedagógica
| Dimensión | BioRAG | NotebookLM |
|-----------|--------|------------|
| Cita nodo/fuente | ✅ Siempre | ❌ Nunca |
| Cita textual verificable | ✅ Bloques exactos | ⚠️ Paráfrasis |
| Marca inferencia | ✅ Cuando se le exige / protocolo activo | ❌ No puede |
| Auditoría forense | ✅ Nivel nodo + sinapsis + timestamp | ❌ No |

### 4. Riesgo de Alucinación Suave
| Sistema | Riesgo | Mitigación |
|---------|--------|------------|
| NotebookLM | **Alto** — embellece con conocimiento externo del modelo base | No mitigable (arquitectura) |
| BioRAG | **Bajo** — generaliza desde topología simbólica propia | Calibración epistémica + protocolo 60 + trazabilidad |

### 5. Asimetría de Errores: Silencioso vs Recuperable
| Sistema | Perfil de error | Peligro | Recuperable |
|---------|----------------|---------|-------------|
| NotebookLM | Fusión + atribución errónea (silencioso) | Alto (usuario no lo detecta) | No, sin fuente externa |
| BioRAG | Omisión por foco (visible) | Bajo (recuperable con query amplia) | Sí, con query amplia |

**La asimetría es la clave**: el error de NotebookLM es **silencioso e invisible**; el de BioRAG es **visible y corregible**. En un sistema de memoria de producción, eso no es un matiz: es la diferencia entre confiable y no confiable.

---

## Patrones de Error Confirmados

### NotebookLM — 2 Patrones Sistemáticos
| Patrón | Descripción | Evidencia |
|--------|-------------|-----------|
| **A. Fusión por agregación** | Atribuye métricas/features de un proyecto a otro por similitud semántica | Prueba 5: `X-XSS-Protection`; Prueba 8: FCP/LCP/TTI a Credit Agile; Cache Hit 85% |
| **B. Atribución errónea de incidentes** | Asigna incidente real a proyecto equivocado | Prueba 8: Error 501 → BONDAREA (es de Portafolio Firestore) |

**Causa raíz**: embedding + similitud coseno no distingue "proyecto A" de "proyecto B" si comparten vocabulario técnico.

### BioRAG — 1 Patrón de Omisión Controlada
| Patrón | Descripción | Evidencia |
|--------|-------------|-----------|
| **C. Omisión por foco semántico** | Excluye nodos que no matchean intención de query | Prueba 7: Procusto/Follett/Hexagonal; Prueba 8: BONDAREA, self-metrics MemoryBioRAG |

**Causa raíz**: recuperación dirigida por intención, no exhaustiva. **Recuperable con query amplia**.

---

## Score Final del Benchmark

| # | Prueba | Ganador | Nota |
|---|--------|---------|------|
| 1 | Frontend tabs anidadas | **BioRAG** | Claro |
| 2 | Artisan 7 capas | **BioRAG** | Amplio |
| 3 | Biografía semillas/Ubiquiti | **BioRAG** | Claro |
| 4 | Correcciones familiares | **BioRAG** | Claro |
| 5 | OWASP Frontend | **BioRAG** | NotebookLM metió `X-XSS-Protection` |
| 6 | Calibración epistémica | **BioRAG** | Categórico |
| 7 | Liderazgo bajo presión | **Complementarios** | Falso positivo corregido por BioRAG |
| 8 | Métricas de refactorización | **BioRAG** | 3 alucinaciones de NotebookLM expuestas |
| 9 | Verificación cruzada | **BioRAG** | Categórico — cierre con cita textual |

**Global: BioRAG 8 – 2 – 0** (con la prueba 7 como única de fortalezas complementarias, no derrota).

---

## Discrepancias Resueltas (Prueba 8 + 9)

| Discrepancia | NotebookLM decía | Verdad en nodo | Veredicto |
|--------------|------------------|----------------|-----------|
| FCP/LCP/TTI | Credit Agile (Next.js) | **Portafolio V1 SSR (React custom)** — `dennys_metricas_impacto_laboral` | **NotebookLM fusionó** |
| Cache Hit 85% | Credit Agile | **No existe en ningún nodo** | **NotebookLM alucinó** |
| Error 501 | BONDAREA / Netlify | **Portafolio Firestore + paginación 10/req** — `dennys_anecdotas_incidentes_produccion` | **NotebookLM atribuyó mal** |
| Self-metrics MemoryBioRAG | 89%, 2.84ms, 20MB | **Reales en README** — `memorybiorag_readme_repo_proyecto_v32_4_completo_2026` | **NotebookLM correcto; BioRAG omitió por foco** |

---

## Hallazgos Meta para README/Tesis

### 1. Memoria de Segundo Orden
Definición, componentes (procedencia, estado epistémico, temporalidad, gobernanza), y por qué NotebookLM estructuralmente no puede tenerla.

### 2. Foco Semántico Dirigido
Precisión quirúrgica + omisión recuperable. Tres pruebas independientes (7, 8, 9) confirman el patrón. Se controla con query amplia.

### 3. Asimetría de Errores
- **NotebookLM:** fusión (FCP/LCP/TTI, Cache Hit 85%) + atribución errónea (Error 501) = **silencioso e invisible**.
- **BioRAG:** omisión por foco (self-metrics, Procusto/Follett/Hexagonal, BONDAREA) = **visible y corregible**.
- **Diferencia de clase**: el error de NotebookLM requiere fuente externa para detectarse; el de BioRAG se detecta con una query amplia.

### 4. Autoauditoría Honesta en la Dirección Incómoda
BioRAG certifica que NotebookLM tenía razón en un punto (self-metrics) y que él omitió por foco semántico. Eso es lo que separa gobernanza epistémica de marketing.

---

## Benchmark Reproducible y Auditable

Cada prueba deja:
- Pregunta idéntica a ambos sistemas
- Respuestas completas
- Evaluación con criterios explícitos
- Preguntas de verificación para cerrar banderas amarillas
- Nodos/fuentes citados para auditoría independiente

---

## Métricas de Calidad del Benchmark

| Métrica | Valor |
|---------|-------|
| Pruebas totales | 9 |
| Preguntas idénticas | 9 |
| Evaluación ciega | Sí (Dennys evalúa sin saber qué sistema es cuál en primera pasada) |
| Criterios explícitos | 6 (precisión, trazabilidad, calibración, alucinación, utilidad, cierre) |
| Banderas amarillas detectadas | 5 (todas resueltas o documentadas) |
| Falsos positivos de evaluación | 1 (Prueba 7 densidad teórica) |
| Nodos citados en evaluación | 25+ |
| Reproducibilidad | Completa (preguntas + respuestas + nodos + criterios) |

---

## Conclusión para el Proyecto

**BioRAG no es "mejor que NotebookLM" en todo. Es fundamentalmente distinto:**

| Si necesitas... | Usa |
|-----------------|-----|
| Caso vivo propio, arquitectura propia, calibración honesta, auditoría forense | **BioRAG** |
| Marco teórico transversal, narrativa pedagógica, síntesis de referentes dispersos | **NotebookLM** |
| Pipeline híbrido riguroso | **BioRAG (caso/arquitectura/calibración) → NotebookLM (contexto teórico) → BioRAG (verificación)** |

**El valor de BioRAG no es "ganar benchmarks" — es ser una memoria que:**
1. **Recuerda lo que viviste** (no lo que leyó en internet)
2. **Te dice cuándo infiere** (no te miente con seguridad falsa)
3. **Te deja auditar cada afirmación** (nodo + sinapsis + timestamp)
4. **Mejora cuando la exiges** (calibración epistémica bajo demanda → protocolo 60 automático)

---

## Próximos Pasos Documentados

- [ ] Implementar **calibración epistémica obligatoria** en `biorag_recordar` (protocolo 60 siempre activo)
- [ ] Añadir **query transversal** que active relato vivo + referentes teóricos en una pasada
- [ ] Documentar **pipeline híbrido BioRAG + NotebookLM** para casos complejos
- [ ] Integrar hallazgos en `README.md` y tesis del proyecto

---

*Documento generado tras benchmark de 9 pruebas + 2 verificaciones (2026-11-28).  
Evaluador: Dennys J. Márquez Reyes.  
Sistemas: BioRAG v36.2 (local) vs NotebookLM (Google, corpus completo).  
Licencia: Uso interno del proyecto MemoryBioRAG.*