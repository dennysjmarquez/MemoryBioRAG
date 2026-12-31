"""Open falsification: can punctuation alone serve as a cheap scope reviewer?"""
from collections import Counter
import json

from core.memory.route_intermediate_decision import Candidate
from core.memory.route_scope_proposal import interpret_and_compare


def shape_review(turn):
    # Only observes form. No intent labels, destinations, or cue vocabulary.
    return None if any(mark in turn.strip().rstrip('.?!') for mark in ',.;:') else []


def run():
    duration, detail = ('duracion', '14d'), ('rasgo', 'proteccion')
    registry = {'dos semanas': duration, 'barrera': detail}
    candidates = {'p': Candidate(frozenset({duration, detail})),
                  'n': Candidate(frozenset({duration}), frozenset({detail}))}
    variants = (
        ('¿Cuál era lo de dos semanas con barrera?', True),
        ('Lo de dos semanas, el que tenía barrera.', True),
        ('Lo de dos semanas pero queda excluido el de la barrera', False),
        ('Lo de dos semanas. La barrera era de otro episodio.', False),
    )

    def lexical_proposal(turn):
        spans = [(turn.index(phrase), turn.index(phrase) + len(phrase)) for phrase in registry]
        return [dict(episode_spans=spans, negated_spans=[], other_episode_spans=[])]

    report = {}
    for name, reviewer in (('lexico', None), ('revision_formal', shape_review)):
        counts = Counter(aciertos=0, indebidas=0, omisiones=0, abstenciones=0)
        for text, expected in variants:
            offer = interpret_and_compare(text, lexical_proposal, challenge=reviewer,
                                          registry=registry, candidates=candidates,
                                          routes={'p': (frozenset({duration}), detail)},
                                          ordinary_visible=('x',))
            key = ('aciertos' if expected else 'indebidas') if offer else (
                'omisiones' if expected else 'abstenciones')
            counts[key] += 1
        report[name] = counts
    return report


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True))
