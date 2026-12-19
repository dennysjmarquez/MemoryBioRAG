"""Strict Phase A control; run explicitly with pytest tests/diagnostic_route_invariance.py.

Reproduces the open zero-tolerance corpus-growth blocker; see preregistration.
"""
from test_route_phase_a import _run_route_cycle

def test_corpus_growth_invariance(tmp_path, monkeypatch, capsys):
    # Same inputs and snapshot; only three predeclared out-of-topic rows differ.
    baseline_size, baseline = _run_route_cycle(tmp_path, monkeypatch, capsys, expanded=False)
    expanded_size, expanded = _run_route_cycle(tmp_path, monkeypatch, capsys, expanded=True)
    assert baseline_size == expanded_size
    before, after = baseline[1], expanded[1]
    differences = sorted({key for a, b in zip(before, after) for key in a.keys() | b.keys()
                          if a.get(key) != b.get(key)})
    assert expanded == baseline, dict(
        base_corpus=baseline_size, added=3, top5_order_equal=[x['concepto'] for x in before] ==
        [x['concepto'] for x in after], changed_top5_fields=differences,
        same_emission=baseline[2] == expanded[2], same_other_outputs=baseline[0] == expanded[0]
        and baseline[3:5] == expanded[3:5], disabled_top5_equal=baseline[5]==expanded[5])
