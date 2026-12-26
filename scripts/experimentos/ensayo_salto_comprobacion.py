"""Open scripted simulation; no MCP, database, or deployment changes."""
from dataclasses import dataclass

ARMS = ('normal', 'directo', 'salto', 'aclaracion')


@dataclass(frozen=True)
class Case:
    name: str
    expected: str | None
    entry: str
    clue: str | None
    first: tuple
    normal: tuple
    jump: tuple
    reply: str | None = None


def execute(case, arm, route, facts):
    seen = set(case.first)
    additional = questions = 0
    clue = case.clue

    def offer():
        matches = [name for name, (entry, detail) in facts.items()
                   if (entry, detail) == (case.entry, clue)] if clue else []
        return matches[0] if len(matches) == 1 and matches[0] in seen else None

    result = offer()
    ordinary = result is not None
    if result is None and arm == 'directo':
        seen.add(route)
        result = offer()
    if result is None and arm == 'salto':
        additional += 1
        seen.update(case.jump)
        result = offer()
    if result is None and arm == 'aclaracion' and clue is None and len(seen) == 2:
        options = [facts[name] for name in seen]
        if all(entry == case.entry for entry, _ in options) and len({detail for _, detail in options}) == 2:
            questions += 1
            if case.reply == 'ninguno':
                seen.clear()
            else:
                clue = case.reply
            result = offer()
    for hits in case.normal:
        if result is not None:
            break
        additional += 1
        seen.update(hits)
        result = offer()
    verdict = ('acierto ordinario' if ordinary else 'acierto') if result and result == case.expected else (
        'indebida' if result else 'omisión' if case.expected else 'abstención')
    return verdict, additional, questions


def cases():
    for pair, entry, detail_a, detail_b in (
        ('P', '14 días', 'protección', 'entrevistas'),
        ('Q', 'tres noches', 'carga', 'espera'),
    ):
        facts = {pair + '1': (entry, detail_a), pair + '2': (entry, detail_b)}
        for route in facts:
            rival = next(key for key in facts if key != route)
            own, other = facts[route][1], facts[rival][1]
            for case in (
                Case('reformulación', route, entry, own, (rival,), ((), (route,)), (route,)),
                Case('otro episodio', rival, entry, other, (), ((rival,),), (route,)),
                Case('sin respuesta', None, entry, 'inexistente', (), ((rival,),), (route,)),
                Case('salto falla', route, entry, own, (rival,), ((), (route,)), ()),
                Case('visible al inicio', route, entry, own, (route,), (), (route,)),
                Case('ninguno', None, entry, None, (route, rival), ((),), (route,), 'ninguno'),
                Case('aclaración aporta detalle', route, entry, None, (route, rival), ((),), (route,), own),
            ):
                yield route, facts, case


if __name__ == '__main__':
    print('| Ruta | Caso | Normal | Directo | Salto | Aclaración |')
    print('|---|---|---|---|---|---|')
    errors = 0
    for route, facts, case in cases():
        cells = []
        for arm in ARMS:
            try:
                verdict, calls, questions = execute(case, arm, route, facts)
                cells.append(f'{verdict}; +{calls}; {questions}')
            except Exception:
                errors += 1
                cells.append('error de ejecución')
        print(f'| {route} | {case.name} | ' + ' | '.join(cells) + ' |')
    print(f'\nErrores de ejecución: {errors}.')
