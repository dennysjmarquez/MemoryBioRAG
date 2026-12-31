"""Open ablation: identical lexical evidence, different episode attribution."""
from collections import Counter
import argparse
import hashlib
from random import Random
import json
from pathlib import Path

from core.memory.route_intermediate_decision import Candidate, Reading, resolve_readings
from core.memory.route_intermediate_language import bind_scoped_reading, bind_user_spans
from core.memory.route_scope_proposal import interpret_and_compare


def cases():
    examples = (
        ('dos semanas', 'barrera para proteger', 'taller práctico', 'es'),
        ('three days', 'waiting area', 'loading bay', 'en'),
        ('cuatro meses', 'banco de datos', 'archivo físico', 'es'),
    )
    for period, phrase, alternative, lang in examples:
        duration = ('duracion', period)
        clue, opposite = ('detalle', phrase), ('detalle', alternative)
        registry = {period: duration, phrase: clue, alternative: opposite}
        candidates = {'p': Candidate(frozenset({duration, clue}), frozenset({opposite})),
                      'n': Candidate(frozenset({duration, opposite}), frozenset({clue}))}
        for target, term, fact in (('p', phrase, clue), ('n', alternative, opposite)):
            routes = {target: (frozenset({duration}), fact)}
            if lang == 'es':
                texts = (f'¿Qué pasó con lo de {period} que tenía {term}?',
                         f'Lo de {period}, pero no el de {term}.',
                         f'Busco lo de {period}. Lo de {term} era otro episodio.')
            else:
                texts = (f'What happened to the {period} one with a {term}?',
                         f'The {period} one, not the one with a {term}.',
                         f'I mean the {period} one. The {term} was a different episode.')
            for role, text in enumerate(texts):
                spans = tuple((text.index(value), text.index(value) + len(value)) for value in (period, term))
                yield text, spans, role, registry, candidates, routes, target if role == 0 else None


def run(external=None, reviewer=None, *, by_role=False):
    arms = ('lexico', 'alcance_anotado') if external is None else ('alcance_propuesto',)
    if reviewer is not None and external is not None:
        arms += ('propuesto_mas_revision',)
    counts = {arm: Counter(aciertos=0, indebidas=0, omisiones=0, abstenciones=0) for arm in arms}
    breakdown = {name: {arm: Counter(aciertos=0, indebidas=0, omisiones=0, abstenciones=0)
                        for arm in arms} for name in ('afirmacion', 'negacion', 'otro_episodio')}
    for index, (text, spans, role, registry, candidates, routes, expected) in enumerate(cases()):
        context = dict(candidates=candidates, routes=routes, ordinary_visible=('distractor',))
        if external is not None:
            outputs = {'alcance_propuesto': interpret_and_compare(
                text, lambda _: external[index], registry=registry, **context)}
            if reviewer is not None:
                outputs['propuesto_mas_revision'] = interpret_and_compare(
                    text, lambda _: external[index], challenge=lambda _: reviewer[index],
                    registry=registry, **context)
        else:
            literal = bind_user_spans(text, spans, registry)
            scoped = bind_scoped_reading(
                text, episode_spans=spans if role == 0 else spans[:1],
                negated_spans=spans[1:] if role == 1 else (),
                other_episode_spans=spans[1:] if role == 2 else (), registry=registry,
            )
            if literal is None or scoped is None:
                raise ValueError('invalid open fixture')
            outputs = {arm: resolve_readings([reading], **context) for arm, reading in
                       (('lexico', Reading(literal)), ('alcance_anotado', scoped))}
        for arm, result in outputs.items():
            key = ('aciertos' if result == expected else 'indebidas') if result else (
                'omisiones' if expected else 'abstenciones')
            counts[arm][key] += 1
            breakdown[('afirmacion', 'negacion', 'otro_episodio')[role]][arm][key] += 1
    return {'totales': counts, 'por_tipo': breakdown} if by_role else counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--exportar-turnos', action='store_true')
    group.add_argument('--respuestas', type=Path)
    parser.add_argument('--revision', type=Path, help='Independent reviewer responses bound to the same export')
    parser.add_argument('--orden', type=int, default=0, help='Recorded export permutation seed')
    args = parser.parse_args()
    if args.revision and not args.respuestas:
        parser.error('--revision needs --respuestas')
    turns = [row[0] for row in cases()]
    order = list(range(len(turns)))
    Random(args.orden).shuffle(order)
    ordered = [turns[index] for index in order]
    export = json.dumps(ordered, ensure_ascii=False, separators=(',', ':'))
    seal = hashlib.sha256(export.encode()).hexdigest()
    if args.exportar_turnos:
        print(export)
    elif args.respuestas:
        def load_answers(path):
            data = json.loads(path.read_text())
            if (not isinstance(data, dict) or data.get('turnos_sha256') != seal
                    or not isinstance(data.get('propuestas'), list) or len(data['propuestas']) != len(turns)):
                parser.error('response needs the exact export seal and one proposal list per turn')
            return dict(zip(order, data['propuestas'], strict=True))

        primary = load_answers(args.respuestas)
        reviewer = load_answers(args.revision) if args.revision else None
        print(json.dumps(run(primary, reviewer, by_role=True), sort_keys=True))
    else:
        print(json.dumps(run(), sort_keys=True))
