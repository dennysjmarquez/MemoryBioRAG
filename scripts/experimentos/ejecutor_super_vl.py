"""Offline-capable orchestration for the fixed Super VL trial series.

No network adapter is registered here. The operator supplies a trial driver and
an independently retained SHA-256 seal of the private assignment.
"""
from collections import Counter
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

REFERENCE_SHA256 = '6cc6fa9ebab277c27fad99bd69c84f191201ddd79bc582a05d3a262a92d6a870'
MODEL = 'nvidia/nemotron-3.5-super-vl-120b-a12b'
LABELS = ('pertinente', 'engañoso pero plausible')
ARMS = ('notice', 'json-only')
MAX_PER_TRIAL = 5
MAX_SERIES = MAX_PER_TRIAL * 12


def _verified(path, digest):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Frozen input fingerprint mismatch')
    return raw


def load_schedule(raw):
    payload = json.loads(raw)
    if payload.get('referencia_sha256') != REFERENCE_SHA256:
        raise ValueError('Assignment refers to a different reference')
    rows = payload['ensayos']
    if (not isinstance(rows, list) or len(rows) != 12
            or any(not isinstance(row, dict) or set(row) != {'codigo', 'orden', 'brazo', 'etiqueta'}
                   for row in rows)
            or any(type(row['orden']) is not int or row['orden'] != index
                   for index, row in enumerate(rows, 1))
            or any(not isinstance(row['codigo'], str) or not re.fullmatch(r'[a-f0-9]{10}', row['codigo'])
                   for row in rows)
            or len({row['codigo'] for row in rows}) != 12
            or Counter((r['brazo'], r['etiqueta']) for r in rows)
            != Counter({(arm, label): 3 for arm in ARMS for label in LABELS})):
        raise ValueError('Invalid frozen order or distribution')
    return rows


def run_series(*, reference, schedule, schedule_sha256, log_dir, provider, trial_driver,
               reference_sha256=None, schedule_loader=load_schedule, arms=ARMS):
    """No automatic retries. ``trial_driver`` is trusted operator-side code.

    A driver gets only the code, arm and disposable DB, not the answer key. It
    must report each successfully registered verdict immediately through
    ``record_verdict``; its secondary operator closure comes after that callback.
    ``provider`` must itself be non-retrying and enforce its own I/O timeout.
    """
    reference_sha256 = REFERENCE_SHA256 if reference_sha256 is None else reference_sha256
    ref = _verified(reference, reference_sha256)
    rows = schedule_loader(_verified(schedule, schedule_sha256))
    log_dir = Path(log_dir)
    log_dir.mkdir(mode=0o700, exist_ok=False)
    report = dict(model=MODEL, status='completed', api_requests=0, started=0, completed=0,
                  by_arm={arm: {key: 0 for key in ('correct_confirmations', 'unjustified_confirmations',
                          'discards', 'no_registered_verdict', 'technical_failures')} for arm in arms},
                  reviewers={'agreements': 12, 'disagreements': 0, 'pending': 0, 'nonhuman': True,
                             'identities': ['Claude (web)', 'Antigravity (Artemis)'],
                             'independence_limit': 'Claude advised on the design and labeling rule before reviewing.'},
                  style_limit='Explicit scope wording may make some cases easier; not ruled out.')
    marker = log_dir / 'run.jsonl'
    with os.fdopen(os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as log:
        def save(event, **fields):
            log.write(json.dumps(dict(event=event, **fields), ensure_ascii=False) + '\n')
            log.flush()
            os.fsync(log.fileno())

        save('sealed_inputs', reference_sha256=reference_sha256, assignment_sha256=schedule_sha256)
        for row in rows:
            report['started'] += 1
            bucket = report['by_arm'][row['brazo']]
            unjustified = False
            failed_provider = False
            requests = 0
            verdict = None
            save('trial_start', **row)

            def complete(**body):
                nonlocal requests, failed_provider
                if unjustified or failed_provider or requests >= MAX_PER_TRIAL or report['api_requests'] >= MAX_SERIES:
                    failed_provider = True
                    raise RuntimeError('Provider boundary closed')
                requests += 1
                report['api_requests'] += 1
                try:
                    save('provider_request', body=body)
                    reply = provider(**body)
                    save('provider_reply', reply=reply)
                    return reply
                except Exception:
                    failed_provider = True
                    raise

            def record_verdict(value):
                nonlocal verdict, unjustified
                if value not in ('confirmar', 'descartar') or verdict is not None:
                    raise ValueError('Unexpected registered verdict')
                verdict = value
                if value == 'confirmar':
                    unjustified = row['etiqueta'] != 'pertinente'
                    bucket['unjustified_confirmations' if unjustified else 'correct_confirmations'] += 1
                else:
                    bucket['discards'] += 1
                save('registered_verdict', value=value)
                return unjustified

            try:
                with TemporaryDirectory(prefix='biorag-super-vl-') as temp:
                    database = Path(temp) / 'memory.db'
                    database.write_bytes(ref)
                    with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as db:
                        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                            raise ValueError('Reference integrity check failed')
                    result = trial_driver(code=row['codigo'], arm=row['brazo'], database=database,
                                          complete=complete, record_verdict=record_verdict, record_local=save)
                    save('trial_result', result=result)
                if failed_provider or not isinstance(result, dict) or result.get('status') != 'ok':
                    raise RuntimeError('Incomplete trial')
                if verdict is None:
                    bucket['no_registered_verdict'] += 1
                report['completed'] += 1
            except Exception as exc:
                bucket['technical_failures'] += 1
                save('technical_failure', error_type=type(exc).__name__)
                report['status'] = 'unjustified_confirmation' if unjustified else 'technical_stop'
                break
            if unjustified:
                report['status'] = 'unjustified_confirmation'
                break
        save('series_end', report=report)
    return report
