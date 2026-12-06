"""Rareza local experimental (scripts/rareza_local_c3.py): equivalencia con C3 congelado y caché.

No prueba que la rareza local sea mejor; eso lo mide scripts/qa_rareza_local.py. Aquí solo se comprueba:
- con λ = 0 el brazo experimental es idéntico, entrada a entrada, a `anchor_c2.rank`;
- la rareza solo puede bajar, nunca subir;
- la caché se invalida por edición de contenido, cambio de estado, alta y baja, tanto desde la misma conexión
  (sin commit) como desde otra conexión (con commit), y no se reconstruye por escrituras irrelevantes.
"""
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from core.memory import anchor_c2  # noqa: E402
from core.memory.synapses import obtener_asociaciones_enriquecidas  # noqa: E402
import rareza_local_c3 as RL  # noqa: E402

ESQUEMA = '''
    CREATE TABLE largo_plazo(concepto TEXT PRIMARY KEY, estado TEXT, peso_sinaptico REAL, contenido TEXT,
        sinonimos TEXT, sustantivos_clave_exactos TEXT, sustantivos_clave TEXT, ultimo_acceso REAL);
    CREATE TABLE sinapsis(origen TEXT, destino TEXT, peso REAL, tipo TEXT);
    CREATE TABLE largo_plazo_dimensiones(concepto TEXT, dimension_id INT);
    CREATE TABLE dimensiones_semanticas(id INT, name TEXT, tipo_id INT, auto_generada INT);
    CREATE TABLE tipos_dimension(id INT, nombre TEXT);
    CREATE TABLE concept_hub_bridges(hub_id TEXT, bridge_text TEXT);
'''


def _poblar(db):
    db.executescript(ESQUEMA)
    filas = [("root", "zorvak memoria simbólica persistente qelmira", "zorvak, qelmira")]
    for i in range(9):
        texto = "zorvak huerta jardín" if i % 2 else "zorvak memoria persistente"
        filas.append((f"v{i}", texto + (" qelmira" if i == 4 else ""), "zorvak"))
    for i in range(30):
        filas.append((f"f{i}", "zorvak fondo de notas" if i % 5 else "fondo de notas", "zorvak" if i % 5 else ""))
    db.executemany("INSERT INTO largo_plazo VALUES (?, 'activo', 1, ?, '', ?, '', 0)", filas)
    db.executemany("INSERT INTO sinapsis VALUES ('root', ?, .7, 'co_ocurrencia')", [(f"v{i}",) for i in range(9)])
    db.commit()


@pytest.fixture
def base(tmp_path):
    ruta = tmp_path / "rl.db"
    db = sqlite3.connect(ruta)
    _poblar(db)
    yield ruta, db
    db.close()


def _visible(db, ordenar):
    store = SimpleNamespace(cursor=db.cursor())
    fila = obtener_asociaciones_enriquecidas(store, ["root"], estable_por_raiz=True,
                                             _ordenar=lambda r, p: ordenar(store.cursor, r, p))
    return [a["concepto"] for a in fila["root"]]


def test_lambda_cero_es_identico_a_c3_congelado(base):
    _ruta, db = base
    _c, _m, rarity = anchor_c2._load()
    congelado = _visible(db, anchor_c2.rank)
    cache = RL.CacheRarezaLocal(n0=float("inf"))       # λ = N / (N + ∞) = 0
    assert _visible(db, lambda cur, r, p: RL.rank_local(cur, r, p, cache=cache)) == congelado
    mezcla = cache.tabla(db, rarity)
    assert mezcla.lam == 0.0
    for u in ("zorvak", "memoria", "de", "the", "inexistente_xyz"):
        assert mezcla.get(u, 1.0) == rarity["unidades"].get(u, 1.0)


def test_solo_baja_nunca_sube(base):
    _ruta, db = base
    _c, _m, rarity = anchor_c2._load()
    cache = RL.CacheRarezaLocal()
    mezcla = cache.tabla(db, rarity)
    assert 0 < mezcla.lam < 1
    for u in list(mezcla.df) + ["inexistente_xyz"]:
        r_ev = rarity["unidades"].get(u, 1.0)
        assert mezcla.get(u, 1.0) <= r_ev
    # Ubicuo fuera de la tabla congelada: baja, con λ = 40/240 en esta base pequeña.
    assert rarity["unidades"].get("zorvak") is None
    assert mezcla.get("zorvak", 1.0) == pytest.approx(1 - mezcla.lam * (1 - mezcla.r_loc("zorvak")))
    assert mezcla.get("zorvak", 1.0) < 1.0
    assert mezcla.df["qelmira"] == 2 and mezcla.get("qelmira", 1.0) > mezcla.get("zorvak", 1.0)


