from dataclasses import replace

import pytest

from core.memory.route_cue_provenance import UsedClue, VisibleResult, verify_intermediate


VISIBLE = VisibleResult('session', 'middle', 2, 'neighbor', 'Fue un bloque de protección.')
CLUE = UsedClue('middle', 'neighbor', 'Bloque de protección')


def verify(visible=VISIBLE, clue=CLUE):
    return verify_intermediate(visible, clue, session='session', miss_ordinal=1,
                               recovery_ordinal=3, confirmed_destination='target')


def test_verifies_outbound_excerpt():
    assert verify() == CLUE


@pytest.mark.parametrize('changes', [dict(session='other'), dict(ordinal=1), dict(ordinal=3),
    dict(result_id='hidden'), dict(text='Resumen truncado'), dict(search_ref='other')])
def test_fails_closed_on_unverified_visibility(changes):
    assert verify(replace(VISIBLE, **changes)) is None


def test_excludes_destination_and_partial_word():
    assert verify(replace(VISIBLE, result_id='target'), replace(CLUE, result_id='target')) is None
    assert verify(clue=replace(CLUE, excerpt='protecci')) is None


def test_outbound_frames_exclude_offers_and_are_evicted():
    from core.memory.route_cue_provenance import OutboundClues

    frames = OutboundClues()
    frames.capture('session', 'miss', {})
    frames.capture('session', 'middle', {
        'resultados': [{'concepto': 'neighbor', 'contenido': 'Bloque de protección'}],
        'aporte_ruta': [{'concepto': 'offer', 'contenido': 'Bloque de protección'}],
    })
    frames.capture('session', 'recovery', {})
    assert frames.verify('session', 'miss', 'recovery', 'target', CLUE) == CLUE
    assert frames.verify('other', 'miss', 'recovery', 'target', CLUE) is None
    assert frames.verify('session', 'miss', 'recovery', 'target', replace(CLUE, result_id='offer')) is None
    frames.retain({'miss', 'recovery'})
    assert frames.verify('session', 'miss', 'recovery', 'target', CLUE) is None
