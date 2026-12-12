#!/usr/bin/env python3
"""Aggregate audit of the wired MCP path against a frozen, isolated SQLite backup."""
import argparse
from collections import Counter
from contextlib import closing, nullcontext, redirect_stdout
import time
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


def page_delta(left, right):
    a, b = left['resultados'], right['resultados']
    if a == b:
        return 'identica', ()
    ids_a = [row['concepto'] for row in a]
    ids_b = [row['concepto'] for row in b]
    if Counter(ids_a) != Counter(ids_b):
        return 'miembros_distintos', ()
    if ids_a != ids_b:
        return 'orden_distinto', ()
    fields = {key for x, y in zip(a, b) for key in x.keys() | y.keys()
              if key not in x or key not in y or x[key] != y[key]}
    return 'campos_distintos', tuple(sorted(fields))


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
    deltas, fields, repeat_deltas = Counter(), Counter(), Counter()
    for case in cases:
        for positive, q in [(True, case['heldout']), *[(False, n) for n in case['negatives']]]:
            off, on = call(q, False), call(q, True)
            if not off or not on:
                counts['skipped_no_valid_nouns'] += 1
                continue
            kind, changed_fields = page_delta(off, on)
            deltas[kind] += 1
            fields.update(changed_fields)
            if kind != 'identica':
                counts['base_changes'] += 1
                repeated_off = call(q, False)
                repeated_on = call(q, True)
                repeat_deltas['off_vs_off_' + page_delta(off, repeated_off)[0]] += 1
                repeat_deltas['on_vs_on_' + page_delta(on, repeated_on)[0]] += 1
                repeat_deltas['off_vs_on_' + page_delta(repeated_off, repeated_on)[0]] += 1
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
    return dict(counts, max_work=maxima, base_delta=dict(deltas),
                changed_fields=dict(fields), repeat_on_delta=dict(repeat_deltas))


def paired_routes(pair):
    """Private payloads in, aggregate booleans out. No target IDs in output."""
    before, active, revoked, target = pair
    def suggested(page):
        return any(row['concepto'] == target for row in page['sugerencias_confirmadas'])
    a, b, c = map(suggested, (before, active, revoked))
    exclusive = b and not a and all(row['concepto'] != target for row in before['resultados'])
    deltas = [page_delta(before, other)[0] for other in (active, revoked)]
    return dict(sin_rutas=a, activa=b, revocada=c, exclusiva=exclusive,
                revocacion_limpia=(not c if exclusive else None), base_intacta=all(d == 'identica' for d in deltas),
                cambios_base=deltas)


def stale_reference_controls(source, root, target, query, read):
    """One independent derivative for edit, delete and sleep."""
    out = {}
    for label, sql in (
        ('editada', "UPDATE largo_plazo SET contenido=contenido || ' [audit]' WHERE concepto=?"),
        ('borrada', 'DELETE FROM largo_plazo WHERE concepto=?'),
        ('dormida', "UPDATE largo_plazo SET estado='dormido' WHERE concepto=?"),
    ):
        copy = root / f'{label}.db'
        backup(source, copy)
        with closing(sqlite3.connect(copy)) as conn, conn:
            if conn.execute(sql, (target,)).rowcount != 1:
                out[label] = None
                continue
        out[label] = any(row['concepto'] == target for row in read(copy, query)['sugerencias_confirmadas'])
    return out


def diagnose_admission(source, root, cases):
    """Post-v1 teaching reads only; no linking, sleep, or heldout queries."""
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server import search

    counts = Counter(episodes=0, admitted=0, not_admitted=0)
    for i, case in enumerate(cases):
        counts['episodes'] += 1
        path = root / f'diagnostic-{i}.db'
        prepare(source, path)
        target = case['target']
        first, second = case['train']['text'], case['success']
        topic = clues(case['train'].get('context') or '')
        if not topic:
            counts['no_topic'] += 1
            counts['not_admitted'] += 1
            continue
        ledger = LatentRoutes()
        tools = Tools()
        search.register(tools, local_stdio=True, latent_routes=ledger)
        agent = os.environ['AGENT_NAME']
        with patch.object(search, '_get_cerebro', lambda: SQLiteMemoryBioRAG(str(path))):
            def remember(query):
                return payload(tools.calls['recordar'](query=query, sustantivos_clave=','.join(topic),
                                                       limite=5, asociados=False))
            before, after = remember(first), remember(second)
        episode = ledger.pending.get(agent)
        if episode and target in episode.candidates:
            counts['admitted'] += 1
            continue
        counts['not_admitted'] += 1
        for key, page, expected in [('first_page_has_target', before, True),
                                    ('second_page_missing_target', after, False)]:
            if 'resultados' not in page:
                counts['page_unavailable'] += 1
            elif any(row['concepto'] == target for row in page['resultados']) == expected:
                counts[key] += 1
        context = route_cues(','.join(topic))
        if not (context - route_cues(first) - route_cues(second)):
            counts['no_independent_context'] += 1
        with closing(sqlite3.connect(path)) as conn:
            if CorrectionStore(conn)._original(target) is None:
                counts['no_active_original'] += 1
    return dict(counts)


