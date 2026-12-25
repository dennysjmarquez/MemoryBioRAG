"""Private planner: may fetch Git metadata, never applies an update."""
import json
import sys

from core.updater import plan


def main():
    root, channel, database = sys.argv[1:]
    try:
        result = plan(root, channel or None, database=database or None)
    except Exception as exc:
        print(json.dumps(dict(status='error', detail=str(exc))), flush=True)
        return 1
    print(json.dumps(result), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
