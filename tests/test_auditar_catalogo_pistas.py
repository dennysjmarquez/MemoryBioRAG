import hashlib
import sqlite3

from scripts.auditar_catalogo_pistas import audit


def test_catalogue_counts_titles_and_collisions_without_writing(tmp_path):
    path = tmp_path / 'fixture.db'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE largo_plazo(estado TEXT, contenido TEXT, titulo TEXT)')
        db.executemany('INSERT INTO largo_plazo VALUES (?,?,?)', [
            ('activo', '# Puente Norte\nDetalles', None),
            ('activo', 'Texto alterno', '  PUENTE NORTE  '),
            ('activo', 'Expediente Topacio. Detalles', None),
            ('activo', '<h1>Casa &amp; Patio</h1>', None),
            ('dormido', '# Fuera del catálogo', None),
        ])
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    result = audit(path, repeats=1)
    assert result['activos'] == 4
    assert result['columna_titulo'] == 'titulo'
    legacy = result['catalogos']['encabezado_actual']
    explicit = result['catalogos']['titulo_explicito']
    assert legacy['titulos_unicos'] == 1
    assert explicit['nodos_extraidos'] == 3
    assert explicit['titulos_unicos'] == 1
    assert explicit['nodos_en_colision'] == 2
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
