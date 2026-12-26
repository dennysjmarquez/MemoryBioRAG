"""Operator-only Super VL entry point. Never resume or retry a started run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import ProxyHandler, Request, build_opener

from scripts.experimentos import ejecutor_super_vl as runner
from scripts.experimentos.compatibilidad_nemotron import ENDPOINT, NoRedirect
from scripts.experimentos.conductor_super_vl import make_driver, preflight
from scripts.experimentos.paquete_local_super_vl import FIELDS

CONFIRMATION = 'AUTORIZO LOS 12 ENSAYOS SINTETICOS CON SUPER VL'


def _inputs(args):
    match = re.fullmatch(r'([a-f0-9]{64}) [ *][^\r\n]+\n?', args.seal.read_text(encoding='utf-8'))
    if not match:
        raise ValueError('Invalid assignment seal')
    digest = match[1]
    runner._verified(args.reference, runner.REFERENCE_SHA256)
    order = runner.load_schedule(runner._verified(args.schedule, digest))
    entries_raw = args.entries.read_bytes()
    entries = json.loads(entries_raw)
    if (not isinstance(entries, dict) or set(entries) != {item['codigo'] for item in order}
            or any(not isinstance(item, dict) or set(item) != FIELDS
                   or any(not isinstance(v, str) or not v.strip() for v in item.values())
                   for item in entries.values())):
        raise ValueError('Invalid predeclared entries')
    expected = dict(reference_sha256=runner.REFERENCE_SHA256, assignment_sha256=digest,
                    inputs_sha256=hashlib.sha256(entries_raw).hexdigest(),
                    trials=[{**row, **entries[row['codigo']]} for row in order])
    if json.loads(args.package.read_bytes()) != expected:
        raise ValueError('Operator package differs from its inputs')
    for item in (args.package.resolve(), args.log_dir.resolve()):
        if any((parent / '.git').exists() for parent in (item, *item.parents)):
            raise ValueError('Operator files must stay outside Git')
    return digest, entries


def provider_for(key):
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def provider(**body):
        body.update(model=runner.MODEL, stream=False, max_tokens=3072,
                    reasoning_effort='none', parallel_tool_calls=False)
        req = Request(ENDPOINT, data=json.dumps(body).encode(), method='POST',
                      headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        with opener.open(req, timeout=60) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise ValueError('Provider response too large')
        message = json.loads(raw)['choices'][0]['message']
        message.pop('reasoning_content', None)
        return message

    return provider


def launch(args, *, key, read_confirmation, make_provider=provider_for):
    if not key:
        return {'status': 'missing_local_key', 'api_requests': 0}
    try:
        digest, cases = _inputs(args)
        # Stable location tied to the assignment, not the chosen report directory.
        lock = args.schedule.resolve().parent / f'.super-vl-{digest}.started'
        if lock.exists() or args.log_dir.exists():
            return {'status': 'already_started_or_log_exists', 'api_requests': 0}
        if read_confirmation() != CONFIRMATION:
            return {'status': 'not_authorized', 'api_requests': 0}
        try:
            preflight(args.reference)
        except Exception as exc:
            return {'status': 'mcp_preflight_failed', 'api_requests': 0,
                    'error_type': type(exc).__name__}
        # Never clear this marker, including after interruption or failure.
        with os.fdopen(os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
            f.write(digest + '\n')
            f.flush()
            os.fsync(f.fileno())
        report = runner.run_series(reference=args.reference, schedule=args.schedule,
                                   schedule_sha256=digest, log_dir=args.log_dir,
                                   provider=make_provider(key), trial_driver=make_driver(cases))
        return {**report, 'scope': 'exploratory', 'athena_evaluated': False}
    except KeyboardInterrupt:
        return {'status': 'interrupted_do_not_resume', 'scope': 'exploratory'}
    except Exception:
        return {'status': 'stopped_review_local_log', 'scope': 'exploratory'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('reference', 'schedule', 'seal', 'entries', 'package', 'log_dir'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()

    def confirm():
        if not sys.stdin.isatty() or not sys.stderr.isatty():
            return ''
        print(f'Para autorizar, escribe exactamente: {CONFIRMATION}', file=sys.stderr, flush=True)
        return sys.stdin.readline().rstrip('\r\n')

    report = launch(args, key=os.environ.get('NVIDIA_API_KEY'), read_confirmation=confirm)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report.get('status') == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
