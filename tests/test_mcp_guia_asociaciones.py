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
