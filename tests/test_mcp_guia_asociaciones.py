from core.mcp_server.search import register


def test_ambas_herramientas_explican_como_leer_las_asociaciones():
    descriptions = {}

    class MCP:
        def tool(self, *, name, description):
            descriptions[name] = description
            return lambda fn: fn

    register(MCP())
    for name in ('recordar', 'buscar'):
        text = descriptions[name]
        assert 'Los vecinos son pistas, no evidencia' in text
        assert 'no lo recuperé con esta búsqueda' in text
        assert 'esta llamada no reportó enlaces nuevos' in text
        assert 'orden histórico frente a C3' in text
        assert 'ni hagas el ensayo sobre la base viva' in text
    assert 'CUÁNDO PEDIR LA LISTA COMPLETA' in descriptions['recordar']


def test_aviso_brecha_no_repite_rafaga_ni_ordena_guardar():
    from core.mcp_server.search import _aviso_brecha

    normal = _aviso_brecha('0 resultados', rafaga_ejecutada=False)
    rafaga = _aviso_brecha('score_top=0.34', rafaga_ejecutada=True)
    assert 'ampliar con una ráfaga' in normal
    assert 'La ráfaga ya se ejecutó' in rafaga
    assert 'ampliar con una ráfaga' not in rafaga
    for aviso in (normal, rafaga):
        assert 'no demuestra ausencia' in aviso
        assert 'No guardes ni modifiques' in aviso
        assert 'desde y hasta' in aviso
