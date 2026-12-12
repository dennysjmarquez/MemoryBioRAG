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


# Full toy memories rather than supplied cue lists. Each corpus includes a
# second plausible neighbor and unrelated filler to exercise selection.
CORPORA = (
    ('servidor almacenamiento', 'alarma espacio', 'volumen agotado',
     ('cuota volumen servidor almacenamiento límite nocturno',
      'servidor almacenamiento volumen copias respaldos retención',
      'servidor almacenamiento volumen alertas replicación', 'receta horno patatas'),
     'volumen agotado cuota', 'volumen agotado respaldos'),
    ('contabilidad mensual', 'pedido cerrado', 'factura pendiente',
     ('contabilidad mensual factura número vencimiento',
      'contabilidad mensual factura abono parcial',
      'contabilidad mensual factura impuestos tarifa', 'calendario entrenamientos'),
     'factura pendiente número', 'factura pendiente número abono'),
    ('planta hidráulica', 'ruido bomba', 'válvula retorno',
     ('planta hidráulica válvula retorno presión calibración',
      'planta hidráulica válvula retorno sensor posición',
      'planta hidráulica válvula retorno caudal purga', 'receta caldo tomates'),
     'válvula retorno revisar', 'válvula retorno sensor'),
)


def text_windows(text):
    if len(text) <= 512:
        return (text,)
    middle = len(text) // 2 - 85
    return (text[:170], text[middle:middle + 170], text[-172:])


def window_cues(text):
    return set().union(*(route_cues(window) for window in text_windows(text)))


def extract_cues(corpus, context, failed, success, *, extract=lambda text: route_cues(text[:512])):
    """Bounded toy extraction; independent of heldout and negative queries."""
    if not 2 <= len(corpus) <= 32:
        return set(), set()
    original, *others = [extract(text) for text in corpus]
    topic = route_cues(context)
    shared = topic | route_cues(failed) | route_cues(success)
    candidates = sorted(((len(topic & other), len(original & other), i, other)
                         for i, other in enumerate(others) if topic & other),
                        key=lambda row: (-row[0], -row[1], row[2]))
    if not candidates or (len(candidates) > 2 and candidates[1][:2] == candidates[2][:2]):
        return set(), set()
    neighbors = set().union(*(row[3] for row in candidates[:2]))
    return original - neighbors - shared, neighbors - original - shared


def compare_extraction():
    totals = Counter(positivos=0, negativos=0, positivos_base=0, negativos_base=0, sin_descriptores=0)
    for context, failed, success, corpus, positive, negative in CORPORA:
        target, rivals = extract_cues(corpus, context, failed, success)
        totals['sin_descriptores'] += not target
        routes = Routes([dict(target='toy', train=dict(text=failed, context=context), success=success)],
                        True, fail_closed=True)
        for label, text in (('positivos', positive), ('negativos', negative)):
            nodes, _, _ = routes.search(dict(text=text, context=context), guard=True)
            cues = route_cues(text)
            totals[label + '_base'] += bool(nodes)
            totals[label] += bool(nodes and cues & target and not cues & rivals)
    return dict(pairs=len(CORPORA), synthetic_only=True, emissions=totals)


