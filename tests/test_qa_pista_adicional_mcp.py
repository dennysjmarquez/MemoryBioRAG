import asyncio

from pathlib import Path


def test_shadow_followup_needs_exact_fragment_and_keeps_visible_top(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from qa_pista_reformulacion_c2 import trial

    top = [dict(concepto=f'n{i}', resumen=f'Término de consulta: rutina{i}.')
           for i in range(5)]
    extra = [dict(concepto='pista', resumen='Válvula. Término de consulta: onice.')]

    class FakeMCP:
        def __init__(self, correct):
            self.correct = correct
            self.calls = []

        async def call(self, tool, args):
            self.calls.append(args['query'])
            if len(self.calls) == 1:
                return None, {'resultados': [dict(concepto='raiz', contenido='Acta',
                                                  asociaciones_enriquecidas=top)]}
            if args['query'] == 'onice':
                return None, {'resultados': [dict(concepto='fuente', contenido=(
                    'Girar en sentido horario.' if self.correct else 'Sin instrucciones.'))]}
            return None, {'resultados': []}

    for correct in (True, False):
        mcp = FakeMCP(correct)
        result = asyncio.run(trial(mcp, {'query': '¿Cómo se abre la válvula?'},
                                   'fuente', 'Girar en sentido horario.', raiz='raiz',
                                   overflow=extra, traza_detallada=True))
        assert result['vecinos'] == [n['concepto'] for n in top]
        assert result['verificado'] is correct
        assert result['llamadas'] == 3
        assert mcp.calls[1:] == ['rutina0', 'onice']
