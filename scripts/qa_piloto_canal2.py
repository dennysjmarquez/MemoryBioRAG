"""Exercise the pilot over MCP; score only after collecting all traces."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unicodedata
from unittest.mock import patch

from evaluar_qa_intuicion_asociaciones_e1 import MCPProcess, build_fixture, copy_sqlite
from validar_corpus_pistas_c2 import validar

FIX = Path(__file__).parent / 'fixtures' / 'canal2_piloto'


FUNCIONALES_EN = frozenset('the and for are was has had not but can did how who why may any all out too you its our yet nor per'.split())


def rasgos(text, *, breves=False):
    normalized = ''.join(c for c in unicodedata.normalize('NFKD', text.casefold())
                         if not unicodedata.combining(c))
    return {w[:5] for w in re.findall(r'\w+', normalized)
            if len(w) >= 4 or (breves and len(w) == 3 and w not in FUNCIONALES_EN)}


def expandir_wordnet(text, *, breves=False):
    from nltk.corpus import wordnet
    expanded = set()
    for word in set(re.findall(r'[a-z]{4,}', text.casefold())):
        for sense in wordnet.synsets(word)[:3]:
            for lemma in sense.lemmas():
                for related in (lemma, *lemma.derivationally_related_forms()):
                    expanded.update(rasgos(related.name().replace('_', ' '), breves=breves))
    return expanded


async def recorrer(mcp, row, *, elegir=False, wordnet=False, breves=False):
    _, response = await mcp.call('recordar', dict(query=row['query'], sustantivos_clave=row['sustantivos_clave'],
                                                 limite=1, contexto_vigencia=None, context_window=0, asociados=True, completo=True))
    first = response.get('resultados', [])
    seen = set()
    attempts = [first]
    queries = []
    visible = []
    for root in first:
        neighbors = root.get('asociaciones_enriquecidas', [])
        visible.extend(n['concepto'] for n in neighbors)
        if elegir:
            use_short = breves and row['idioma'] == 'en'
            gap = rasgos(row['query'], breves=use_short) - rasgos(root.get('contenido', ''), breves=use_short)
            def valor(n):
                summary = n.get('resumen', '')
                direct = gap & rasgos(summary, breves=use_short)
                indirect = gap & expandir_wordnet(summary, breves=use_short) if wordnet and row['idioma'] == 'en' else set()
                return 2 * len(direct) + len(indirect - direct)
            neighbors = sorted(neighbors, key=lambda n: -valor(n))
        for n in neighbors:
            if len(queries) == 2:
                break
            summary = n.get('resumen', '')
            match = re.search(r'(?:\b(?:registro|inventario|catálogo)\s+(\w+)\.?$|\bunder\s+(\w+))', summary, re.I)
            clue = next(v for v in match.groups() if v) if match else n['concepto']
            if clue in seen:
                continue
            seen.add(clue)
            queries.append(clue)
            _, out = await mcp.call('recordar', dict(query=clue, sustantivos_clave=clue, limite=3,
                                                     completo=True, asociados=False, context_window=0))
            attempts.append(out.get('resultados', []))
    return attempts, queries, visible


def evaluar(trace, label):
    attempts, queries, visible = trace
    def matches(hits):
        return any(hit['concepto'] == ev['fuente'] and ev['fragmento'] in hit.get('contenido', '')
                   for hit in hits for ev in label['evidencia'])
    recovered = any(map(matches, attempts))
    visible_gold = sorted(set(visible) & set(label['pistas']))
    return dict(en_llamada_inicial=matches(attempts[0]), evidencia_recuperada=recovered,
                pistas_gold_visibles=visible_gold,
                oportunidad_selector=bool(visible_gold and not recovered and not label['abstencion']),
                abstencion_no_evaluada=label['abstencion'], llamadas=len(attempts), consultas_extra=queries, vecinos_visibles=visible,
                primarios=[r['concepto'] for r in attempts[0]])


async def main(fixture_dir=FIX, *, wordnet=False, breves=False):
    entries = json.loads((fixture_dir / 'entradas.json').read_text())
    sources = json.loads((fixture_dir / 'fuentes.json').read_text())
    traces = {}
    with tempfile.TemporaryDirectory(prefix='qa-c2-piloto-') as directory:
        temp = Path(directory)
        fixture = temp / 'fixture.db'
        nodes = [dict(concepto=k, contenido=v, sustantivos_clave=','.join(re.findall(r'\b\w{2,15}\b', v.lower())[:4]))
                 for k, v in sources['nodos'].items()]
        with patch.dict(os.environ, {'BIORAG_NEURONA_ASOCIATIVA':'0', 'BIORAG_CANAL2_MODO':'historico'}):
            await build_fixture(fixture, temp, [dict(episode_id=n['concepto'], ruta_2_saltos=None, aristas_gold=[], nodos=[n]) for n in nodes])
        with sqlite3.connect(fixture) as db:
            db.execute('DELETE FROM sinapsis')  # Replace only synthetic fixture edges.
            db.executemany('INSERT INTO sinapsis(origen,destino,tipo,peso) VALUES (?,?,?,?)', sources['aristas'])
        modes = ('historico', 'manual_estable', 'ancla_c3', 'selector') + (('selector_wordnet',) if wordnet else ()) + (('selector_wordnet_breves',) if breves else ())
        for mode in modes:
            with patch.dict(os.environ, {'BIORAG_CANAL2_MODO':'ancla_c3' if mode.startswith('selector') else mode}):
                copy = temp / (mode + '.db')
                copy_sqlite(fixture, copy)
                async with MCPProcess(copy, temp) as mcp:
                    traces[mode] = {row['id']: await recorrer(mcp, row, elegir=mode.startswith('selector'), wordnet=mode.startswith('selector_wordnet'), breves=mode == 'selector_wordnet_breves') for row in entries}
    if any(rows[r['id']][2] != traces['ancla_c3'][r['id']][2]
           for mode, rows in traces.items() if mode.startswith('selector') for r in entries):
        raise RuntimeError('C3 y selector no recibieron los mismos vecinos')
    gold = json.loads((fixture_dir / 'gold.json').read_text())
    validar(entries, gold)
    report = {mode: {label['id']: evaluar(rows[label['id']], label) for label in gold}
              for mode, rows in traces.items()}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIX)
    parser.add_argument('--wordnet', action='store_true', help='Brazo exploratorio en inglés; requiere el corpus local')
    parser.add_argument('--breves', action='store_true', help='Añade un brazo WordNet que conserva vocablos ingleses de tres letras')
    args = parser.parse_args()
    asyncio.run(main(args.fixture, wordnet=args.wordnet or args.breves, breves=args.breves))
