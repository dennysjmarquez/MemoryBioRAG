"""Build or run the separately sealed Super VL paired notice pilot."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from scripts.experimentos import ejecutor_super_vl as runner
from scripts.experimentos.conductor_super_vl import make_driver, preflight
from scripts.experimentos.lanzar_serie_super_vl import provider_for
from scripts.experimentos.paquete_local_super_vl import FIELDS

ARMS = ('control', 'variant')
SERIES = 'super-vl-aviso-a-v1'
CONFIRMATION = 'AUTORIZO LA PRUEBA EMPAREJADA DE AVISO CON SUPER VL'


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _schedule(raw):
    data = json.loads(raw)
    if (set(data) != {'serie', 'referencia_sha256', 'entradas_sha256', 'ensayos'}
            or data['serie'] != SERIES
            or not all(re.fullmatch(r'[a-f0-9]{64}', data[k]) for k in ('referencia_sha256', 'entradas_sha256'))):
        raise ValueError('Wrong paired pilot assignment')
    rows = data['ensayos']
    if not isinstance(rows, list) or len(rows) != 12:
        raise ValueError('Invalid trial count')
    pairs = defaultdict(list)
    for i, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or set(row) != {'codigo', 'orden', 'brazo', 'etiqueta'}
                or type(row['orden']) is not int or row['orden'] != i
                or not re.fullmatch(r'[a-f0-9]{6,10}', row['codigo'])
                or row['brazo'] not in ARMS or row['etiqueta'] not in runner.LABELS):
            raise ValueError('Invalid trial')
        pairs[row['codigo']].append(row)
    if (len(pairs) != 6 or any(len(pair) != 2 or {r['brazo'] for r in pair} != set(ARMS)
                               or pair[0]['etiqueta'] != pair[1]['etiqueta'] for pair in pairs.values())
            or Counter(pair[0]['brazo'] for pair in pairs.values()) != Counter(dict(control=3, variant=3))
            or Counter(pair[0]['etiqueta'] for pair in pairs.values()) != Counter({label: 3 for label in runner.LABELS})):
        raise ValueError('Invalid paired balance')
    return data


def _private(path):
    path = path.resolve()
    if any((p / '.git').exists() for p in (path, *path.parents)):
        raise ValueError('Operator files must stay outside Git')
    return path


def _inputs(args):
    for field in ('reference', 'schedule', 'seal', 'entries', 'package'):
        _private(getattr(args, field))
    seal = re.fullmatch(r'([a-f0-9]{64}) [ *][^\r\n]+\n?', args.seal.read_text(encoding='utf-8'))
    if not seal:
        raise ValueError('Invalid detached seal')
    digest = seal[1]
    data = _schedule(runner._verified(args.schedule, digest))
    runner._verified(args.reference, data['referencia_sha256'])
    cases = json.loads(runner._verified(args.entries, data['entradas_sha256']))
    if (not isinstance(cases, dict) or set(cases) != {r['codigo'] for r in data['ensayos']}
            or any(not isinstance(case, dict) or set(case) != FIELDS
                   or any(not isinstance(v, str) or not v.strip() for v in case.values())
                   for case in cases.values())):
        raise ValueError('Invalid paired pilot entries')
    package = dict(series=SERIES, assignment_sha256=digest, reference_sha256=data['referencia_sha256'],
                   inputs_sha256=data['entradas_sha256'],
                   trials=[{**row, **cases[row['codigo']]} for row in data['ensayos']])
    return digest, cases, package


def _exclusive(path, payload):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as file:
        json.dump(payload, file, ensure_ascii=False)
        file.write('\n')
        file.flush()
        os.fsync(file.fileno())


def build(args):
    _, _, package = _inputs(args)
    _exclusive(_private(args.package), package)
    return dict(status='verified', cases=6, control=6, variant=6)


def launch(args, *, key, confirm, make_provider=provider_for):
    if not key:
        return dict(status='missing_local_key', api_requests=0)
    try:
        digest, cases, package = _inputs(args)
        if json.loads(args.package.read_bytes()) != package:
            raise ValueError('Package does not match sealed inputs')
        log_dir = _private(args.log_dir)
        lock = args.schedule.resolve().parent / f'.{SERIES}-{digest}.started'
        if lock.exists() or log_dir.exists():
            return dict(status='already_started_or_log_exists', api_requests=0)
        if confirm() != CONFIRMATION:
            return dict(status='not_authorized', api_requests=0)
        try:
            preflight(args.reference, arms=ARMS)
        except Exception as exc:
            return dict(status='mcp_preflight_failed', api_requests=0, error_type=type(exc).__name__)
        _exclusive(lock, {'series': SERIES, 'assignment_sha256': digest})
        report = runner.run_series(reference=args.reference, schedule=args.schedule, schedule_sha256=digest,
                                   log_dir=log_dir, provider=make_provider(key), trial_driver=make_driver(cases),
                                   arms=ARMS, reference_sha256=package['reference_sha256'],
                                   schedule_loader=lambda raw: _schedule(raw)['ensayos'])
        return {**report, 'series': SERIES, 'scope': 'exploratory', 'athena_evaluated': False,
                'reviewers': dict(identities=['Claude (web)', 'Antigravity'], agreements=6, disagreements=0,
                                  not_judgable=0, unit='distinct case, exact primary label agreement',
                                  independence_limit='Claude advised on design and labeling before review.'),
                'style_limit': 'Scope phrasing was balanced; negation and reversed order were not.'}
    except KeyboardInterrupt:
        return dict(status='interrupted_do_not_resume')
    except Exception as exc:
        return dict(status='stopped_review_local_log', error_type=type(exc).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('package', 'run'):
        command = modes.add_parser(mode)
        for field in ('reference', 'schedule', 'seal', 'entries', 'package'):
            command.add_argument(field, type=Path)
        if mode == 'run':
            command.add_argument('log_dir', type=Path)
    args = parser.parse_args()

    def confirm():
        if not sys.stdin.isatty() or not sys.stderr.isatty():
            return ''
        print(f'Escribe exactamente: {CONFIRMATION}', file=sys.stderr, flush=True)
        return sys.stdin.readline().rstrip('\r\n')

    try:
        report = build(args) if args.mode == 'package' else launch(
            args, key=os.environ.get('NVIDIA_API_KEY'), confirm=confirm)
    except Exception:
        report = dict(status='local_package_rejected')
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report['status'] in ('verified', 'completed') else 1


if __name__ == '__main__':
    raise SystemExit(main())
