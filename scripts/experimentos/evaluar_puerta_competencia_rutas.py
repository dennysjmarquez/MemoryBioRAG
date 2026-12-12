"""Final synthetic competition gate. The CLI cannot open a sealed division."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import hashlib
import json
import os
from pathlib import Path
from random import Random
from statistics import median
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory.correction_routes import route_cues
from core.memory.scoring import _calcular_jaccard
from scripts.experimentos.evaluar_banco_desarrollo_rutas import Outcomes, emit, paired
from scripts.experimentos.preflight_confianza_rutas import CELLS, SCENARIOS, draw_mask

SEED = 217035
LIMIT = 1024
BANDS = ((480, 639), (640, 799), (800, 960))
CUTS = (-1, -.5, -.2, -.1, 0, .1, .2, .5, 1)
SIGNS = ('positive', 'negative')
REQUIRED = ('neutro', 'adverso')
DETAILS = (
    'La revisión quedó asentada en el registro del turno y se comunicó al equipo responsable.',
    'El informe separa los hechos observados de las acciones que todavía requieren verificación.',
    'Durante el siguiente turno se contrastarán las anotaciones con el inventario de la instalación.',
    'La pieza de recambio se mantiene identificada hasta que termine la comprobación de funcionamiento.',
    'La visita posterior comprobará que los accesos permanezcan libres y que los avisos estén visibles.',
    'Si el estado vuelve a cambiar, se documentará la hora junto con las condiciones de la inspección.',
    'Antes del cierre se revisarán los registros de operación para distinguir incidencias simultáneas.',
    'La persona que coordina el relevo conserva las referencias necesarias para continuar la tarea.',
    'El material de la intervención se conserva separado del que corresponde al equipo contiguo.',
    'La hoja de seguimiento especifica quién debe revisar cada observación antes de archivar el caso.',
    'El cierre administrativo no sustituye la comprobación presencial de los elementos anotados.',
)


def masks(length, scenario, family, *, stream=Random):
    return tuple(draw_mask(stream(f'{SEED}:{family}:{sign}'), length, rate)
                 for sign, rate in zip(SIGNS, SCENARIOS[scenario]))


def similarity(left, right):
    return _calcular_jaccard(None, left[:LIMIT], right[:LIMIT])


def margin(query, original, failed):
    return None if not original or not failed else similarity(query, original) - similarity(query, failed)


def veto(delta):
    return delta is not None and delta > 0


def note(facts, rng, band):
    lo, hi = BANDS[band]
    text = facts
    details = rng.sample(DETAILS, len(DETAILS))
    while len(text) < lo:
        sentence = next((s for s in details if len(text) + 1 + len(s) <= hi), None)
        if sentence is None:
            raise ValueError('cannot fill planned length band with complete sentences')
        text += ' ' + sentence
        details.remove(sentence)
    return text


def generate_development():
    for cell, (length, scenario, competition) in enumerate(CELLS):
        for replica in range(30):
            family = f'{cell}:{replica}'
            rng = Random(f'{SEED}:{family}:notes')
            codes = [f'e{rng.getrandbits(24):06x}' for _ in range(16)]
            topic = codes[0]
            form = codes[1:1+length]
            mask = masks(length, scenario, family)
            failed = ' '.join(form)
            positive = ' '.join(['calibración', codes[8], *(t for t, use in zip(form, mask[0]) if use)])
            negative = ' '.join(['inspección', codes[9], *(t for t, use in zip(form, mask[1]) if use)])
            labels = [f'cp_{cell}_{replica}_{i}' for i in range(5)]
            # These factual templates do not copy either query or insert route cues
            # in competing texts. The dominant fact alternates between signs.
            band = replica % 3
            positive_leads = competition == 'dominante' and replica % 2 == 0
            negative_leads = competition == 'dominante' and replica % 2 == 1
            facts = [
                f'Durante el control de {topic} se anotó el ajuste del regulador {codes[10]}. El trabajo se hizo después del relevo y el registro conserva la secuencia de comprobaciones.',
                f'La inspección del soporte {codes[9]} en el conjunto {topic} encontró una holgura que obliga a revisar el montaje antes del cierre.',
                f'El conjunto {topic} requiere una medición de calibración identificada como {codes[8]}. Se documentó la posición de la escala antes de solicitar la revisión.',
                f'En el equipo {topic} se preparó un registro de calibración de {codes[11] if positive_leads else codes[8]} para comparar las lecturas del turno.',
                f'El equipo {topic} tiene una inspección vinculada al soporte {codes[12] if negative_leads else codes[9]}. La observación se conserva en la hoja de mantenimiento.',
            ]
            documents = [(node, note(text, rng, band)) for node, text in zip(labels, facts)]
            yield dict(cell=(length, scenario, competition), target=labels[0], neighbor=labels[1],
                       topic=topic, failed=failed, success=f'ajuste regulador {codes[10]}',
                       positive=positive, negative=negative, documents=documents, band=band)


def stats(numbers):
    return dict(n=len(numbers), min=min(numbers) if numbers else None,
                median=median(numbers) if numbers else None, max=max(numbers) if numbers else None)


def distribution(values):
    observed = [v for v in values if v is not None]
    bins = Counter()
    for v in observed:
        if not v:
            bins['zero'] += 1
        else:
            for left, right in zip(CUTS, CUTS[1:]):
                if left <= v < right or v == right == 1:
                    bins[f'{left}:{right}'] += 1
                    break
    return dict(stats(observed), negative=sum(v < 0 for v in observed), zero=bins['zero'],
                positive=sum(veto(v) for v in observed), unavailable=len(values)-len(observed), bins=dict(bins))


def preflight(path):
    from scripts.experimentos.medir_injerto_lexico import store

    cases = list(generate_development())
    if Counter(c['cell'] for c in cases) != dict.fromkeys(CELLS, 30):
        raise ValueError('development grid mismatch')
    lengths, first_lengths, excluded = defaultdict(list), defaultdict(list), Counter()
    rows, bad_lengths = [], 0
    with store(path) as memory:
        for case in cases:
            _, scenario, _ = case['cell']
            band = case['band']
            lo, hi = BANDS[band]
            docs = dict(case['documents'])
            length = len(case['failed'])
            for node, text in docs.items():
                label = 'original' if node == case['target'] else 'vecino'
                lengths[scenario, band, label].append((len(text), min(len(text), LIMIT), length, len(text)/length))
                bad_lengths += not (lo <= len(text) <= hi and len(text) >= 6 * length)
            with memory.conn:
                memory.conn.execute('DELETE FROM largo_plazo')
                memory.conn.executemany('INSERT INTO largo_plazo(concepto,contenido,creado_en) VALUES (?,?,?)',
                                        [(key, val, 1735689600) for key, val in docs.items()])

            def base(key):
                return memory.buscar_por_frase(case[key], limite=20, usar_inferencia=False,
                                               ignore_peso_sinaptico=True)[0]

            first, success, pos, neg, context = [base(k) for k in ('failed', 'success', *SIGNS, 'topic')]
            ids = lambda page: [r[0] for r in page[:5]]
            reasons = []
            if case['target'] in ids(first): reasons.append('primera_ya_encuentra')
            if case['target'] not in ids(success): reasons.append('segunda_no_encuentra')
            if case['target'] in ids(pos): reasons.append('reservada_ya_encuentra')
            if case['neighbor'] not in ids(neg) or case['neighbor'] not in {r[0] for r in context}:
                reasons.append('negativo_no_verificable')
            if reasons:
                excluded.update(reasons)
                continue
            rows.append((case, (pos[:5], neg[:5])))
            for sign, page in zip(SIGNS, (pos, neg)):
                if page and page[0][0] in docs:
                    n = len(docs[page[0][0]])
                    first_lengths[scenario, band, sign].append((n, min(n, LIMIT), length, n/length))
    def summarize(groups):
        return {str(k): {label: stats([row[i] for row in rows]) for i, label in enumerate(
                ('complete', 'truncated', 'failed_form', 'ratio'))} for k, rows in sorted(groups.items())}
    return rows, dict(generated=len(cases), eligible=len(rows), excluded=len(cases)-len(rows),
                      reasons=excluded, bad_lengths=bad_lengths, corpus_lengths=summarize(lengths),
                      first_result_lengths=summarize(first_lengths))


def inspect_opportunities(rows):
    margins, prepared = defaultdict(list), []
    for case, pages in rows:
        scenario = case['cell'][1]
        docs = dict(case['documents'])
        states = []
        for sign, page in zip(SIGNS, pages):
            proposed = emit(case, case[sign], [row[0] for row in page], 'actual')
            delta = margin(case[sign], docs.get(page[0][0]) if page else None, case['failed']) if proposed else None
            if proposed:
                margins[scenario, sign].append(delta)
            states.append((tuple(proposed), delta))
        prepared.append((case, states))
    by_sign, separation = {}, {}
    for scenario in SCENARIOS:
        pos, neg = [distribution(margins[scenario, sign]) for sign in SIGNS]
        by_sign[scenario] = dict(zip(SIGNS, (pos, neg)))
        overlap = (sum(min(pos['bins'].get(k, 0)/pos['n'], neg['bins'].get(k, 0)/neg['n'])
                       for k in pos['bins'].keys() | neg['bins'].keys()) if pos['n'] and neg['n'] else None)
        separation[scenario] = dict(histogram_overlap=overlap,
            range_overlap=(max(pos['min'], neg['min']) <= min(pos['max'], neg['max']) if overlap is not None else None),
            perfect_at_gate=(not pos['positive'] and neg['positive'] == neg['n'] if overlap is not None else None))
    opportunities = {s: by_sign[s]['negative']['positive'] for s in REQUIRED}
    return prepared, dict(margins=by_sign, separation=separation, opportunities=opportunities)


def score(prepared):
    groups = defaultdict(list)
    for case, states in prepared:
        record = {}
        for policy in ('actual', 'puerta'):
            pos, neg = [() if policy == 'puerta' and veto(delta) else nodes for nodes, delta in states]
            record[policy] = Outcomes(case['target'] in pos, any(n != case['neighbor'] for n in neg), len(pos)+len(neg))
        groups[case['cell'][1]].append(record)
    table = {s: {p: paired(rows, p) for p in ('actual', 'puerta')} for s, rows in groups.items()}
    passes = all(table[s]['puerta']['passes'] for s in REQUIRED)
    return dict(scenarios=table, passes_both=passes,
                status='candidate_de_desarrollo' if passes else 'no activable todavía')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('preflight', 'development'))
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--sha256')
    args = parser.parse_args()
    if args.report.exists():
        parser.error('refusing to overwrite or rerun a phase')
    os.environ.update(BIORAG_NO_LOG='1', BIORAG_NLTK_AUTO_DOWNLOAD='0')
    if args.phase == 'preflight':
        if args.artifact.exists(): parser.error('artifact already exists')
        with TemporaryDirectory(prefix='competencia-rutas-') as root, redirect_stdout(sys.stderr):
            rows, result = preflight(Path(root) / 'base.db')
        prepared, report = inspect_opportunities(rows)
        result.update(report, sealed_opened=False)
        stops = [s for s in REQUIRED if report['opportunities'][s] < 10]
        for s in REQUIRED:
            summary = report['margins'][s]
            if any(sum(summary[k][v] for v in ('negative', 'zero', 'positive', 'unavailable')) < 10 for k in SIGNS):
                stops.append(f'insufficient_actual:{s}')
        if result['bad_lengths']:
            stops.append('invalid_lengths')
        result.update(stops=stops, status='no concluyente' if stops else 'preflight_ok')
        if not stops:
            payload = json.dumps(prepared, sort_keys=True).encode()
            with args.artifact.open('xb') as out: out.write(payload)
            result['artifact_sha256'] = hashlib.sha256(payload).hexdigest()
    else:
        raw = args.artifact.read_bytes()
        if hashlib.sha256(raw).hexdigest() != args.sha256:
            parser.error('frozen artifact mismatch')
        with args.report.open('x') as out:
            json.dump(dict(score(json.loads(raw)), sealed_opened=False), out, default=str, indent=2, sort_keys=True)
        return
    with args.report.open('x') as out:
        json.dump(result, out, indent=2, sort_keys=True)


if __name__ == '__main__':
    main()
