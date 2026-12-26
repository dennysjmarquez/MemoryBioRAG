"""Private planner: may fetch Git metadata, never applies an update."""
import json
import subprocess
import sys

from core.updater import _PLAN_STAGES, UpdateError, plan


def main():
    root, channel, database = sys.argv[1:]
    stage = 'worker'

    def phase(value):
        nonlocal stage
        stage = value
        print(f'BioRAG: {_PLAN_STAGES[stage][0]}.', file=sys.stderr, flush=True)

    try:
        result = plan(root, channel or None, database=database or None, phase=phase)
    except Exception as exc:
        cause = ('timeout' if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)) else
                 'git_failed' if isinstance(exc, subprocess.CalledProcessError) else
                 'permission_denied' if isinstance(exc, PermissionError) else
                 'io_error' if isinstance(exc, OSError) else 'unexpected')
        result = dict(status='error', stage=stage, cause=cause)
        if isinstance(exc, UpdateError):
            result.update(actionable=True, detail=str(exc))
        print(json.dumps(result), flush=True)
        return 1
    print(json.dumps(result), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
