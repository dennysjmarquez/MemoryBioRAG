from scripts.qa_peso_nacimiento_sombra import ejecutar


def test_mismo_nacimiento_con_pesos_historicos_y_neuronales():
    historical = ejecutar()
    active = ejecutar(activo=True)
    assert [(r['origen'], r['destino'], r['tipo']) for r in historical['aristas']] == [
        (r['origen'], r['destino'], r['tipo']) for r in active['aristas']]
    assert sorted(r['historico'] for r in historical['aristas']) == [.4, .5]
    assert [r['historico'] for r in active['aristas']] == [.9, .9]


def test_fallo_recupera_piso_por_ruta():
    fallback = ejecutar(activo=True, falla=True)
    assert sorted(r['historico'] for r in fallback['aristas']) == [.4, .5]
    assert fallback['propuestas_persistidas'] == 0
