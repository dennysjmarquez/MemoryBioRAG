import sqlite3

import pytest

from core.lifecycle import CORRECTION_ROUTES_SHADOW, STEPS, PreparationError, prepare


def test_optional_preparation_is_managed_and_idempotent(tmp_path):
    path = tmp_path / 'backup.db'
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE largo_plazo(id INTEGER PRIMARY KEY, concepto, contenido, estado, categoria, creado_en)')
    assert CORRECTION_ROUTES_SHADOW not in STEPS
    first = prepare(path, steps=(CORRECTION_ROUTES_SHADOW,))
    with sqlite3.connect(path) as conn:
        token, = conn.execute('SELECT token FROM correction_routes_identity_v1').fetchone()
    assert first['steps'][0]['result']['enabled'] is False
    assert prepare(path, steps=(CORRECTION_ROUTES_SHADOW,))['status'] == 'ok'
    with sqlite3.connect(path) as conn:
        assert conn.execute('SELECT token FROM correction_routes_identity_v1').fetchone() == (token,)
        assert conn.execute('SELECT count(*) FROM correction_routes_v1').fetchone() == (0,)
    with pytest.raises(PreparationError):
        prepare(tmp_path / 'missing.db', steps=(CORRECTION_ROUTES_SHADOW,))
