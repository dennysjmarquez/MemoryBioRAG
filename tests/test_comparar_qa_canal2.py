"""Check paired channel-2 reporting against hand-computable examples."""
import math

import pytest

from scripts.comparar_qa_canal2 import comparar


def test_mide_entradas_y_salidas_aunque_el_recall_neto_no_cambie():
    rows = [dict(id='pierde', idioma='es', objetivo='p', elegibles=['p', 'd'],
                 historico=['p'], estable=['p'], ancla=['d']),
            dict(id='gana', idioma='es', objetivo='p', elegibles=['p', 'd'],
                 historico=['d'], estable=['d'], ancla=['d', 'p']),
            dict(id='ausente', idioma='es', objetivo='p', elegibles=['d'],
                 historico=['d'], estable=['d'], ancla=['d'])]
    report = comparar(rows)['es']
    assert report['fuera_pool'] == ['ausente']
    assert report['cambios']['estable_a_ancla']['sale_top5'] == ['pierde']
    assert report['cambios']['estable_a_ancla']['entra_top5'] == ['gana']
    assert report['metricas']['ancla']['R5'] == report['metricas']['estable']['R5'] == 1 / 3
    assert report['metricas']['ancla']['P5_objetivo'] == 1 / 15
    assert report['metricas']['ancla']['MRR5'] == 1 / 6
    assert report['metricas']['ancla']['NDCG5_objetivo'] == pytest.approx(1 / (3 * math.log2(3)))