def _df(cache, db, u):
    _c, _m, rarity = anchor_c2._load()
    return cache.tabla(db, rarity).df.get(u, 0)


CAMBIOS = {
    "edicion_contenido": ("UPDATE largo_plazo SET contenido = contenido || ' grelvon' WHERE concepto = 'f1'",
                          "grelvon", 0, 1),
    "estado_a_dormido": ("UPDATE largo_plazo SET estado = 'dormido' WHERE concepto = 'v4'", "qelmira", 2, 1),
    "alta": ("INSERT INTO largo_plazo VALUES ('nuevo', 'activo', 1, 'qelmira tardía', '', '', '', 0)",
             "qelmira", 2, 3),
    "baja": ("DELETE FROM largo_plazo WHERE concepto = 'v4'", "qelmira", 2, 1),
    "sustantivos_clave": ("UPDATE largo_plazo SET sustantivos_clave_exactos = 'qelmira' WHERE concepto = 'f2'",
                          "qelmira", 2, 3),
}


@pytest.mark.parametrize("nombre", sorted(CAMBIOS))
@pytest.mark.parametrize("ruta_escritura", ["misma_conexion", "otra_conexion"])
def test_invalidacion(base, nombre, ruta_escritura):
    ruta, db = base
    sql, unidad, antes, despues = CAMBIOS[nombre]
    cache = RL.CacheRarezaLocal()
    assert _df(cache, db, unidad) == antes
    assert _df(cache, db, unidad) == antes
    assert cache.eventos == {"reconstruccion": 1, "acierto_clave": 1}
    if ruta_escritura == "misma_conexion":
        db.execute(sql)                       # sin commit: la misma conexión ya lo ve
    else:
        otra = sqlite3.connect(ruta)
        otra.execute(sql)
        otra.commit()
        otra.close()
    assert _df(cache, db, unidad) == despues
    assert cache.eventos["reconstruccion"] == 2


def test_reactivar_desde_otra_conexion(base):
    ruta, db = base
    db.execute("UPDATE largo_plazo SET estado = 'dormido' WHERE concepto = 'v4'")
    db.commit()
    cache = RL.CacheRarezaLocal()
    assert _df(cache, db, "qelmira") == 1
    otra = sqlite3.connect(ruta)
    otra.execute("UPDATE largo_plazo SET estado = 'activo' WHERE concepto = 'v4'")
    otra.commit()
    otra.close()
    assert _df(cache, db, "qelmira") == 2


@pytest.mark.parametrize("ruta_escritura", ["misma_conexion", "otra_conexion"])
def test_escritura_irrelevante_no_reconstruye(base, ruta_escritura):
    ruta, db = base
    cache = RL.CacheRarezaLocal()
    _df(cache, db, "zorvak")
    sql = "UPDATE largo_plazo SET ultimo_acceso = 99 WHERE concepto = 'root'"
    if ruta_escritura == "misma_conexion":
        db.execute(sql)
    else:
        otra = sqlite3.connect(ruta)
        otra.execute(sql)
        otra.commit()
        otra.close()
    _df(cache, db, "zorvak")
    assert cache.eventos == {"reconstruccion": 1, "acierto_firma": 1}


def test_mismo_recuento_y_rowid_no_engana(base):
    """El atajo COUNT(*) + MAX(rowid) no vería este cambio; la caché sí."""
    ruta, db = base
    cache = RL.CacheRarezaLocal()
    conteo = db.execute("SELECT COUNT(*), MAX(rowid) FROM largo_plazo").fetchone()
    assert _df(cache, db, "grelvon") == 0
    otra = sqlite3.connect(ruta)
    otra.execute("UPDATE largo_plazo SET contenido = 'grelvon' WHERE concepto = 'f3'")
    otra.commit()
    otra.close()
    assert db.execute("SELECT COUNT(*), MAX(rowid) FROM largo_plazo").fetchone() == conteo
    assert _df(cache, db, "grelvon") == 1
