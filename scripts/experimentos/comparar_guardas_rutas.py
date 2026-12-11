#!/usr/bin/env python3
"""Synthetic mechanism checks only; never reads a database or the v1 bank."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory.correction_routes import Routes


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
    print(json.dumps(compare(), indent=2))
