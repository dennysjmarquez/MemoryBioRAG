import json
import pytest

from core.memory.route_cue_equivalences import load_equivalences, rewrites


def test_directed_rewrite_preserves_other_entity_and_punctuation(tmp_path):
    path = tmp_path / 'pairs.json'
    path.write_text(json.dumps({'piedra lunar': 'roca celeste', 'roca celeste': 'mineral azul'}))
    rules = load_equivalences(path)
    assert rewrites('¿Piedra lunar azul?', rules) == [('¿roca celeste azul?', 'piedra lunar', 'roca celeste')]
    assert rewrites('No quiero piedra lunar', rules) == []
    assert rewrites('piedra, lunar', rules) == []


def test_invalid_rules_rejected(tmp_path):
    path = tmp_path / 'pairs.json'
    path.write_text('{"sin agua":"con agua"}')
    with pytest.raises(ValueError):
        load_equivalences(path)
