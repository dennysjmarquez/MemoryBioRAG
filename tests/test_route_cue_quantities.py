from core.memory.route_cue_quantities import exact_duration_links


def test_exact_duration_can_survive_rewording():
    assert exact_duration_links('Lo que duró 14 días', 'Lo que duró dos semanas') == [
        ('14 días', 'dos semanas', 14)]


def test_near_different_and_variable_durations_are_not_equivalent():
    for text in ('quince días', 'dos días', 'dos meses', '14, días'):
        assert not exact_duration_links(text, 'dos semanas')
