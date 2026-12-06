"""Build only on a synthetic DB; score on reopening read-only and verify bytes."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.neurona_asociativa import Juez, construir


def main():
    with tempfile.TemporaryDirectory(prefix='qa-fuerza-vinculo-') as temp:
        path = Path(temp) / 'fixture.db'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, contenido TEXT, estado TEXT, creado_en REAL)')
            for i, topic in enumerate(('telescopio espejo óptica', 'telescopio espejo lente',
                                      'telescopio lente observación', 'huerta jardín semillas',
                                      'huerta semillas riego', 'huerta jardín riego')):
                db.execute("INSERT INTO largo_plazo VALUES (?, ?, 'activo', ?)", (f'n{i}', topic, i + 1))
            assert Juez.desde_artefacto(db.cursor(), 'n0') is None
            start = perf_counter_ns()
            assert construir(db.cursor(), semilla=0) is not None
            build_ms = (perf_counter_ns() - start) / 1e6
        db.close()
        before = hashlib.sha256(path.read_bytes()).digest()
        scores = []
        db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
        try:
            start = perf_counter_ns()
            for i in range(6):
                juez = Juez.desde_artefacto(db.cursor(), f'n{i}')
                assert juez is not None
                for j in range(6):
                    if i != j:
                        score = juez.fuerza(f'n{j}')
                        assert score is not None and 0 <= score <= 1
                        scores.append(score)
            score_ms = (perf_counter_ns() - start) / 1e6
            assert db.total_changes == 0
        finally:
            db.close()
        assert before == hashlib.sha256(path.read_bytes()).digest()
        print(json.dumps(dict(pares_direccionales=len(scores), rango=[min(scores), max(scores)],
                              construccion_ms=build_ms, lectura_y_puntaje_ms=score_ms,
                              sha256_inalterado=before.hex()), indent=2))


if __name__ == '__main__':
    main()
