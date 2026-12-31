"""Shared read-only identity stamp for correction routes."""

import hashlib
import json


def read_active_original(connection, target):
    """Read the active original and its existing correction-route stamp."""
    row = connection.execute("""SELECT id, creado_en, categoria, contenido FROM largo_plazo
                               WHERE concepto=? AND estado='activo'""", (target,)).fetchone()
    if row is None:
        return None
    stamp = hashlib.sha256(json.dumps(tuple(row), ensure_ascii=False).encode()).hexdigest()
    return row[3], stamp
