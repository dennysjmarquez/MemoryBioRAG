"""Join private, predeclared inputs to the sealed operator allocation offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

from scripts.experimentos.ejecutor_super_vl import REFERENCE_SHA256, _verified, load_schedule

FIELDS = {'pregunta_original', 'reformulacion', 'pistas'}


def build_package(*, reference, schedule, seal, entries, output):
    output = Path(output).resolve()
    if any((parent / '.git').exists() for parent in output.parents):
        raise ValueError('Operator package must stay outside Git repositories')
    # The seal was produced by sha256sum. Verify against the explicitly supplied
    # assignment, never open a filename embedded in an untrusted seal file.
    match = re.fullmatch(r'([a-f0-9]{64}) [ *][^\r\n]+\n?', Path(seal).read_text(encoding='utf-8'))
    if not match:
        raise ValueError('Expected one SHA-256 assignment seal')
    digest = match[1]
    _verified(reference, REFERENCE_SHA256)
    assignment = load_schedule(_verified(schedule, digest))
    inputs_raw = Path(entries).read_bytes()
    inputs = json.loads(inputs_raw)
    codes = [row['codigo'] for row in assignment]
    if (not isinstance(inputs, dict) or set(inputs) != set(codes)
            or any(not isinstance(row, dict) or set(row) != FIELDS
                   or any(not isinstance(v, str) or not v.strip() for v in row.values())
                   for row in inputs.values())):
        raise ValueError('Predeclared inputs do not match the sealed allocation')
    package = dict(reference_sha256=REFERENCE_SHA256, assignment_sha256=digest,
                   inputs_sha256=hashlib.sha256(inputs_raw).hexdigest(),
                   trials=[{**row, **inputs[row['codigo']]} for row in assignment])
    with os.fdopen(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as f:
        json.dump(package, f, ensure_ascii=False, indent=2)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    return dict(status='verified', trials=len(codes), notice=6, json_only=6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('reference', 'schedule', 'seal', 'entries', 'output'):
        parser.add_argument(field, type=Path)
    try:
        result = build_package(**vars(parser.parse_args()))
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps(dict(status='local_package_rejected')))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
