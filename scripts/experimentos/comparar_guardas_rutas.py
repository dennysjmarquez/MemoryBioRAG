#!/usr/bin/env python3
"""Synthetic mechanism checks only; never reads a database or the v1 bank."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory.correction_routes import Routes, route_cues


# Positive and negative share topic; some negatives deliberately share the
# correction's wording. The third pair has indistinguishable lexical evidence.
PAIRS = (
    ('alarma espacio', 'volumen agotado', 'servidor nocturno almacenamiento',
     'volumen agotado otra vez', 'volumen agotado borrar respaldos'),
    ('cierre pedido', 'factura pendiente', 'contabilidad comercio mensual',
     'factura pendiente consultar', 'factura pagada rectificar'),
    ('ruido bomba', 'válvula retorno', 'planta hidráulica inspección',
     'retorno revisar', 'retorno calibrar sensor'),
    ('pantalla oscura', 'brillo panel', 'portátil oficina mantenimiento',
     'brillo panel ajustar', 'pantalla oscura reparar cable'),
)


# Descriptors stand in for clues from the target and one nearby memory. They
# are supplied to the toy, not retrieved by a validated mechanism.
CONTRASTS = (
    ('servidor almacenamiento', 'espacio crítico', 'volumen agotado', 'cuota volumen', 'retención respaldos',
     'volumen agotado cuota', 'volumen agotado respaldos'),
    ('contabilidad mensual', 'pedido cerrado', 'factura pendiente', 'número factura', 'abono factura',
     'factura pendiente número', 'factura pendiente abono'),
    ('planta hidráulica', 'ruido bomba', 'válvula retorno', 'presión retorno', 'sensor retorno',
     'válvula retorno revisar', 'válvula retorno calibrar'),
    ('portátil mantenimiento', 'pantalla oscura', 'brillo panel', 'brillo regulador', 'cable panel',
     'brillo panel regulador', 'brillo panel regulador cable'),
)


def compare_descriptors():
    totals = {name: Counter(positivos=0, negativos=0) for name in ('actual', 'descriptor_contrastivo')}
    for context, failed, success, target, neighbor, positive, negative in CONTRASTS:
        routes = Routes([dict(target='toy', train=dict(text=failed, context=context), success=success)],
                        True, fail_closed=True)
        shared = route_cues(context + ' ' + failed + ' ' + success)
        target_cues = route_cues(target) - route_cues(neighbor) - shared
        neighbor_cues = route_cues(neighbor) - route_cues(target) - shared
        for label, text in (('positivos', positive), ('negativos', negative)):
            nodes, _, _ = routes.search(dict(text=text, context=context), guard=True)
            cues = route_cues(text)
            totals['actual'][label] += bool(nodes)
            totals['descriptor_contrastivo'][label] += bool(
                nodes and cues & target_cues and not cues & neighbor_cues)
    return dict(pairs=len(CONTRASTS), supplied_descriptors=True, emissions=totals)


def compare():
    policies = {
        'actual': lambda evidence: bool(evidence),
        'dos_pistas_consulta': lambda evidence: any(len(e['query_words']) >= 2 for e in evidence),
        'dos_en_formulacion_exitosa': lambda evidence: any(
            e['source'] == 'confirmed_success' and len(e['query_words']) >= 2 for e in evidence),
    }
    totals = {name: Counter(positivos=0, negativos=0) for name in policies}
    for failed, success, context, positive, negative in PAIRS:
        routes = Routes([dict(target='toy', train=dict(text=failed, context=context), success=success)],
                        True, fail_closed=True)
        for label, text in (('positivos', positive), ('negativos', negative)):
            _, _, evidence = routes.search(dict(text=text, context=context), guard=True)
            for name, rule in policies.items():
                totals[name][label] += rule(evidence.get('toy', []))
    return dict(synthetic_only=True, pairs=len(PAIRS), emissions=totals)


if __name__ == '__main__':
    print(json.dumps(compare() | {"descriptor_experiment": compare_descriptors()}, indent=2))