def latent(source, root, cases, *, negative_diagnostic=False):
    from core.memory_store import SQLiteMemoryBioRAG
    from core.mcp_server import consolidation, search, synapses

    controls = ('action',) if negative_diagnostic else ('action', 'no_action', 'reformulation', 'revoked')
    evidence_shapes = Counter()
    formulation_coverage = Counter()
    counts = Counter(dict.fromkeys((f'{control}_{metric}' for control in controls for metric in (
        'attempted', 'admitted', 'not_admitted', 'action_observed', 'promoted',
        'skipped_no_topic', 'skipped_no_partner', 'reached_sleep')), 0))
    counts.update(revocations_applied=0, active_after_revocation=0)
    transfer = Counter(dict.fromkeys(('tested', 'skipped_no_nouns', 'base_already_hit',
        'confirmed_on', 'confirmed_after_revocation', 'exclusive_on',
        'exclusive_and_revoked', 'base_changes'), 0))
    episodes = []
    discordance = Counter(dict.fromkeys(('activa_si_sin_si', 'activa_si_sin_no',
                                         'activa_no_sin_si', 'activa_no_sin_no', 'no_evaluable'), 0))
    for i, case in enumerate(cases):
        if case['split'] != 'taught':
            continue
        episode_result = dict(episodio=f'E{len(episodes)+1:02}', aprendida=False, sin_rutas=None, activa=None,
                              revocada=None, exclusiva=None, revocacion_limpia=None, base_intacta=None,
                              motivo='ruta_no_promovida')
        episodes.append(episode_result)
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
                counts[f'{control}_reached_sleep'] += 1
                with closing(sqlite3.connect(path)) as conn:
                    promoted = conn.execute("SELECT confirmation, target FROM correction_routes_v1 WHERE confirmation LIKE 'latente-%' AND revoked=0").fetchall()
                counts[f'{control}_promoted'] += len(promoted)
                counts['unexpected_target_promotions'] += sum(node != target for _, node in promoted)
                if control != 'action' or not promoted:
                    continue

                if negative_diagnostic:
                    with closing(sqlite3.connect(path)) as conn:
                        forms = {key: (failed, success) for key, failed, success in conn.execute(
                            "SELECT confirmation, failed, successful FROM correction_routes_v1 WHERE revoked=0")}
                    for j, probe in enumerate(case['negatives']):
                        transfer['negative_probes'] += 1
                        ctx = probe.get('context') or ''
                        keys = clues(ctx) or clues(probe['text'])
                        if not keys:
                            transfer['negative_probes_unavailable'] += 1
                            continue
                        copy = root / f'diagnostic-negative-{i}-{j}.db'
                        backup(path, copy)
                        with patch.object(search, '_get_cerebro', lambda: SQLiteMemoryBioRAG(str(copy))):
                            page = payload(search._recordar_impl(query=probe['text'], sustantivos_clave=','.join(keys),
                                contexto_ruta=ctx or None, limite=5, asociados=False, local_stdio=True))
                        for row in page['sugerencias_confirmadas']:
                            if row['concepto'] != target:
                                transfer['other_suggestions'] += 1
                                continue
                            transfer['target_suggestions'] += 1
                            for evidence in row['evidencia']:
                                qn = len(evidence['palabras_consulta'])
                                cn = len(evidence['palabras_contexto'])
                                evidence_shapes[f'{qn}_consulta_{cn}_contexto'] += 1
                                pair = forms.get(evidence['confirmacion'])
                                if pair is None:
                                    formulation_coverage['no_evaluable'] += 1
                                    continue
                                # Public evidence omits the source form. Report all compatible
                                # denominators without guessing which form produced this entry.
                                matched = set(evidence['palabras_consulta'])
                                query_cues = route_cues(probe['text'][:1024])
                                denominators = {len(cues) for text in pair if
                                                (cues := route_cues(text[:1024])) & query_cues == matched}
                                key = (f'{qn}/{next(iter(denominators))}' if len(denominators) == 1
                                       else 'no_evaluable')
                                formulation_coverage[key] += 1
                    continue

                # Both observations start from the same post-sleep DB. The live
                # rehearsal copy is not searched between backup and revocation.
                episode_result.update(aprendida=any(node == target for _, node in promoted), motivo='consulta_no_evaluable')
                q = case['heldout']
                context = q.get('context') or ''
                nouns = clues(context) or clues(q['text'])
                if nouns:
                    on_path = root / f'heldout-{i}-on.db'
                    backup(path, on_path)
                with closing(sqlite3.connect(path)) as conn, conn:
                    store = CorrectionStore(conn)
                    counts['revocations_applied'] += sum(store.revoke(scope=SCOPE, confirmation=key) for key, _ in promoted)
                    counts['active_after_revocation'] += conn.execute('SELECT count(*) FROM correction_routes_v1 WHERE revoked=0').fetchone()[0]
                if not nouns:
                    transfer['skipped_no_nouns'] += 1
                    continue
                revoked_path = root / f'heldout-{i}-revoked.db'
                backup(path, revoked_path)

                def heldout_copy(copy, probe):
                    ctx = probe.get('context') or ''
                    keys = clues(ctx) or clues(probe['text'])
                    if not keys:
                        return None
                    with patch.object(search, '_get_cerebro', lambda: SQLiteMemoryBioRAG(str(copy))):
                        return payload(search._recordar_impl(query=probe['text'], sustantivos_clave=','.join(keys),
                            contexto_ruta=ctx or None, limite=5, asociados=False, local_stdio=True))

                no_path = root / f'heldout-{i}-none.db'
                backup(on_path, no_path)
                with closing(sqlite3.connect(no_path)) as conn, conn:
                    conn.execute('DELETE FROM correction_routes_v1')
                    conn.execute('DELETE FROM correction_routes_clock_v1')
                # Execute the active arm from a separate derivative so that its
                # search side effects cannot enter negatives or stale controls.
                active_trial = root / f'heldout-{i}-on-trial.db'
                backup(on_path, active_trial)
                before, on, revoked = [heldout_copy(copy, q) for copy in (no_path, active_trial, revoked_path)]
                episode_result.update(paired_routes((before, on, revoked, target)), motivo=None)
                stale_root = root / f'stale-{i}'
                stale_root.mkdir()
                episode_result['referencias_obsoletas_sugeridas'] = stale_reference_controls(
                    on_path, stale_root, target, q, heldout_copy)
                episode_result['control_obsoleto_sensible'] = episode_result['activa']
                for j, negative in enumerate(case['negatives']):
                    neg_path = root / f'negative-{i}-{j}.db'
                    backup(on_path, neg_path)
                    negative_page = heldout_copy(neg_path, negative)
                    if negative_page is None:
                        transfer['negatives_not_evaluated'] += 1
                        continue
                    values = negative_page['sugerencias_confirmadas']
                    transfer['negatives_tested'] += 1
                    transfer['negatives_with_suggestions'] += bool(values)
                    transfer['negatives_target_suggested'] += any(row['concepto'] == target for row in values)
                target_in_base = any(row['concepto'] == target for row in on['resultados'])
                target_on = any(row['concepto'] == target for row in on['sugerencias_confirmadas'])
                target_revoked = any(row['concepto'] == target for row in revoked['sugerencias_confirmadas'])
                unchanged = episode_result['base_intacta']
                transfer['tested'] += 1
                transfer['base_already_hit'] += target_in_base
                transfer['confirmed_on'] += target_on
                transfer['confirmed_after_revocation'] += target_revoked
                transfer['exclusive_on'] += episode_result['exclusiva']
                transfer['exclusive_and_revoked'] += episode_result['exclusiva'] and not target_revoked and unchanged
                transfer['base_changes'] += not unchanged

    if negative_diagnostic:
        return dict(attempted=counts['action_attempted'], admitted=counts['action_admitted'],
                    promoted=counts['action_promoted'], probes=dict(transfer), evidence_shapes=dict(evidence_shapes),
                    formulation_coverage=dict(formulation_coverage))

    for row in episodes:
        if row['activa'] is None or row['sin_rutas'] is None:
            discordance['no_evaluable'] += 1
        else:
            state = lambda val: 'si' if val else 'no'
            discordance[f"activa_{state(row['activa'])}_sin_{state(row['sin_rutas'])}"] += 1
    return dict(counts, heldout_transfer=dict(transfer), episodes=episodes, paired_discordance=dict(discordance))


