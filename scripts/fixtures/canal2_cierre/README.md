# Prueba exploratoria de cierre técnico de C3

Dos episodios nuevos: lubricación del molino (ES) y brillo de la lámpara (EN).
La primera carga de cuatro episodios no superó el control de nodos activos;
no se ejecutó ningún brazo con esa fixture. Se usaron los dos primeros
por orden de diseño, antes de observar rankings de evaluación. No se retocó
el selector ni el modelo. No es un corpus confirmatorio.

Con una llamada inicial y dos seguimientos por pregunta, ninguna fuente gold
apareció en la llamada inicial. Histórico y manual estable recuperaron 0/2;
C3 recuperó 2/2. Los tres selectores recuperaron 2/2, sin ganancia adicional.
Todos hicieron seis llamadas. No se midió abstención ni ahorro de llamadas.

```sh
python scripts/validar_corpus_pistas_c2.py scripts/fixtures/canal2_cierre/{entradas,gold}.json
python scripts/qa_piloto_canal2.py --fixture scripts/fixtures/canal2_cierre
# Añadir --breves con NLTK_DATA apuntando al corpus local para los brazos WordNet.
```
