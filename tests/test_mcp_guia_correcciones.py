from mcp.server.fastmcp import FastMCP

from core.mcp_server import concept_hub_tools, corrections, search


def test_descripciones_mcp_distinguen_puente_relevancia_y_vigencia(monkeypatch):
    monkeypatch.delenv('BIORAG_TEMPORAL_PROTOTYPE', raising=False)
    mcp = FastMCP('guia de herramientas')
    concept_hub_tools.register(mcp)
    corrections.register(mcp, stdio=True)
    search.register(mcp)
    tools = {tool.name: tool for tool in mcp._tool_manager.list_tools()}
    hub = tools['concept_hub_crear'].description
    assert 'no dato vigente' in hub
    assert 'registrar_correccion' in hub
    assert 'EXACTAMENTE 5 bridges' in hub
    proposal = tools['registrar_correccion'].description
    assert 'DEV y Stable no son' in proposal
    assert 'NO usar como ajuste de ranking' in proposal
    assert 'incluso con el prototipo temporal apagado' in proposal
    confirm = tools['confirmar_correccion'].description
    assert 'contexto_vigencia explícito' in confirm
    for name in ('recordar', 'buscar'):
        schema = tools[name].parameters['properties']['contexto_vigencia']
        assert 'Opcional con el prototipo temporal apagado' in schema['description']
        assert 'retrieval_gap' in schema['description']
