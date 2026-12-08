"""Local, opt-in evidence interface for an isolated BioRAG SQLite backup."""
import argparse
from contextlib import closing, contextmanager, redirect_stdout
import json
import sqlite3
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from core.contextual.ledger import Ledger
from core.contextual.selector import Candidate, Query, select
from core.memory.correction_routes import CorrectionStore, search_with_corrections
from core.memory.source_evidence import SectionRef


def backup(source, target):
    from core.database_access import connect_readonly

    with closing(connect_readonly(source)) as original, closing(sqlite3.connect(target)) as copy:
        original.backup(copy)


@contextmanager
def store(path):
    from core.memory_store import SQLiteMemoryBioRAG

    memory = SQLiteMemoryBioRAG(str(path))
    try:
        yield memory
    finally:
        memory.cerrar_sistema()


def verify(memory, request, trusted_policy, *, use_routes=True, require_retrieved=False):
    """A local operator supplies policy separately from the request manifest."""
    scope = request['scope']
    if scope not in trusted_policy:
        raise ValueError('Scope is not authorized by the local policy')
    permissions = trusted_policy[scope]
    allowed = frozenset(permissions['nodes'])
    rules = permissions['requirements']
    if 'contracts' in permissions:
        contract = request.get('contract')
        if contract not in permissions['contracts']:
            raise ValueError('An authorized evidence contract is required')
        requirements = permissions['contracts'][contract]
    else:
        requirements = request['required_sections']
    contracts = request['sections']
    references, contextual = [], {}
    for entry in contracts:
        ref = SectionRef(**entry['ref'])
        references.append(ref)
        if ref.requirement in rules and rules[ref.requirement] != 'static':
            contextual[ref.requirement] = Query(scope=scope, **rules[ref.requirement])
    ledger = Ledger(memory.conn, initialize=False)
    decisions = {}

    def authorize_section(ref):
        if ref.node not in allowed or ref.requirement not in rules:
            return False  # Don't even look up contextual metadata for denied nodes.
        q = contextual.get(ref.requirement)
        if q is None:
            # Explicitly marked static section, not a claim that it is current.
            decisions[ref.requirement] = 'static'
            return True
        decision = select(ledger, q, [Candidate(ref.node, 0.)])
        decisions[ref.requirement] = decision.status
        return decision.status == 'resolved' and decision.winner == ref.node

    route_store = CorrectionStore(memory.conn)
    with memory.conn:
        route_store.install()
    result = search_with_corrections(
        memory, request['text'], context=request.get('context', ''), enabled=True,
        scope=scope, snapshot=route_store.snapshot(scope=scope) if use_routes else None,
        authorize_node=allowed.__contains__,
        candidate_filter=lambda item: use_routes and item['target'] in allowed,
        required_sections=requirements, section_references=references,
        section_filter=authorize_section, require_retrieved_sections=require_retrieved,
        use_routes=use_routes,
    )
    # The baseline page is untouched internally, but this policy-scoped report
    # must not expose out-of-scope IDs, snippets, totals, or route diagnostics.
    return dict(authorized_base=[row[0] for row in result['base'] if row[0] in allowed],
                authorized_supplemental=[p['target'] for p in result['supplemental']],
                source_evidence=result['source_evidence'], section_decisions=decisions,
                evidence_ready=result['evidence_ready'])


def replay_joint(source, root, request, policy, confirmations):
    scope = request['scope']
    if scope not in policy:
        raise ValueError('Scope is not authorized by the local policy')
    allowed = set(policy[scope]['nodes'])
    seed = root / 'joint-seed.db'
    backup(source, seed)
    keys = []
    with store(seed) as memory:
        routes = CorrectionStore(memory.conn)
        with memory.conn:
            routes.install()
            for event in confirmations:
                if event.get('scope') != scope or event.get('target') not in allowed:
                    raise ValueError('Confirmation outside of the operator policy')
                if not routes.confirm(**event):
                    raise ValueError('Joint replay requires new, unique confirmations')
                keys.append(event['confirmation'])
    report = {}
    for mode in ('baseline', 'enabled', 'revoked'):
        path = root / f'joint-{mode}.db'
        backup(seed, path)
        with store(path) as memory:
            if mode == 'revoked':
                routes = CorrectionStore(memory.conn)
                with memory.conn:
                    for key in keys:
                        routes.revoke(confirmation=key, scope=scope)
            report[mode] = verify(memory, request, policy, use_routes=mode != 'baseline', require_retrieved=True)
    reference = report['baseline']['authorized_base']
    return dict(stages=report, authorized_page_unchanged=all(r['authorized_base'] == reference for r in report.values()))


def main(argv=None):
    from core.cli_notes import help_intro, help_end

    parser = argparse.ArgumentParser(prog='biorag evidencia-sombra',
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     description=help_intro('evidencia-sombra', __doc__),
                                     epilog=help_end('evidencia-sombra'))
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--confirmations', type=Path, help='Run the joint baseline/enabled/revoked replay')
    parser.add_argument('--policy', type=Path, required=True)
    args = parser.parse_args(argv)
    from core.paths import resolve_db_path

    active = Path(resolve_db_path()).expanduser().resolve()
    source = args.db.expanduser().resolve()
    if not source.is_file():
        parser.error('--db must point to an existing isolated backup')
    if source == active or (active.is_file() and source.samefile(active)):
        parser.error('Use an isolated backup, not the configured active database')
    args.db = source
    request = json.loads(args.request.read_text())
    policy = json.loads(args.policy.read_text())
    if not isinstance(policy, dict) or any(
        not isinstance(p, dict) or not isinstance(p.get('nodes'), list)
        or any(not isinstance(n, str) for n in p['nodes'])
        or not isinstance(p.get('requirements'), dict) for p in policy.values()
    ):
        parser.error('Policy must map each scope to nodes and requirements')
    with TemporaryDirectory(prefix='biorag-evidence-') as directory, redirect_stdout(sys.stderr):
        if args.confirmations is not None:
            events = json.loads(args.confirmations.read_text())
            if not isinstance(events, list) or not events:
                parser.error('--confirmations requires a nonempty JSON list')
            report = replay_joint(args.db, Path(directory), request, policy, events)
        else:
            copy = Path(directory) / 'evidence.db'
            backup(args.db, copy)
            with store(copy) as memory:
                report = verify(memory, request, policy)
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    main()
