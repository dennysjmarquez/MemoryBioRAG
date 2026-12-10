#!/usr/bin/env python3
"""Aggregate audit of the wired MCP path against a frozen, isolated SQLite backup."""
import argparse
from collections import Counter
from contextlib import closing, redirect_stdout
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.local_routes_cli import SCOPE
from core.memory.cortical_cache import CorticalCache, install_clock
from core.memory.correction_routes import CorrectionStore, route_cues
from core.memory.latent_routes import LatentRoutes
from scripts.experimentos.medir_injerto_lexico import backup
from scripts.experimentos.medir_rutas_correccion import validate_cases


class Tools:
    def __init__(self):
        self.calls = {}

    def tool(self, *, name, **kwargs):
        def register(fn):
            self.calls[name] = fn
            return fn
        return register


def payload(raw):
    # MCP can prepend warnings before the JSON object.
    return json.loads(raw[raw.index('{"total"'):])


def clues(text):
    from core.identidad_unicode import normalizar_identidad
    return sorted(w for w in route_cues(normalizar_identidad(text)) if 3 <= len(w) <= 15)[:10]


def prepare(source, path):
    backup(source, path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        CorrectionStore(conn).install()
        conn.execute('DELETE FROM correction_routes_v1')
        conn.execute('DELETE FROM correction_routes_clock_v1')
        install_clock(conn)
        return conn.execute('SELECT count(*) FROM correction_routes_v1').fetchone()[0]


def cortical(source, root, cases, collide):
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server import search

    tag = 'collision' if collide else 'original'
    path = root / f'{tag}.db'
    counts = Counter(dict.fromkeys(('positive_queries', 'base_misses', 'rescues', 'negative_queries',
        'negative_target_false_positives', 'negative_queries_with_any_suggestion', 'base_changes',
        'confirmed_suggestions', 'injected_suggestions', 'hard_negative_suggestions', 'evaluated',
        'index_stale', 'skipped_no_valid_nouns'), 0))
    counts['initial_routes'] = prepare(source, path)
    injected = set()
    with closing(sqlite3.connect(path)) as conn:
        if collide:
            with conn:
                for n in range(32):
                    case = cases[n % len(cases)]
                    name = f'audit_cortical_collision_{n:02}'
                    injected.add(name)
                    phrase = case.get('success') or case['heldout']['text']
                    conn.execute('''INSERT INTO largo_plazo(concepto,contenido,sinonimos,estado)
                                  VALUES (?,?,?,'activo')''', (name, phrase, phrase))
        cache = CorticalCache()
        if not cache.refresh(conn):
            raise RuntimeError('Could not prepare the cortical index on the isolated copy')
    trial = root / f'{tag}-trial.db'
    # Keep the cache bound to the same inode. Restore each trial into that inode
    # so base mutations from one call do not affect its paired comparison.
    backup(path, trial)

    def call(q, on):
        with closing(sqlite3.connect(trial)) as src, closing(sqlite3.connect(path)) as dst:
            src.backup(dst)
        context = q.get('context') or ''
        nouns = clues(context) or clues(q['text'])
        if not nouns:
            return None
        with patch.object(search, '_get_cerebro', lambda: SQLiteMemoryBioRAG(str(path))):
            return payload(search._recordar_impl(query=q['text'], sustantivos_clave=','.join(nouns),
                           contexto_ruta=context or None, limite=5, asociados=False, local_stdio=True,
                           usar_correcciones=on, cortical_cache=cache))

    maxima = dict(probes=0, posting_reads=0, inspected=0)
    for case in cases:
        for positive, q in [(True, case['heldout']), *[(False, n) for n in case['negatives']]]:
            off, on = call(q, False), call(q, True)
            if not off or not on:
                counts['skipped_no_valid_nouns'] += 1
                continue
            counts['base_changes'] += off['resultados'] != on['resultados']
            base = {row['concepto'] for row in off['resultados']}
            nodes = {row['concepto'] for row in on['sugerencias_corticales']}
            work = on['trazabilidad']['cortical']
            counts['evaluated'] += work['estado'] == 'evaluado'
            counts['index_stale'] += work['estado'] == 'indice_desactualizado'
            counts['evidence_vetoes'] += work.get('veto_evidencia', 0)
            counts['copies_excluded_from_index'] = max(counts.get('copies_excluded_from_index', 0), work.get('copias_excluidas_indice', 0))
            for key in maxima:
                maxima[key] = max(maxima[key], work.get(key, 0))
            counts['confirmed_suggestions'] += len(on['sugerencias_confirmadas'])
            counts['injected_suggestions'] += len(nodes & injected)
            counts['hard_negative_suggestions'] += len(nodes & set(case.get('hard_negatives', ())))
            if positive:
                counts['positive_queries'] += 1
                counts['base_misses'] += case['target'] not in base
                counts['rescues'] += case['target'] not in base and case['target'] in nodes
            else:
                counts['negative_queries'] += 1
                counts['negative_target_false_positives'] += case['target'] in nodes
                counts['negative_queries_with_any_suggestion'] += bool(nodes)
    return dict(counts, max_work=maxima)


def latent(source, root, cases):
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server import consolidation, search, synapses

    controls = ('action', 'no_action', 'reformulation', 'revoked')
    counts = Counter(dict.fromkeys((f'{control}_{metric}' for control in controls for metric in (
        'attempted', 'admitted', 'not_admitted', 'action_observed', 'promoted',
        'skipped_no_topic', 'skipped_no_partner')), 0))
    counts.update(revocations_applied=0, active_after_revocation=0)
    for i, case in enumerate(cases):
        if case['split'] != 'taught':
            continue
        for control in controls:
            path = root / f'latent-{i}-{control}.db'
            prepare(source, path)
            target = case['target']
            topic = clues(case['train'].get('context') or '')
            if not topic:
                counts[f'{control}_skipped_no_topic'] += 1
                continue
            ledger = LatentRoutes()
            tools = Tools()
            search.register(tools, local_stdio=True, latent_routes=ledger)
            synapses.register(tools, latent_routes=ledger)
            consolidation.register(tools, cortical_cache=CorticalCache(), latent_routes=ledger)
            factory = lambda: SQLiteMemoryBioRAG(str(path))
            agent = os.environ['AGENT_NAME']
            with patch.object(search, '_get_cerebro', factory), patch.object(synapses, '_get_cerebro', factory), \
                    patch.object(consolidation, '_get_cerebro', factory), patch.object(consolidation, '_ULTIMO_SUENO_TS', 0):
                def remember(text):
                    return payload(tools.calls['recordar'](query=text, sustantivos_clave=','.join(topic), limite=5,
                                                           asociados=False))

                counts[f'{control}_attempted'] += 1
                remember(case['train']['text'])
                remember(case['success'])
                episode = ledger.pending.get(agent)
                if not episode or target not in episode.candidates:
                    counts[f'{control}_not_admitted'] += 1
                    continue
                counts[f'{control}_admitted'] += 1
                with closing(sqlite3.connect(path)) as conn, conn:
                    partner = conn.execute('''SELECT concepto FROM largo_plazo WHERE estado='activo' AND concepto<>?
                        AND concepto NOT IN (SELECT destino FROM sinapsis WHERE origen=?)
                        AND concepto NOT IN (SELECT value FROM json_each(?)) ORDER BY concepto LIMIT 1''',
                                           (target, target, json.dumps(list(episode.candidates)))).fetchone()
                    if control == 'revoked':
                        store = CorrectionStore(conn)
                        store.confirm(confirmation='audit-revoked', scope=SCOPE, target=target,
                                      failed=episode.failed, successful=episode.successful, context=episode.context)
                        store.revoke(confirmation='audit-revoked', scope=SCOPE)
                if control != 'no_action':
                    if not partner:
                        counts[f'{control}_skipped_no_partner'] += 1
                        continue
                    tools.calls['vincular'](target, partner[0])
                    counts[f'{control}_action_observed'] += episode.acted
                if control == 'reformulation':
                    remember(case['heldout']['text'])
                tools.calls['sueno']()
                with closing(sqlite3.connect(path)) as conn, conn:
                    promoted = conn.execute("SELECT confirmation FROM correction_routes_v1 WHERE confirmation LIKE 'latente-%' AND revoked=0").fetchall()
                    counts[f'{control}_promoted'] += len(promoted)
                    if control == 'action' and promoted:
                        store = CorrectionStore(conn)
                        counts['revocations_applied'] += sum(store.revoke(scope=SCOPE, confirmation=key) for key, in promoted)
                        counts['active_after_revocation'] += conn.execute('SELECT count(*) FROM correction_routes_v1 WHERE revoked=0').fetchone()[0]
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--cases', type=Path, required=True)
    args = parser.parse_args()
    from core.database_access import require_isolated_backup
    from core.paths import resolve_db_path
    source = require_isolated_backup(args.db, resolve_db_path())
    cases = json.loads(args.cases.read_text())
    validate_cases(cases)
    provenance = dict(commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                      worktree_dirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT)),
                      one_frozen_source=True)
    with TemporaryDirectory(prefix='cortical-mcp-audit-') as directory, redirect_stdout(sys.stderr), \
            patch.dict(os.environ, {'AGENT_NAME': 'audit-local', 'BIORAG_RUTAS_CORRECCION': '1'}):
        root = Path(directory)
        frozen = root / 'frozen.db'
        backup(source, frozen)
        print('Auditoría: cortical original', file=sys.stderr, flush=True)
        original = cortical(frozen, root, cases, False)
        print('Auditoría: cortical con señuelos', file=sys.stderr, flush=True)
        collision = cortical(frozen, root, cases, True)
        print('Auditoría: episodios latentes y controles', file=sys.stderr, flush=True)
        routes = latent(frozen, root, cases)
    print(json.dumps(dict(provenance=provenance, cortical=dict(original=original, collision=collision),
                          latent=routes), indent=2))


if __name__ == '__main__':
    main()
