"""Open synthetic test of a local one-neuron veto; never participates in MCP."""
from dataclasses import dataclass
import json
from math import exp


@dataclass(frozen=True)
class Example:
    episode: str
    eligible: bool  # existing hard guard; the neuron cannot override it
    features: tuple[float, ...]
    expected: bool


def probability(weights, features):
    value = weights[0] + sum(w * x for w, x in zip(weights[1:], features, strict=True))
    return 1 / (1 + exp(-max(-60, min(60, value))))


def fit(rows):
    rows = [row for row in rows if row.eligible]
    if not rows or {row.expected for row in rows} != {False, True}:
        raise ValueError('need eligible train examples of both classes')
    weights = [0.] * (len(rows[0].features) + 1)
    for _ in range(300):
        gradient = [0.] * len(weights)
        for row in rows:
            error = probability(weights, row.features) - row.expected
            for i, x in enumerate((1., *row.features)):
                gradient[i] += error * x
        for i in range(len(weights)):
            weights[i] -= .2 * (gradient[i] / len(rows) + .01 * weights[i])
    return weights


def evaluate(train, test, *, threshold=.65):
    if {row.episode for row in train} & {row.episode for row in test}:
        raise ValueError('episodes overlap')
    weights = fit(train)
    counts = {arm: dict(aciertos=0, indebidas=0, omisiones=0) for arm in ('regla', 'regla_mas_neurona')}
    for row in test:
        for arm, offered in (
            ('regla', row.eligible),
            ('regla_mas_neurona', row.eligible and probability(weights, row.features) >= threshold),
        ):
            key = 'aciertos' if offered and row.expected else 'indebidas' if offered else 'omisiones' if row.expected else None
            if key:
                counts[arm][key] += 1
    return counts


def open_fixture(prefix, count, *, shifted=False):
    """Mock numeric features: bridge strength and independent context coverage."""
    for i in range(count):
        key = f'{prefix}-{i}'
        jitter = (i % 4) * .02
        yield Example(key, True, (.93 - jitter, .88), True)
        yield Example(key, True, (.43 + jitter, .34), False)
        yield Example(key, False, (.98, .98), False)
        if shifted:
            # Near neighbor and unfamiliar positive: deliberately swap the
            # training correlation to see whether the model mistakes it for intent.
            yield Example(key, True, (.95, .91), False)
            yield Example(key, True, (.48, .40), True)


if __name__ == '__main__':
    train = list(open_fixture('train', 12))
    print(json.dumps({
        'control_separable': evaluate(train, list(open_fixture('control', 8))),
        'control_desplazado': evaluate(train, list(open_fixture('shift', 8, shifted=True))),
    }, sort_keys=True))
