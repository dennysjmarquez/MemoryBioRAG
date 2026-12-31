"""Private update worker: produce backup evidence, never apply an update."""
import json
import sys

from core.database_backup import backup_evidence, create_backup


def main():
    try:
        backup = create_backup(sys.argv[1], purpose='update')
        evidence = backup_evidence(backup) if backup else {}
        result = dict(status='ok', backup=backup, evidence=evidence)
    except Exception as exc:
        print(json.dumps(dict(status='error', detail=str(exc))), flush=True)
        return 1
    print(json.dumps(result), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
