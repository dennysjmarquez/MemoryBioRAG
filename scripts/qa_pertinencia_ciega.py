"""Freeze labels separately; predict via MCP, then score without retuning."""
import argparse
import asyncio
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from qa_pertinencia import relevant_fragment
from qa_torneo_ampliado import draft
from qa_torneo_memoria import MCPProcess, REF, build_fixture, copy_sqlite


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def predict(path, *, engine=False):
    inputs = json.loads(path.read_text())
    results = {}
    with TemporaryDirectory(prefix='qa-pertinencia-ciega-') as folder:
        temp = Path(folder)
        base = temp / 'base.db'
        await build_fixture(base, temp, [dict(episode_id=d['id'], ruta_2_saltos=None,
            aristas_gold=[], nodos=[dict(concepto=d['id'], contenido=d['text'],
                sustantivos_clave=d['keywords'])]) for d in inputs['documents']])
        for i, case in enumerate(inputs['cases']):
            db = temp / f'caso-{i}.db'
            copy_sqlite(base, db)
            async with MCPProcess(db, temp) as mcp:
                async def search(query, keywords, limit, *, strict=False):
                    args = dict(query=query, sustantivos_clave=keywords, limite=limit, completo=True,
                                asociados=False, context_window=0, modo_estricto=strict)
                    _, reply = await mcp.call('recordar', args)
                    return reply['resultados']

                first = await search(case['query'], case['keywords'], 1)
                retrieved = [(0, case['query'], row) for row in first]
                steps = [dict(query=case['query'], nodes=[r['concepto'] for r in first])]
                if case['route'] == 'seguimiento':
                    # Only follow a unique reference in a retrieved index, never an expected ID.
                    refs = {m[1].casefold() for r in first if r['contenido'].startswith('Índice ')
                            for m in REF.finditer(r['contenido'])}
                    if len(refs) == 1:
                        term, = refs
                        rows = await search(term, term, 3)
                        retrieved.extend((1, term, row) for row in rows)
                        steps.append(dict(query=term, nodes=[r['concepto'] for r in rows]))
                baseline = draft(case, retrieved)
                if engine:
                    from qa_pertinencia_motor import corroborate

                    # One extra call only when a citation was proposed. Ask the
                    # original question, never the discovered title or gold.
                    evidence = await search(case['query'], case['keywords'], 3, strict=True) if baseline['cita'] else []
                    accepted, reason = corroborate(baseline['cita'], evidence)
                    verified = baseline if accepted else dict(
                        cita=None, fragmento=None, texto='No encontré evidencia suficiente.')
                    signals = [{k: row[k] for k in (
                        'concepto', 'score_hibrido', 'score_hibrido_base', 'nivel_certeza',
                        'confianza_calibrada', 'bonus_convergencia_multicampo') if k in row} for row in evidence]
                    results[case['id']] = dict(route=case['route'], steps=steps,
                        corroboracion=dict(llamadas=int(bool(baseline['cita'])), motivo=reason, senales=signals),
                        arms=dict(control=baseline, motor=verified))
                    continue
                follow = draft(case, retrieved, gate=relevant_fragment)
                # Diagnostic arm: also check a proposed primary citation against its document.
                full = follow.copy()
                if full['cita'] and not any(step and row['concepto'] == full['cita']
                                            for step, _, row in retrieved):
                    doc = next(row['contenido'] for step, _, row in retrieved
                               if not step and row['concepto'] == full['cita'])
                    quote = relevant_fragment(case['query'], doc)
                    if quote:
                        full.update(fragmento=quote, texto=f"Según {full['cita']}: «{quote}»")
                    else:
                        full = dict(cita=None, fragmento=None, texto='No encontré evidencia suficiente.')
                results[case['id']] = dict(route=case['route'], steps=steps,
                    arms=dict(control=baseline, seguimiento=follow, todas=full))
    return dict(inputs_sha256=digest(path), gate_sha256=digest(Path(__file__).with_name('qa_pertinencia.py')),
                cases=results)


def score(predictions, gold):
    if predictions['cases'].keys() != gold.keys():
        raise ValueError('La predicción y las etiquetas deben cubrir los mismos casos')
    totals = {}
    details = {}
    for cid, prediction in predictions['cases'].items():
        expected = gold[cid]
        details[cid] = {}
        for name, response in prediction['arms'].items():
            supported = bool(expected['source'] and response['cita'] == expected['source']
                             and expected['fragment'] in (response['fragmento'] or ''))
            abstained = response['cita'] is None
            false_support = not abstained and not supported
            details[cid][name] = dict(respaldo=supported, falso_respaldo=false_support, abstencion=abstained)
            totals.setdefault(name, Counter()).update(positivos=int(bool(expected['source'])), respaldo=int(supported),
                negativos=int(not expected['source']), falso_negativo_cita=int(false_support and not expected['source']),
                falso_total=int(false_support), abstencion=int(abstained))
    return dict(totales=totals, casos=details)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    infer = sub.add_parser('predict')
    infer.add_argument('inputs', type=Path)
    infer.add_argument('--motor', action='store_true')
    judge = sub.add_parser('score')
    judge.add_argument('predictions', type=Path)
    judge.add_argument('gold', type=Path)
    args = parser.parse_args()
    if args.command == 'predict':
        with patch.dict(os.environ, {'BIORAG_CANAL2_MODO': 'ancla_c3', 'BIORAG_NEURONA_ASOCIATIVA': '0'}):
            result = asyncio.run(predict(args.inputs, engine=args.motor))
    else:
        result = score(json.loads(args.predictions.read_text()), json.loads(args.gold.read_text()))
    print(json.dumps(result, indent=2, ensure_ascii=False))
