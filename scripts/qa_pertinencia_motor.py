"""Shadow-only corroboration using the engine, not user text or gold labels."""
import math


def corroborate(candidate, rows):
    """Only the served leader of the unguided original query can corroborate.

    The engine's existing certainty tier is a retrieval signal, not proof of
    entailment. Missing, inconsistent or non-finite signals fail closed.
    """
    if not candidate or not rows or rows[0].get('concepto') != candidate:
        return False, 'sin_acuerdo_de_identidad'
    first = rows[0]
    score = first.get('score_hibrido_base', first.get('score_hibrido'))
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        return False, 'score_invalido'
    if first.get('nivel_certeza') != 'evidencia_directa':
        return False, 'certeza_insuficiente'
    return True, 'acuerdo_motor'