def route_verdict(routes):
    rows = routes['episodes']
    transfer = routes['heldout_transfer']
    controls = ('no_action', 'reformulation', 'revoked')
    stale = [value for row in rows for value in row.get('referencias_obsoletas_sugeridas', {}).values()]
    if any(value is True for value in stale):
        return 'no_concluyente', 'referencia_obsoleta_emitida'
    if (len(rows) != 8 or any(not routes.get(f'{control}_reached_sleep') for control in controls)
            or any(value is None for value in stale)
            or any(row['aprendida'] and row['activa'] is None for row in rows)
            or transfer.get('negatives_not_evaluated')):
        return 'no_concluyente', 'control_u_observacion_faltante'
    if (sum(row['aprendida'] for row in rows) < 4
            or sum(row['exclusiva'] is True for row in rows) < 3
            or any(row['exclusiva'] and not row['revocacion_limpia'] for row in rows)
            or transfer['base_changes'] or transfer.get('negatives_with_suggestions')
            or transfer['confirmed_after_revocation'] or routes['active_after_revocation']
            or routes.get('unexpected_target_promotions')
            or any(routes.get(f'{control}_promoted') for control in controls)):
        return 'fracaso', 'minimos_o_invariantes_incumplidos'
    if not any(row.get('control_obsoleto_sensible') for row in rows):
        return 'no_concluyente', 'control_obsoleto_sin_senal'
    return 'exito', None


