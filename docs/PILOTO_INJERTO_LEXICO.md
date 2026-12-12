# Piloto de injerto léxico en copias aisladas

Desde la raíz, con las dependencias del proyecto:

```bash
python scripts/experimentos/medir_injerto_lexico.py
python scripts/experimentos/medir_injerto_lexico.py --db /ruta/copia.db --cases /ruta/casos.json
```

El origen se abre en solo lectura, se copia con `sqlite3.backup`, y cada consulta y brazo comienza en una copia temporal independiente. No usar la DB operativa para guardar injertos. Formato mínimo de `casos.json` (sustituir por objetivos existentes y pistas verificadas; las consultas nuevas deben fijarse antes de enseñar):

```json
[{"target":"concepto_existente","expression":"sin capacidad","queries":[
  {"kind":"alias","text":"sin capacidad"},
  {"kind":"new_overlap","text":"se quedó sin capacidad"},
  {"kind":"new_disjoint","text":"no cabía nada más"},
  {"kind":"negative","text":"la batería quedó sin capacidad"}
]}]
```

Brazos: sin intervención; injerto; injerto con 32 nodos y formas ajenas; injerto con 32 nodos que reciben la misma forma. Este último es un estrés de colisión deliberada, no una política propuesta de aprendizaje. Las etiquetas distinguen una frase nueva que conserva la pista de una que no la repite. La consulta negativa mide si se recupera **el objetivo equivocado**, no si la búsqueda devuelve algún otro nodo.

Cada fila JSON incluye top 5, presencia del objetivo en el pool/top 5, candidatos devueltos por el resolvedor léxico y sus sentencias SELECT contra `lexical_form_index`. El contador de VM marca cada bloque de 100 instrucciones SQLite (aproximado, no páginas leídas ni filas físicas); las latencias son muestras puntuales, separadas para el resolvedor y el motor.

## Una corrida sintética, 5 consultas

| Consulta | Objetivo top 5 sin injerto | Objetivo top 5 con injerto |
|---|---|---|
| `sin capacidad` | No | Sí |
| `la máquina se quedó sin capacidad` | No | Sí |
| `no cabía nada más` | No | No |
| `capacidad de batería` | No | No |
| `la batería quedó sin capacidad` | No | Sí (contaminación) |

32 formas ajenas: top 5 idéntico en 5/5 y mismos SELECT, candidatos léxicos y ticks de VM. Con 32 colisiones: top 5 cambió en 2/5. Para el alias, 7 SELECT en ambos, candidatos léxicos 1→33, ticks de VM 3→54, resolvedor 0.2539→0.4764 ms, motor 5.0975→11.1093 ms. No extrapolar latencia ni invariancia de esta muestra a la base viva.

Conclusión: funciona el alias y su uso dentro de una frase nueva, pero no hay evidencia de generalización sin solapamiento. El injerto sin contexto contaminó una consulta negativa. No activar automáticamente ni extrapolar a episodios reales.