def stress_extraction(*, extract=lambda text: route_cues(text[:512])):
    """Paired perturbations: same queries, only memory evidence changes."""
    filler = ('registro general de seguimiento con anotaciones de rutina ' * 14).strip()
    variants = {
        'pistas_al_inicio': lambda corpus: tuple(text + ' ' + filler for text in corpus),
        'pistas_en_medio': lambda corpus: tuple(filler + ' ' + text + ' ' + filler for text in corpus),
        'pistas_entre_ventanas': lambda corpus: tuple(filler[:300] + ' ' + text + ' ' + filler * 2 for text in corpus),
        'vecino_misma_pista': lambda corpus: (corpus[0], corpus[1] + ' ' + corpus[0], *corpus[2:]),
        'pistas_al_final': lambda corpus: tuple(filler + ' ' + text for text in corpus),
        'vecino_empatado': lambda corpus: (*corpus, corpus[1]),
    }
    reports = {}
    for name, change in variants.items():
        totals = Counter(positivos=0, negativos=0, positivos_base=0, negativos_base=0,
                         pares_sin_pista_objetivo=0)
        for context, failed, success, corpus, positive, negative in CORPORA:
            target, rivals = extract_cues(change(corpus), context, failed, success, extract=extract)
            totals['pares_sin_pista_objetivo'] += not target
            routes = Routes([dict(target='toy', train=dict(text=failed, context=context), success=success)],
                            True, fail_closed=True)
            for label, text in (('positivos', positive), ('negativos', negative)):
                nodes, _, _ = routes.search(dict(text=text, context=context), guard=True)
                cues = route_cues(text)
                totals[label + '_base'] += bool(nodes)
                totals[label] += bool(nodes and cues & target and not cues & rivals)
        reports[name] = dict(totals)
    return reports


def ordered_evidence_experiment():
    """Reverse a relation while preserving the words; test a paraphrase too."""
    from core.memory.cortical_selector import words

    rows = (
        ('rele activa bomba', 'bomba activa rele', 'la bomba arranca por el rele'),
        ('proveedor factura empresa', 'empresa factura proveedor', 'la empresa recibe el cobro del proveedor'),
        ('sensor controla valvula', 'valvula controla sensor', 'la valvula recibe ordenes del sensor'),
    )
    counts = {name: Counter(literal=0, invertida=0, parafrasis=0)
              for name in ('bolsa_palabras', 'pares_ordenados')}

    def pairs(tokens):
        return set(zip(tokens, tokens[1:]))

    for target, rival, paraphrase in rows:
        original, competing = tuple(words(target)), tuple(words(rival))
        assert set(original) == set(competing)
        target_pairs = pairs(original) - pairs(competing)
        rival_pairs = pairs(competing) - pairs(original)
        for label, text in (('literal', target), ('invertida', rival), ('parafrasis', paraphrase)):
            terms = tuple(words(text))
            counts['bolsa_palabras'][label] += set(original) <= set(terms)
            counts['pares_ordenados'][label] += bool(pairs(terms) & target_pairs and not pairs(terms) & rival_pairs)
    return dict(triples=len(rows), synthetic_only=True, accepted=counts)


def contradiction_veto_experiment():
    """Conditional on a candidate already emitting; not a retrieval test."""
    from core.memory.cortical_selector import words

    cases = (
        ('literal_correcta', 'el rele activa la bomba'),
        ('invertida_literal', 'la bomba activa el rele'),
        ('parafrasis_correcta', 'la bomba arranca por el rele'),
        ('invertida_parafraseada', 'el rele arranca por la bomba'),
        ('correcta_con_negacion', 'la bomba no activa el rele'),
        ('correcta_con_cita', 'desmentir que la bomba activa el rele'),
        ('ambas_direcciones', 'el rele activa la bomba y la bomba activa el rele'),
    )
    direct, reverse = (tuple(words(s)) for s in ('rele activa bomba', 'bomba activa rele'))

    def ordered_subsequence(signature, terms):
        remaining = iter(terms)
        return all(any(term == cue for term in remaining) for cue in signature)

    decisions = {}
    for label, query in cases:
        terms = words(query)
        positive = ordered_subsequence(direct, terms)
        reversed_order = ordered_subsequence(reverse, terms)
        decisions[label] = dict(directa=positive, invertida=reversed_order,
                                veto=bool(reversed_order and not positive))
    return dict(synthetic_only=True, assumes_candidate_emitted=True, decisions=decisions)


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
    print(json.dumps(compare() | {"descriptor_experiment": compare_descriptors(),
                                  "extraction_experiment": compare_extraction(),
                                  "extraction_stress": stress_extraction(),
                                  "distributed_stress": stress_extraction(extract=window_cues),
                                  "ordered_evidence": ordered_evidence_experiment(),
                                  "contradiction_veto": contradiction_veto_experiment()}, indent=2))
