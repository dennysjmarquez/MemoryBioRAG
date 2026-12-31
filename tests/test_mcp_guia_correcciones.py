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
    assert 'Producción y pruebas son' in proposal
    assert 'NO usar como ajuste de ranking' in proposal
    assert 'incluso con el prototipo temporal apagado' in proposal
    confirm = tools['confirmar_correccion'].description
    assert 'contexto_vigencia explícito' in confirm
    for name in ('recordar', 'buscar'):
        schema = tools[name].parameters['properties']['contexto_vigencia']
        assert 'Opcional con el prototipo temporal apagado' in schema['description']
        assert 'retrieval_gap' in schema['description']


def test_guias_de_escritura_y_comunicacion_no_dependen_de_un_corpus():
    from core.mcp_server import communication, write

    mcp = FastMCP('guia general')
    communication.register(mcp)
    write.register(mcp)
    tools = {tool.name: tool for tool in mcp._tool_manager.list_tools()}
    learn = tools['aprender']
    assert 'no retira por sí solo el dato anterior' in learn.description
    msg = tools['comunicar']
    assert 'origen' in msg.parameters['required']
    assert 'identificador del destinatario en tu instalación' in msg.parameters['properties']['destino']['description']
    for name in ('aprender', 'comunicar', 'leer_mensajes', 'marcar_como_leido'):
        tool = tools[name]
        text = (tool.description + str(tool.parameters)).casefold()
        assert not any(term in text for term in ('dennys', 'athena', 'artemis', 'hermes'))


def test_catalogo_publicado_advierte_efectos_antes_de_los_detalles():
    from core.mcp_server.server import _build_server

    tools = {t.name: t for t in _build_server(corrections_stdio=True)._tool_manager.list_tools()}
    signals = {
        'recordar': 'puede crear enlaces',
        'buscar': 'no toda la interfaz',
        'actualizar': 'flujo de correcciones',
        'leer_mensajes': 'marcados como leídos',
        'consolidar': 'puede cambiar conexiones',
        'hormiguita': 'puede podar conexiones',
        'export_sync': 'sync_status',
        'export_full': 'no es una consulta',
    }
    for name, signal in signals.items():
        assert signal in tools[name].description.split('\n\n', 1)[0], name
    assert 'autor' in tools['recordar'].parameters['properties']
    assert 'autor' not in tools['buscar'].parameters['properties']


def test_catalogo_compacto_solo_retira_alias_legacy(monkeypatch):
    from core.mcp_server.server import _build_server

    for stdio in (True, False):
        monkeypatch.delenv('BIORAG_MCP_LEGACY_ALIASES', raising=False)
        legacy = {t.name: t.parameters for t in _build_server(
            corrections_stdio=stdio)._tool_manager.list_tools()}
        monkeypatch.setenv('BIORAG_MCP_LEGACY_ALIASES', '0')
        compact = {t.name: t.parameters for t in _build_server(
            corrections_stdio=stdio)._tool_manager.list_tools()}
        assert legacy.keys() - compact.keys() == {'buscar', 'guardar'}
        assert compact == {name: schema for name, schema in legacy.items()
                           if name not in {'buscar', 'guardar'}}
        assert {'recordar', 'aprender'} <= compact.keys()
        assert legacy['guardar']['properties'].keys() == compact['aprender']['properties'].keys()
        assert legacy['buscar']['properties'].keys() <= compact['recordar']['properties'].keys()


def test_guia_distingue_inspeccion_sesion_y_consulta_externa(monkeypatch):
    from core.mcp_server.server import _build_server

    monkeypatch.setenv('BIORAG_MCP_LEGACY_ALIASES', '0')
    tools = {t.name: t.description for t in _build_server()._tool_manager.list_tools()}
    assert 'incluso si no envías resumen' in tools['contexto_fin']
    assert 'se envía a NotebookLM' in tools['oraculo_preguntar']
    assert 'para ver solo totales, usa introspeccion' in tools['mapear']
    assert 'no el contenido de los recuerdos' in tools['concept_hub_buscar']
    assert all(text.strip() for text in tools.values())


def test_lista_publica_prioriza_operaciones_y_relega_alias(monkeypatch):
    import asyncio
    from mcp.shared.memory import create_connected_server_and_client_session
    from core.mcp_server.server import _build_server

    async def listed_names(server):
        async with create_connected_server_and_client_session(server) as client:
            return [tool.name for tool in (await client.list_tools()).tools]

    route_tools = {'evaluar_aporte_ruta', 'revocar_ruta_provisional'}
    for rutas in ('1', '0'):
        monkeypatch.setenv('BIORAG_RUTA_PROVISIONAL', rutas)
        for flag in ('0', '1'):
            monkeypatch.setenv('BIORAG_MCP_LEGACY_ALIASES', flag)
            mcp = _build_server(corrections_stdio=True)
            names = asyncio.run(listed_names(mcp))
            assert names[:3] == ['recordar', 'aprender', 'consolidar']
            assert names[5:8] == ['registrar_correccion', 'revisar_correccion', 'confirmar_correccion']
            from core.mcp_server.server import _TOOL_PRIORITY, _LEGACY_ALIASES

            expected = _TOOL_PRIORITY + _LEGACY_ALIASES
            assert len(expected) == len(set(expected))
            if flag == '0':
                expected = tuple(name for name in expected if name not in {'buscar', 'guardar'})
            if rutas == '0':
                expected = tuple(name for name in expected if name not in route_tools)
            assert ('evaluar_aporte_ruta' in names) == (rutas == '1')
            assert tuple(names) == expected


def test_inicio_mcp_entrega_guia_breve_y_prompt_opcional():
    import asyncio
    from mcp.shared.memory import create_connected_server_and_client_session
    from core.mcp_server.prompt import MEMORY_BRIEF
    from core.mcp_server.server import _build_server

    async def verify():
        async with create_connected_server_and_client_session(_build_server()) as client:
            initial = await client.initialize()
            assert initial.instructions.startswith(MEMORY_BRIEF + '\n\n')
            assert '[BIORAG UPDATE AVAILABLE]' in initial.instructions
            prompt = await client.get_prompt('biorag-system-prompt')
            assert prompt.messages[0].content.text.startswith(MEMORY_BRIEF + '\n\n')

    asyncio.run(verify())
