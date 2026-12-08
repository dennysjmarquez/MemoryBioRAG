"""Local, opt-in evidence interface for an isolated BioRAG SQLite backup."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.contextual.ledger import Ledger
from core.contextual.selector import Candidate, Query, select
from core.memory.correction_routes import CorrectionStore, search_with_corrections
from core.memory.source_evidence import SectionRef
from scripts.experimentos.medir_injerto_lexico import backup, store


def verify(memory, request, trusted_policy):
    """A local operator supplies policy separately from the request manifest."""
    scope = request['scope']
    if scope not in trusted_policy:
        raise ValueError('Scope is not authorized by the local policy')
    permissions = trusted_policy[scope]
    allowed = frozenset(permissions['nodes'])
    rules = permissions['requirements']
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
        scope=scope, snapshot=route_store.snapshot(scope=scope),
        candidate_filter=lambda item: item['target'] in allowed,
        required_sections=request['required_sections'], section_references=references,
        section_filter=authorize_section,
    )
    # The baseline page is untouched internally, but this policy-scoped report
    # must not expose out-of-scope IDs, snippets, totals, or route diagnostics.
    return dict(authorized_base=[row[0] for row in result['base'] if row[0] in allowed],
                source_evidence=result['source_evidence'], section_decisions=decisions,
                evidence_ready=result['evidence_ready'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--policy', type=Path, required=True)
    args = parser.parse_args()
    request = json.loads(args.request.read_text())
    policy = json.loads(args.policy.read_text())
    if not isinstance(policy, dict) or any(
        not isinstance(p, dict) or not isinstance(p.get('nodes'), list)
        or any(not isinstance(n, str) for n in p['nodes'])
        or not isinstance(p.get('requirements'), dict) for p in policy.values()
    ):
        parser.error('Policy must map each scope to nodes and requirements')
    with TemporaryDirectory(prefix='biorag-evidence-') as directory, redirect_stdout(sys.stderr):
        copy = Path(directory) / 'evidence.db'
        backup(args.db, copy)
        with store(copy) as memory:
            report = verify(memory, request, policy)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
