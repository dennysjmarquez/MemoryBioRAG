"""Open synthetic test: real stdio learning and baseline, shadow scope decisions."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import anyio

from core.mcp_server.route_provisional import visible_concepts
from core.memory.route_intermediate_decision import Candidate
from core.memory.route_scope_proposal import interpret_and_compare
from scripts.experimentos.ensayo_rutas_pistas import _args, _seed, _session


def proposal(text, period, detail, role):
    def span(value):
        start = text.index(value)
        return start, start + len(value)
    anchor = [span(period)]
    clue = [span(detail)] if detail in text else []
    return dict(episode_spans=anchor + (clue if role == 'positive' else []),
                negated_spans=clue if role == 'negated' else [],
                other_episode_spans=clue if role == 'other' else [])


async def run(game, map_path):
    counts = {arm: Counter(correctas=0, indebidas=0, omisiones=0, llamadas=0)
              for arm in ('actual', 'sombra')}
    rows = []
    with TemporaryDirectory(prefix='biorag-sombra-') as tmp:
        root = Path(tmp)
        for i, episode in enumerate(game):
            home = root / str(i)
            home.mkdir()
            seed = home / 'seed.db'
            _seed(seed, episode['memories'])
            target, rival = episode['target'], episode['rival']
            async with _session(seed, True, map_path) as call:
                miss = await call('recordar', _args(episode['miss'], episode['original']))
                hit = await call('recordar', _args(episode['recovery']))
                if target in visible_concepts(miss) or target not in {x['concepto'] for x in hit['resultados']}:
                    raise ValueError('ineligible learning episode')
                receipt = await call('feedback', dict(concepto=target, util=True, confirmar_ruta=True,
                    intento_ruta=miss['ruta_provisional']['referencia'],
                    recuperacion_ruta=hit['ruta_provisional']['referencia']))
                if receipt.get('ruta', {}).get('estado') != 'guardada_en_observacion':
                    raise ValueError('route not saved')
            image = seed.read_bytes()
            entry, cue, rival_cue = ('duration', episode['period']), ('setting', episode['anchor']), ('setting', episode['other'])
            registry = {episode['period']: entry, episode['variant']: cue}
            candidates = {target: Candidate(frozenset({entry, cue}), frozenset({rival_cue})),
                          rival: Candidate(frozenset({entry, rival_cue}), frozenset({cue}))}
            for j, case in enumerate(episode['cases']):
                folder = home / str(j)
                folder.mkdir()
                db = folder / 'case.db'
                db.write_bytes(image)
                async with _session(db, True, map_path) as call:
                    response = await call('recordar', _args(episode['reader'], case['text']))
                normal = visible_concepts({key: value for key, value in response.items() if key != 'aporte_ruta'})
                actual = [o['concepto'] for o in response.get('aporte_ruta', [])]
                # Oracle scope supplied by the fixture author, not an interpreter result.
                supplied = proposal(case['text'], episode['period'], episode['variant'], case['role'])
                shadow = interpret_and_compare(case['text'], lambda _: [supplied], registry=registry,
                            candidates=candidates, routes={target: (frozenset({entry}), cue)}, ordinary_visible=normal)
                expected = target if case['role'] == 'positive' else None
                if expected in normal and expected is not None:
                    raise ValueError('ordinary hit cannot count as a route rescue')
                per_arm = {'actual': actual, 'sombra': [shadow] if shadow else []}
                for arm, offers in per_arm.items():
                    c = counts[arm]
                    c['llamadas'] += 1
                    c['correctas'] += sum(o == expected for o in offers)
                    c['indebidas'] += sum(o != expected for o in offers)
                    c['omisiones'] += int(expected is not None and expected not in offers)
                rows.append(dict(episodio=i+1, caso=j+1, tipo=case['role'], ofertas=per_arm, llamadas=1))
    return dict(aprendizajes=len(game), resultados=rows, totales=counts)


if __name__ == '__main__':
    import sys
    fixture, mapping = map(Path, sys.argv[1:])
    raw = fixture.read_bytes()
    report = anyio.run(run, json.loads(raw), mapping.resolve())
    report['juego_sha256'] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
