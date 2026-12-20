"""Manual pilot on an operator-staged, sealed copy, with an inert local journal."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import sys
from tempfile import TemporaryDirectory
import time

from core.memory.route_confirmation_schema import OPEN_EPISODES, TABLE
from core.memory.route_target_stamp import read_active_original
from core.schema_status import inspect_database
from scripts.experimentos.conductor_super_vl import _session
from scripts.experimentos.diario_piloto_humano import open_journal
from scripts.experimentos.pantalla_piloto_humano import CHOICES, NOTICE
from scripts.experimentos.piloto_humano_rutas import _counts, _retrieve, search_gateway


def _private_root(root):
    root = root.absolute()
    if root != root.resolve() or any((p / '.git').exists() for p in (root, *root.parents)):
        raise ValueError('Pilot directory must be outside Git and not linked')
    info = root.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Pilot directory must be private')
    return root


def _private_read(path):
    file = os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), 'rb')
    info = os.fstat(file.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid() or info.st_mode & 0o077:
        file.close()
        raise ValueError('Not a private staged file')
    return file


def verified_snapshot(root, destination):
    """Verify a pre-staged standalone copy, never connect to the source path."""
    source = root / 'copia.sqlite'
    for suffix in ('-wal', '-shm', '-journal'):
        if os.path.lexists(str(source) + suffix):
            raise ValueError('Staged copy must have no sidecars')
    with _private_read(root / 'copia.sha256') as seal:
        match = re.fullmatch(rb'([0-9a-f]{64})  copia\.sqlite\n', seal.read(128))
    if not match:
        raise ValueError('Missing detached seal for staged copy')
    digest = hashlib.sha256()
    with _private_read(source) as staged, destination.open('xb') as scratch:
        shutil.copyfileobj(staged, scratch)
    with destination.open('rb') as scratch:
        for block in iter(lambda: scratch.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest().encode() != match[1]:
        raise ValueError('Staged copy fingerprint mismatch')
    with closing(sqlite3.connect(destination.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise ValueError('Staged copy failed integrity check')
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if OPEN_EPISODES in tables and db.execute(f'SELECT count(*) FROM {OPEN_EPISODES}').fetchone() != (0,):
            raise ValueError('Staged copy contains open episodes')
        if TABLE in tables and db.execute(f"SELECT count(*) FROM {TABLE} WHERE verdict='confirmar' AND outcome IS NULL").fetchone() != (0,):
            raise ValueError('Staged copy contains pending confirmations')
    report = inspect_database(destination)
    if (report['status'] not in ('ready', 'update_id_not_recorded')
            or report['schema_version'] != report['current_code_schema_version']):
        raise ValueError('Unexpected staged schema')
    return destination


def _original(db, target):
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
        return read_active_original(conn, target)


def _current(root, target):
    # Reverify even if the operator replaced the staged copy during a prompt.
    with TemporaryDirectory(prefix='biorag-human-check-') as temp:
        return _original(verified_snapshot(root, Path(temp) / 'snapshot.db'), target)


def _refresh(root, journal):
    if journal.stopped or not journal.records:
        return
    with TemporaryDirectory(prefix='biorag-human-review-') as temp:
        snapshot = verified_snapshot(root, Path(temp) / 'snapshot.db')
        for ident, record in journal.records.items():
            if record.get('stale'):
                continue
            original = _original(snapshot, record['target'])
            if not original or original[1] != record['stamp']:
                journal.append('stale', review=ident)


def _manual(source, root, journal, read, display):
    question = read('Consulta original: ').strip()
    hint = read('Pista temática: ').strip()
    if not question or not hint:
        return
    journal.append('session_start')
    with _session(source, 'json-only') as (proc, bridge, rpc, _):
        call = search_gateway(rpc)
        call('tools/list', {})
        workspace, = source.parent.glob('biorag-route-trial-*/memory.db')
        baseline = _counts(workspace)
        try:
            first = _retrieve(call, question, hint)
            display(json.dumps(first, ensure_ascii=False))
            if first.get('candidatas_ruta'):
                raise ValueError('Unexpected first candidate')
            reformulation = read('Reformulación (Enter para cerrar): ').strip()
            if not reformulation:
                return
            second = _retrieve(call, reformulation, hint)
            candidates = second.get('candidatas_ruta', [])
            # While searching, show results but reserve the decision card for the summary.
            display(json.dumps({k: v for k, v in second.items() if k != 'candidatas_ruta'}, ensure_ascii=False))
            if not candidates:
                return
            candidate, = candidates
            target = candidate['concepto']
            original = _original(workspace, target)
            if not original or _current(root, target) != original:
                raise ValueError('Candidate cannot be verified')
            evidence, stamp = original
            ident = journal.shown(target, stamp, question, reformulation)
            display(f'{NOTICE}\nPregunta: {question}\nReformulación: {reformulation}\nRecuerdo: {evidence}')
            choice = read('1 Útil / lo usaría · 2 No lo usaría · 3 Cerrar sin decidir: ')
            if choice not in CHOICES:
                return
            if _current(root, target) != original:
                journal.append('stale', review=ident)
                return
            journal.append('decision', review=ident, value=CHOICES[choice])
            useful = {'s': 'yes', 'n': 'no'}.get(read('¿Te ayudó a decidir? s/n: '))
            friction = {'0': 0, '1': 1, '2': 2}.get(read('¿Te interrumpió? 0 nada / 1 algo / 2 mucho: '))
            if useful is not None and friction is not None:
                journal.append('complete', review=ident, useful=useful, interruption=friction)
        finally:
            close = json.loads(bridge.close_episode())['result']
            after = _counts(workspace)
            proc.stdin.close()
            metrics = json.loads(proc.stderr.read()) if proc.wait(timeout=30) == 0 else {}
            if (close.get('isError') or metrics != dict(
                    status='ok', skipped_concurrent=0, error_procesamiento_rutas=0)):
                raise RuntimeError('Pilot close or isolation failed')
            deltas = [abs(a - b) for a, b in zip(after, baseline)]
            journal.append('session_end', native_verdicts=deltas[0], promotions=deltas[1])
            if any(deltas):
                raise RuntimeError('Unexpected native memory effect')


def operate(root, mode, *, read, display):
    root = _private_root(root)
    with open_journal(root / 'diario.jsonl') as journal:
        try:
            _refresh(root, journal)
            if mode == 'run' and journal.state()['status'] == 'open':
                with TemporaryDirectory(prefix='biorag-human-copy-', dir=root) as temp:
                    source = verified_snapshot(root, Path(temp) / 'snapshot.db')
                    if journal.started is None:
                        journal.append('start', at=int(time.time()))
                    _manual(source, root, journal, read, display)
            elif mode == 'review' and not journal.stopped and not journal.pending_close:
                eligible = [ident for ident, r in journal.records.items()
                            if r.get('decision') == 'would_use' and not r.get('stale')]
                if eligible:
                    for i, ident in enumerate(eligible, 1):
                        r = journal.records[ident]
                        original = _current(root, r['target'])
                        if not original or original[1] != r['stamp']:
                            journal.append('stale', review=ident)
                        else:
                            display(f'{i}. Pregunta: {r["question"]}\nReformulación: {r["reformulation"]}\nRecuerdo: {original[0]}')
                    chosen = read('Número de una elección cuyo alcance evaluaste mal (Enter conserva todo): ')
                    if chosen.isdecimal() and 1 <= int(chosen) <= len(eligible):
                        ident = eligible[int(chosen) - 1]
                        r = journal.records[ident]
                        original = _current(root, r['target'])
                        if not r.get('stale') and original and original[1] == r['stamp']:
                            journal.append('correction', review=ident)
                        elif not r.get('stale'):
                            journal.append('stale', review=ident)
        except (KeyboardInterrupt, EOFError):
            return {**journal.state(), 'status': 'interrupted_incomplete'}
        except Exception:
            if journal.started is not None and not journal.stopped:
                journal.append('stop')
            return {**journal.state(), 'status': 'stopped_technical'}
        return journal.state()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('run', 'review', 'summary'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    if args.mode != 'summary' and not sys.stdin.isatty():
        return 2
    try:
        report = operate(args.directory, args.mode, read=lambda prompt: (
            print(prompt, file=sys.stderr, flush=True) or input()), display=lambda text: print(''.join(c if c.isprintable() or c in '\n\t' else '�' for c in text), file=sys.stderr))
    except Exception:
        report = dict(status='stopped_technical')
    print(json.dumps(report))
    return int(report['status'].startswith(('stopped', 'invalid', 'interrupted', 'inconclusive_unverified')))


if __name__ == '__main__':
    raise SystemExit(main())
