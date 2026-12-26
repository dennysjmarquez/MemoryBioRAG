import pytest

from scripts.experimentos.neurona_rutas import Example, evaluate, open_fixture


def test_same_episode_cannot_train_and_test():
    data = list(open_fixture('shared', 1))
    with pytest.raises(ValueError, match='overlap'):
        evaluate(data, data)


def test_neuron_cannot_override_hard_guard():
    train = list(open_fixture('train', 12))
    report = evaluate(train, [Example('heldout', False, (1., 1.), False)])
    assert all(counts['indebidas'] == 0 for counts in report.values())


def test_shift_exposes_failure_despite_clean_separable_control():
    train = list(open_fixture('train', 12))
    clean = evaluate(train, list(open_fixture('clean', 8)))['regla_mas_neurona']
    shifted = evaluate(train, list(open_fixture('shift', 8, shifted=True)))['regla_mas_neurona']
    assert clean == dict(aciertos=8, indebidas=0, omisiones=0)
    assert shifted == dict(aciertos=8, indebidas=8, omisiones=8)


def test_identical_signals_cannot_separate_opposite_intents():
    train = list(open_fixture('train', 12))
    identical = [Example('positive', True, (.95, .91), True),
                 Example('different-episode', True, (.95, .91), False)]
    for threshold in (0., .65, 1.):
        result = evaluate(train, identical, threshold=threshold)['regla_mas_neurona']
        assert result['indebidas'] + result['omisiones'] == 1
