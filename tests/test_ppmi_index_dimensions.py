import numpy as np
import pytest

from core.memory_store import SQLiteMemoryBioRAG
from core.ppmi_hybrid_search import IndicesBioRAG, score_candidato
from core.ppmi_vectorizer import reindexar_ppmi_svd


def test_ppmi_sqlite_roundtrip_oov_and_malformed_dimensions(tmp_path):
    path = tmp_path / 'memory.db'
    db = SQLiteMemoryBioRAG(str(path))
    try:
        db.conn.executemany(
            "INSERT INTO largo_plazo(concepto,contenido,estado) VALUES (?,?,'activo')",
            [('gato', 'gato felino minino mascota hogar'),
             ('perro', 'perro can mascota hogar ladrido'),
             ('color', 'azul verde rojo círculo cuadrado'),
             ('forma', 'círculo esfera cuadrado rectangular azul')],
        )
        db.conn.commit()
        assert reindexar_ppmi_svd(db.conn, dim=4) == 4
        idx = IndicesBioRAG(path)
        known = idx.vector_query(['minino'])
        assert known.shape == (4,) and np.isfinite(known).all() and np.linalg.norm(known) > 0
        np.testing.assert_array_equal(idx.vector_query(['zzqx']), np.zeros(4))
        assert score_candidato(idx, known, {'minino'}, False, 'ausente', set())[0] == 0.0
        db.conn.execute('UPDATE nodos SET vector=? WHERE concepto=?',
                        (np.zeros(3, dtype=np.float32).tobytes(), 'gato'))
        db.conn.commit()
        with pytest.raises(ValueError, match='inconsistent vector dimensions'):
            IndicesBioRAG(path)
    finally:
        db.conn.close()
