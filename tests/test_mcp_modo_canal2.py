from core.mcp_server.search import _opciones_canal2


def test_modo_invalido_avisa_sin_cambiar_fallback(caplog, capsys):
    _opciones_canal2.cache_clear()
    assert _opciones_canal2('ancla-c3') == _opciones_canal2('ancla-c3') == {}
    assert len(caplog.records) == 1
    for parte in ('ancla-c3', 'ancla_c3', 'manual_estable', 'historico', 'orden histórico'):
        assert parte in caplog.text
    assert not capsys.readouterr().out


def test_modos_validos_no_avisan(caplog):
    _opciones_canal2.cache_clear()
    assert _opciones_canal2('historico') == {}
    assert _opciones_canal2('ancla_c3') == {'ancla_c3': True}
    assert _opciones_canal2('manual_estable') == {'estable_por_raiz': True}
    assert not caplog.records
