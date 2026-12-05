from scripts.qa_pista_adicional import reserve_followups


def node(key, summary):
    return dict(concepto=key, resumen=summary)


def test_overflow_does_not_mutate_top_and_uses_existing_budget():
    top = [node(str(i), 'revisión rutinaria') for i in range(5)]
    before = [n.copy() for n in top]
    overflow = [node('a', 'apertura válvula'), node('b', 'apertura')]
    assert reserve_followups('Apertura de la válvula', top, overflow,
                             lambda n: n['concepto']) == ['0', 'a']
    assert top == before


def test_abstains_on_ambiguous_or_unrelated_overflow():
    top = [node('base', 'registro anterior')]
    overflow = [node('a', 'válvula'), node('b', 'válvula'), node('c', 'ventana')]
    assert reserve_followups('válvula', top, overflow, lambda n: n['concepto']) == ['base']
    assert reserve_followups('interruptor', top, overflow, lambda n: n['concepto']) == ['base']


def test_first_call_evidence_requires_no_followup_and_last_slot_is_shared():
    top = [node('base', 'revisión rutinaria')]
    overflow = [node('local', 'apertura válvula')]
    resolve = lambda n: n['concepto']
    assert reserve_followups('apertura válvula', top, overflow, resolve, limit=0) == []
    assert reserve_followups('apertura válvula', top, overflow, resolve, limit=1) == ['local']
