"""Small synthetic SDM shadow probe. Never changes the returned engine ranking."""
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory_store import SQLiteMemoryBioRAG
from core.sdm import indexar_nodo_sdm, rescatar_fallback_sdm

NODES = {
    'gato': 'minino felino doméstico bigotes ronronea en casa',
    'perro': 'can doméstico ladra y mueve la cola',
    'rojo': 'rojo escarlata bermellón pigmento cálido',
    'azul': 'azul celeste añil pigmento frío',
    'circulo': 'círculo redondo sin esquinas contorno curvo',
    'cuadrado': 'cuadrado cuatro lados iguales ángulos rectos',
}
CASES = [('minino', 'gato'), ('bermellón', 'rojo'), ('añil', 'azul'),
         ('figura sin esquinas', 'circulo'), ('cuatro lados iguales', 'cuadrado'),
         ('satélite de uranio', None), ('receta de lentejas', None)]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for query, expected in CASES:
            store = SQLiteMemoryBioRAG(str(Path(tmp) / f'{query}.db'))
            try:
                for key, text in NODES.items():
                    store.percibir_corto_plazo(key, text)
                    store.consolidar_concepto(key)
                    indexar_nodo_sdm(store, key)
                normal, _ = store.buscar_por_frase(query, limite=5)
                base = [row[0] for row in normal]
                start = time.perf_counter()
                shadow = [hit['concepto'] for hit in rescatar_fallback_sdm(store, query, limite=5)]
                elapsed = (time.perf_counter() - start) * 1000
                print(f'{query}: esperado={expected}, top5={base}, sombra={shadow}, ms={elapsed:.2f}')
            finally:
                store.cerrar_sistema()


if __name__ == '__main__':
    main()