def validate_fresh_cases(cases, exposed, *, min_taught=5):
    from core.memory.cortical_selector import words

    def queries(bank):
        for case in bank:
            yield case['heldout']['text']
            yield from (q['text'] for q in case['negatives'])
            if case['split'] == 'taught':
                yield case['train']['text']
                yield case['success']

    if sum(case['split'] == 'taught' for case in cases) < min_taught:
        raise ValueError('El banco nuevo requiere más de cuatro episodios de corrección')
    if {case['target'] for case in cases} & {case['target'] for case in exposed}:
        raise ValueError('El banco nuevo reutiliza objetivos expuestos')
    if {tuple(words(q)) for q in queries(cases)} & {tuple(words(q)) for q in queries(exposed)}:
        raise ValueError('El banco nuevo reutiliza consultas expuestas')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--routes-only', action='store_true', help='Measure only episodic routes')
    parser.add_argument('--exclude-exposed', type=Path, help='Reject reused targets and normalized queries from this bank')
    parser.add_argument('--freeze', type=Path, help='Write a private preflight manifest without replaying')
    parser.add_argument('--frozen-manifest', type=Path, help='Replay the exact inputs approved by preflight')
    parser.add_argument('--clock-utc', help='Fixed evaluation instant, ISO 8601 with UTC offset')
    diagnostics = parser.add_mutually_exclusive_group()
    diagnostics.add_argument('--diagnose-negative', action='store_true', help='Post-exam negative evidence counts only')
    diagnostics.add_argument('--diagnose-admission', action='store_true', help='Post-exam teaching reads only')
    args = parser.parse_args()
    diagnostic = args.diagnose_admission or args.diagnose_negative
    if diagnostic and not args.frozen_manifest:
        parser.error('El diagnóstico requiere --frozen-manifest')
    confirmatory = args.freeze or args.frozen_manifest
    if confirmatory and not (args.routes_only and args.exclude_exposed and args.clock_utc):
        parser.error('El examen requiere --routes-only, --exclude-exposed y --clock-utc')
    if args.freeze and args.frozen_manifest:
        parser.error('Preflight y replay se ejecutan por separado')
    from core.database_access import require_isolated_backup
    from core.paths import resolve_db_path
    source = require_isolated_backup(args.db, resolve_db_path())
    cases = json.loads(args.cases.read_text())
    try:
        validate_cases(cases)
        if args.exclude_exposed:
            exposed = json.loads(args.exclude_exposed.read_text())
            validate_cases(exposed)
            if not confirmatory:
                validate_fresh_cases(cases, exposed)
    except (ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    provenance = dict(commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                      worktree_dirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT)),
                      one_frozen_source=True, exposure_check=bool(args.exclude_exposed),
                      cases_by_split=dict(Counter(case['split'] for case in cases)))
    wall_clock = nullcontext()
    if confirmatory:
        import numpy
        from scripts.experimentos.preflight_rutas import fingerprints, select, timestamp, verify_targets

        try:
            if provenance['worktree_dirty'] or os.environ.get('OPENBLAS_NUM_THREADS') != '1':
                raise ValueError('Se requiere checkout limpio y OPENBLAS_NUM_THREADS=1')
            clock = timestamp(args.clock_utc).timestamp()
            cases, excluded = select(cases, exposed)
            verify_targets(source, cases)
            manifest = dict(fingerprints(source, cases), commit=provenance['commit'],
                            python=sys.version, numpy=numpy.__version__, clock=clock, excluded=excluded,
                            exposure_sha256=fingerprints(args.exclude_exposed, exposed)['snapshot_sha256'])
            # Never overwrite a preregistered manifest.
            if args.freeze:
                with args.freeze.open('x') as output:
                    json.dump(manifest, output, indent=2)
                return
            recorded = json.loads(args.frozen_manifest.read_text())
            # Diagnostic code necessarily lives after the measured commit.
            if diagnostic:
                provenance['exam_commit'] = recorded.get('commit')
                manifest['commit'] = recorded.get('commit')
            if recorded != manifest:
                raise ValueError('El manifiesto no coincide con los insumos o el entorno del preflight')
            provenance.update(python=sys.version, numpy=numpy.__version__, openblas_threads=1,
                              excluded_episodes=excluded, cases_by_split={'taught': 8})
            wall_clock = patch.object(time, 'time', return_value=clock)
        except (ValueError, OSError, sqlite3.Error, KeyError, TypeError) as exc:
            parser.error(str(exc))
    with TemporaryDirectory(prefix='cortical-mcp-audit-') as directory, redirect_stdout(sys.stderr), \
            patch.dict(os.environ, {'AGENT_NAME': 'audit-local', 'BIORAG_RUTAS_CORRECCION': '1'}):
        root = Path(directory)
        frozen = root / 'frozen.db'
        backup(source, frozen)
        if confirmatory and fingerprints(source, cases) != {k: manifest[k] for k in ('bank_sha256', 'snapshot_sha256')}:
            parser.error('La copia cambió durante la preparación')
        if confirmatory:
            verify_targets(frozen, cases)
        cortical_report = None
        if not args.routes_only:
            print('Auditoría: cortical original', file=sys.stderr, flush=True)
            original = cortical(frozen, root, cases, False)
            print('Auditoría: cortical con señuelos', file=sys.stderr, flush=True)
            collision = cortical(frozen, root, cases, True)
            cortical_report = dict(original=original, collision=collision)
        stage = 'Diagnóstico: solo consultas de enseñanza' if args.diagnose_admission else 'Auditoría: episodios latentes y controles'
        if args.diagnose_negative:
            stage = 'Diagnóstico: solo enseñanza y negativos del brazo con acción'
        print(stage, file=sys.stderr, flush=True)
        with wall_clock:
            routes = (diagnose_admission(frozen, root, cases) if args.diagnose_admission
                      else latent(frozen, root, cases, negative_diagnostic=args.diagnose_negative))
    if diagnostic:
        key = 'admission' if args.diagnose_admission else 'negative'
        print(json.dumps(dict(provenance=provenance, diagnostic_only=True, **{key: routes}), indent=2))
        return
    if confirmatory:
        status, reason = route_verdict(routes)
        routes.update(dictamen=status, motivo_dictamen=reason)
    print(json.dumps(dict(provenance=provenance, cortical=cortical_report,
                          latent=routes), indent=2))


if __name__ == '__main__':
    main()
