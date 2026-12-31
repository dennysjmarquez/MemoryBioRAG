"""Play confirmed corrections through the SQLite shadow lifecycle on private copies."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.memory.correction_routes import CorrectionStore, search_with_corrections
from scripts.experimentos.medir_injerto_lexico import backup, store

SCOPE = 'shadow-replay'


def replay(source, cases, root):
    private = root / 'seed.db'
    backup(source, private)
    taught = {case['target']: case for case in cases if case['split'] == 'taught'}
    with store(private) as db:
        routes = CorrectionStore(db.conn)
        with db.conn:
            routes.install()
            for target, case in taught.items():
                routes.confirm(confirmation=target, scope=SCOPE, target=target,
                               failed=case['train']['text'], successful=case['success'],
                               context=case['train']['context'])
    rows = []
    for case in cases:
        target = case['target']
        for kind, query in [('heldout', case['heldout']), *[('negative', q) for q in case['negatives']]]:
            row = dict(target=target, split=case['split'], kind=kind)
            for stage in ('off', 'on', 'revoked'):
                trial = root / 'trial.db'
                backup(private, trial)
                with store(trial) as db:
                    routes = CorrectionStore(db.conn)
                    snapshot = routes.snapshot(scope=SCOPE) if stage != 'off' else None
                    if stage == 'revoked':
                        with db.conn:
                            routes.revoke(confirmation=target, scope=SCOPE)
                        snapshot = routes.snapshot(scope=SCOPE)
                    db.last_todos = []
                    result = search_with_corrections(
                        db, query['text'], context=query.get('context', ''), enabled=stage != 'off',
                        snapshot=snapshot, scope=SCOPE,
                        # This local replay authorizes only the explicitly supplied case corpus.
                        authorize_node=taught.__contains__,
                        candidate_filter=lambda item: item['target'] in taught,
                    )
                    row[stage] = dict(base=[r[0] for r in result['base']],
                                      supplemental=[dict(target=p['target'], evidence=p['evidence'])
                                                    for p in result['supplemental']])
                    if stage == 'off':
                        row['raw_pool_hit'] = (target in row[stage]['base']
                                               or any(r[1] == target for r in db.last_todos))
                trial.unlink()
            rows.append(row)
    return rows


def summarize(rows):
    def has(row, stage):
        return any(p['target'] == row['target'] for p in row[stage]['supplemental'])
    taught = [r for r in rows if r['split'] == 'taught']
    return dict(
        public_page_changes=sum(any(r[s]['base'] != r['off']['base'] for s in ('on', 'revoked')) for r in rows),
        enabled_suggestions=sum(has(r, 'on') for r in taught if r['kind'] == 'heldout'),
        negative_target_suggestions=sum(has(r, 'on') for r in taught if r['kind'] == 'negative'),
        revoked_target_suggestions=sum(has(r, 'revoked') for r in taught),
        outside_raw_cases=sum(r['kind'] == 'heldout' and not r['raw_pool_hit'] for r in taught),
        outside_raw_pool=sum(r['kind'] == 'heldout' and not r['raw_pool_hit'] and has(r, 'on') for r in taught),
        unseen_target_suggestions=sum(has(r, 'on') for r in rows if r['split'] == 'unseen'),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--cases', type=Path, required=True)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text())
    if not cases or len({c['target'] for c in cases}) != len(cases):
        parser.error('Se requieren casos con IDs únicos')
    with TemporaryDirectory(prefix='biorag-routes-lifecycle-') as tmp, redirect_stdout(sys.stderr):
        rows = replay(args.db, cases, Path(tmp))
    print(json.dumps(dict(summary=summarize(rows), rows=rows), ensure_ascii=False))


if __name__ == '__main__':
    main()
