"""Run the local cortical audit from one frozen SQLite backup and emit aggregates."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.experimentos.medir_injerto_lexico import backup
from scripts.experimentos import medir_rutas_correccion as routes
from scripts.experimentos import reproducir_ciclo_rutas as lifecycle
from scripts.experimentos.resumir_auditoria_cortical import aggregate
from scripts.experimentos.verificar_evidencia_local import replay_joint


def run_audit(source, cases, root, *, joint=None):
    routes.validate_cases(cases)
    frozen = root / 'audit-source.db'
    backup(source, frozen)
    for name in ('routes', 'lifecycle', 'evidence'):
        (root / name).mkdir()
    route_report = dict(summary=routes.summarize(routes.benchmark(frozen, cases, root / 'routes')))
    life_report = dict(summary=lifecycle.summarize(lifecycle.replay(frozen, cases, root / 'lifecycle')))
    evidence_report = replay_joint(frozen, root / 'evidence', *joint) if joint is not None else None
    return aggregate(route_report, life_report, evidence_report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', required=True, type=Path)
    parser.add_argument('--cases', required=True, type=Path)
    parser.add_argument('--request', type=Path)
    parser.add_argument('--policy', type=Path)
    parser.add_argument('--confirmations', type=Path)
    args = parser.parse_args()
    paths = (args.request, args.policy, args.confirmations)
    if any(paths) and not all(paths):
        parser.error('Supply all of --request, --policy and --confirmations, or none')
    cases = json.loads(args.cases.read_text())
    try:
        routes.validate_cases(cases)
    except (ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    joint = tuple(json.loads(p.read_text()) for p in paths) if all(paths) else None
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                            capture_output=True, text=True, check=False)
    worktree = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain'],
                              capture_output=True, text=True, check=False)
    with TemporaryDirectory(prefix='cortical-audit-') as directory, redirect_stdout(sys.stderr):
        report = run_audit(args.db, cases, Path(directory), joint=joint)
    report['provenance'] = dict(commit=commit.stdout.strip() if commit.returncode == 0 else None,
                                worktree_dirty=bool(worktree.stdout.strip()) if worktree.returncode == 0 else None,
                                cases_by_split={split: sum(c['split'] == split for c in cases)
                                                for split in ('taught', 'unseen')},
                                joint_requested=joint is not None, one_frozen_source=True)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
