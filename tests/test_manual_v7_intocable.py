"""
Regresión: `manual_v7` (enlaces históricos del agente) es tan intocable como `manual`
para los procesos automáticos de desgaste y poda.

Auditoría del 06-12-2026: el motor ya filtra con `constants.SQL_NO_ES_DEL_AGENTE`
(`tipo NOT IN ('manual', 'manual_v7')`) y `TIPOS_SINAPSIS_AGENTE`, pero
`test_enlaces_del_agente_intocables.py` solo ejercitaba `manual` en el LTD guiado,
la ruta termodinámica (F4) de la consolidación y la Hormiguita. Aquí se cubren los
dos tipos en cada ruta, con un control automático que sí cambia. No modifica `core/`.
"""

import time

import pytest

VIEJO = time.time() - 30 * 86400  # sin uso hace 30 días → el desgaste aplica
TIPOS_AGENTE = ["manual", "manual_v7"]


@pytest.fixture()
def cerebro(tmp_path):
    from core.memory_store import SQLiteMemoryBioRAG
    c = SQLiteMemoryBioRAG(str(tmp_path / "manual_v7.db"))
    yield c
    try:
        c.cerrar_sistema()
    except Exception:
        pass


def _arista(c, a, b, peso, tipo, ultimo_uso=VIEJO):
    for o, d in ((a, b), (b, a)):
        c.cursor.execute(
            "INSERT OR REPLACE INTO sinapsis (origen, destino, peso, tipo, creado_en, ultimo_uso) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (o, d, peso, tipo, VIEJO, ultimo_uso),
        )
    c.conn.commit()


def _peso(c, a, b):
    c.cursor.execute("SELECT peso FROM sinapsis WHERE origen = ? AND destino = ?", (a, b))
    fila = c.cursor.fetchone()
    return None if fila is None else fila[0]


@pytest.mark.parametrize("tipo", TIPOS_AGENTE)
def test_desgaste_sin_poda_no_baja_enlace_del_agente(cerebro, tipo):
    # Peso alto: separa el desgaste (0.95×) de la poda (< 0.05).
    _arista(cerebro, "m1", "m2", 0.5, tipo)
    _arista(cerebro, "a1", "a2", 0.5, "co_ocurrencia")
    cerebro.ciclo_sueno_consolidacion()
    assert _peso(cerebro, "m1", "m2") == pytest.approx(0.5)
    assert _peso(cerebro, "m2", "m1") == pytest.approx(0.5)
    assert _peso(cerebro, "a1", "a2") < 0.5  # control: el automático sí se desgasta


@pytest.mark.parametrize("tipo", TIPOS_AGENTE)
def test_poda_termodinamica_f4_en_consolidacion(cerebro, tipo, monkeypatch):
    import core.dmn_engine as dmn
    monkeypatch.setattr(dmn, "TERMODINAMICA_DMN", True)
    _arista(cerebro, "m1", "m2", 0.01, tipo)
    _arista(cerebro, "a1", "a2", 0.01, "pmi_hebbiano")
    cerebro.ciclo_sueno_consolidacion()
    assert _peso(cerebro, "m1", "m2") == pytest.approx(0.01)
    assert _peso(cerebro, "m2", "m1") == pytest.approx(0.01)


@pytest.mark.parametrize("tipo", TIPOS_AGENTE)
def test_ltd_guiado_directo(cerebro, tipo):
    from core.dmn_engine import podar_ltd_guiado
    _arista(cerebro, "m1", "m2", 0.01, tipo)
    podar_ltd_guiado(cerebro)
    cerebro.conn.commit()
    assert _peso(cerebro, "m1", "m2") == pytest.approx(0.01)
    assert _peso(cerebro, "m2", "m1") == pytest.approx(0.01)


@pytest.mark.parametrize("tipo", TIPOS_AGENTE)
def test_hormiguita_cuarentena_se_niega(cerebro, tipo):
    from core.dmn_reflexion import _mover_a_cuarentena
    _arista(cerebro, "m1", "m2", 0.5, tipo)
    _arista(cerebro, "a1", "a2", 0.5, "co_ocurrencia")
    assert _mover_a_cuarentena("m1", "m2", "sinapsis", cerebro, "espuria", 0.99) is False
    assert _peso(cerebro, "m1", "m2") == pytest.approx(0.5)
    assert _mover_a_cuarentena("a1", "a2", "sinapsis", cerebro, "espuria", 0.99) is True  # control


@pytest.mark.parametrize("tipo", TIPOS_AGENTE)
def test_hormiguita_veredictos_no_borran_ni_repesan(cerebro, tipo):
    from core.dmn_reflexion import _aplicar_veredicto, _aplicar_veredicto_nodo
    _arista(cerebro, "m1", "m2", 0.5, tipo)
    borrar = {"capa": "sinapsis_directa", "ref": "m2", "accion": "eliminar", "confianza": 0.99}
    repesar = {"capa": "sinapsis_directa", "ref": "m2", "accion": "reponderar",
               "confianza": 0.99, "peso_sugerido": 0.1}
    assert _aplicar_veredicto_nodo("m1", borrar, cerebro) is False
    assert _aplicar_veredicto_nodo("m1", repesar, cerebro) is False
    assert _aplicar_veredicto(cerebro, {"id": "sinapsis_directa:m1->m2", "accion": "eliminar",
                                        "confianza": 0.99}) is False
    assert _aplicar_veredicto(cerebro, {"id": "sinapsis_directa:m1->m2", "accion": "reponderar",
                                        "confianza": 0.99, "peso_sugerido": 0.1}) is False
    assert _peso(cerebro, "m1", "m2") == pytest.approx(0.5)
