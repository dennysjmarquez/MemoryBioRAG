import pytest

from scripts.validar_corpus_pistas_c2 import validar


def test_separa_evidencia_de_entradas_y_agrupa_episodios():
    case = dict(id='x', episodio='e', idioma='es', query='¿Dónde?', sustantivos_clave='lugar')
    gold = dict(id='x', evidencia=[dict(fuente='n1', fragmento='En el taller.')], pistas=['n2'], abstencion=False)
    assert validar([case, dict(case, id='y')], [gold, dict(gold, id='y')]) == dict(casos=2, episodios=1, idiomas=['es'])
    with pytest.raises(ValueError):
        validar([dict(case, pistas=['n2'])], [gold])
    with pytest.raises(ValueError):
        validar([case], [dict(gold, abstencion=True)])
