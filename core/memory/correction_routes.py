"""Read-side contract for correction routes. No registration on normal search."""


from collections import Counter, defaultdict
import hashlib
import json
import re
from uuid import uuid4


def words(text):
    return re.findall(r'[^\W_]+', text.casefold())


def route_cues(text):
    from core.stopwords import STOPWORDS
    return {token for token in words(text) if len(token) >= 3 and token not in STOPWORDS}


def compose_suggestions(base, lexical, routes, *, ambiguous=(), limit=5):
    """Keep the public page intact and apply one veto across supplemental sources."""
    page = list(base[:limit])
    seen = set(page) | set(ambiguous)
    supplemental = []
    for source in (routes, lexical):
        for node in source:
            if node not in seen and len(supplemental) < limit:
                seen.add(node)
                supplemental.append(node)
    return {'top5': page, 'supplemental': supplemental}


class Routes:
    """Independent context gate, indexed by failed and (optionally) successful wording."""
    def __init__(self, training, learned, *, fail_closed=False):
        self.index = defaultdict(list)
        self.learned = learned
        self.fail_closed = fail_closed
        self.saturated = set()
        owners = {}
        self.ambiguous = set()
        for case in sorted(training, key=lambda c: c['target']):
            q = case['train']
            context = frozenset(route_cues(q.get('context', '')[:1024]))
            forms = [('failed', q['text'])]
            if learned:
                forms.append(('confirmed_success', case['success']))
            for source, text in forms:
                normalized = tuple(words(text[:1024]))
                if not normalized:
                    continue
                signature = (frozenset(normalized), context - set(normalized))
                owner = owners.setdefault(signature, case['target'])
                if owner != case['target']:
                    self.ambiguous.add(signature)
                keys = sorted(route_cues(text[:1024])) if learned else [normalized]
                for key in keys:
                    posting = self.index[key]
                    if len(posting) < 8:
                        posting.append((case['target'], source, normalized, context, case.get('confirmation')))
                    elif fail_closed:
                        self.saturated.add(key)

    def search(self, query, guard=False, audit=None):
        terms = tuple(words(query['text'][:1024]))
        query_cues = route_cues(query['text'][:1024])
        context = route_cues(query.get('context', '')[:1024]) - set(terms)
        keys = sorted(query_cues, key=lambda k: (len(self.index.get(k, ())) or 9, k))[:8] if self.learned else [terms]
        votes, evidence, seen = Counter(), defaultdict(list), set()
        reads = evaluated = 0
        if self.fail_closed and query_cues & self.saturated:
            return [], dict(probes=0, posting_reads=0, inspected=0), {}
        ambiguous = set()
        strength = defaultdict(set)
        terms_set = query_cues
        for key in keys:
            for route in self.index.get(key, ()):
                reads += 1
                if route in seen:
                    continue
                if evaluated >= 16:
                    if self.fail_closed:
                        return [], dict(probes=len(keys), posting_reads=reads, inspected=evaluated), {}
                    continue
                seen.add(route)
                evaluated += 1
                target, source, form, gate, confirmation = route
                cues = terms_set & set(form)
                shared_context = context & gate - set(form)
                if not shared_context or not cues:
                    continue
                if guard and (frozenset(form), gate - set(form)) in self.ambiguous:
                    ambiguous.add(target)
                    continue
                strength[target].add((frozenset(cues), frozenset(shared_context)))
                votes[target] += len(cues)
                evidence[target].append(dict(source=source, query_words=sorted(cues),
                                             context_words=sorted(shared_context), confirmation=confirmation))
        if guard:
            # A competing route must be separable by observed evidence, not by ID order
            # or by adding redundant forms of the same correction.
            signatures = defaultdict(set)
            for node, observations in strength.items():
                for observation in observations:
                    signatures[observation].add(node)
            blocked = {node for node, observations in strength.items()
                       if all(len(signatures[obs]) > 1 for obs in observations)}
            for node in blocked:
                votes.pop(node, None)
                evidence.pop(node, None)
            ambiguous.update(blocked)
        top = sorted(votes, key=lambda n: (-votes[n], n))[:5]
        if audit is not None:
            audit['ambiguous_routes'] = sorted(ambiguous)
        return top, dict(probes=len(keys), posting_reads=reads, inspected=evaluated), dict(evidence)


ROUTE_SCHEMA = {
    'correction_routes_v1': ('confirmation', 'scope', 'target', 'failed', 'successful', 'context', 'revoked', 'target_stamp'),
    'correction_routes_identity_v1': ('singleton', 'token'),
    'correction_routes_clock_v1': ('scope', 'generation'),
}


def verify_route_schema(conn):
    for table, columns in ROUTE_SCHEMA.items():
        actual = {row[1] for row in conn.execute(f'PRAGMA table_info({table})')}
        if not set(columns) <= actual:
            raise ValueError(f'Esquema incompleto ({table}); ejecuta python -m core.lifecycle primero.')
    row = conn.execute('SELECT token FROM correction_routes_identity_v1 WHERE singleton=1').fetchone()
    if not row or not row[0]:
        raise ValueError('Falta la identidad de rutas; ejecuta python -m core.lifecycle primero.')


class CorrectionStore:
    """Explicit lab lifecycle on a caller-owned SQLite connection.

    Writes participate in the caller's transaction. Only `install` creates schema.
    No supervised lexical weights are derived from these confirmations.
    """
    def __init__(self, connection):
        self.conn = connection

    def install(self):
        self.conn.execute('''CREATE TABLE IF NOT EXISTS correction_routes_v1 (
            confirmation TEXT PRIMARY KEY, scope TEXT NOT NULL, target TEXT NOT NULL,
            failed TEXT NOT NULL, successful TEXT NOT NULL, context TEXT NOT NULL,
            revoked INTEGER NOT NULL DEFAULT 0 CHECK (revoked IN (0,1)),
            target_stamp TEXT)''')
        columns = {row[1] for row in self.conn.execute('PRAGMA table_info(correction_routes_v1)')}
        if 'target_stamp' not in columns:
            self.conn.execute('ALTER TABLE correction_routes_v1 ADD COLUMN target_stamp TEXT')
        self.conn.execute('CREATE TABLE IF NOT EXISTS correction_routes_identity_v1 (singleton INTEGER PRIMARY KEY, token TEXT NOT NULL)')
        self.conn.execute('INSERT OR IGNORE INTO correction_routes_identity_v1 VALUES (1, ?)', (uuid4().hex,))
        self.conn.execute('''CREATE INDEX IF NOT EXISTS correction_routes_v1_scope
                             ON correction_routes_v1(scope, revoked)''')
        self.conn.execute('''CREATE TABLE IF NOT EXISTS correction_routes_clock_v1 (
                             scope TEXT PRIMARY KEY, generation INTEGER NOT NULL)''')

    def _identity(self):
        return self.conn.execute('SELECT token FROM correction_routes_identity_v1 WHERE singleton=1').fetchone()[0]

    def _original(self, target):
        row = self.conn.execute("""SELECT id, creado_en, categoria, contenido FROM largo_plazo
                                   WHERE concepto=? AND estado='activo'""", (target,)).fetchone()
        if row is None:
            return None
        stamp = hashlib.sha256(json.dumps(tuple(row), ensure_ascii=False).encode()).hexdigest()
        return row[3], stamp

    def _bump(self, scope):
        self.conn.execute('''INSERT INTO correction_routes_clock_v1 VALUES (?,1)
            ON CONFLICT(scope) DO UPDATE SET generation=generation+1''', (scope,))

    def confirm(self, *, confirmation, scope, target, failed, successful, context):
        fields = (confirmation, scope, target, failed, successful, context)
        if not all(isinstance(x, str) and x.strip() for x in fields):
            raise ValueError('Explicit confirmation, scope, target, formulations and context are required')
        existing = self.conn.execute('''SELECT scope,target,failed,successful,context
            FROM correction_routes_v1 WHERE confirmation=?''', (confirmation,)).fetchone()
        if existing is not None:
            if tuple(existing) != fields[1:]:
                raise ValueError('Confirmation ID already refers to different evidence')
            return False
        original = self._original(target)
        if original is None:
            raise ValueError('Target is not active')
        self.conn.execute('''INSERT INTO correction_routes_v1
            (confirmation,scope,target,failed,successful,context,target_stamp) VALUES (?,?,?,?,?,?,?)''',
                          (*fields, original[1]))
        self._bump(scope)
        return True

    def revoke(self, *, confirmation, scope):
        changed = self.conn.execute('''UPDATE correction_routes_v1 SET revoked=1
            WHERE confirmation=? AND scope=? AND revoked=0''', (confirmation, scope)).rowcount
        if changed:
            self._bump(scope)
        return bool(changed)

    def _generation(self, scope):
        row = self.conn.execute('SELECT generation FROM correction_routes_clock_v1 WHERE scope=?', (scope,)).fetchone()
        return row[0] if row else 0

    def snapshot(self, *, scope, fail_closed=False):
        if self.conn.in_transaction:
            raise RuntimeError("Build snapshots only after committing route changes")
        generation = self._generation(scope)
        rows = self.conn.execute('''SELECT confirmation, target, failed, successful, context, target_stamp
            FROM correction_routes_v1 WHERE scope=? AND revoked=0 AND target_stamp IS NOT NULL ORDER BY confirmation''', (scope,))
        training, stamps = [], {}
        for key, target, failed, success, context, stamp in rows:
            training.append(dict(confirmation=key, target=target, train=dict(text=failed, context=context), success=success))
            stamps[key] = stamp
        return (self._identity(), scope, generation, Routes(training, True, fail_closed=fail_closed), stamps)

    def suggest(self, *, scope, snapshot, query, enabled=False, authorize_node=None):
        if not enabled:
            return []
        if not callable(authorize_node):
            raise ValueError('An explicit pre-read node authorization callback is required')
        identity, snapshot_scope, generation, index, stamps = snapshot
        if identity != self._identity() or scope != snapshot_scope or generation != self._generation(scope):
            return []  # Fail closed until an explicit rebuild.
        nodes, _, evidence = index.search(query, guard=True)
        suggestions = []
        for node in nodes:
            if not authorize_node(node):
                continue
            original = self._original(node)
            if original is not None:
                valid = [ev for ev in evidence[node] if stamps.get(ev['confirmation']) == original[1]]
                if valid:
                    suggestions.append(dict(target=node, content=original[0], evidence=valid))
        if generation != self._generation(scope):
            return []
        return suggestions


def search_with_corrections(memory, text, *, context='', scope=None, snapshot=None,
                            enabled=False, candidate_filter=None, authorize_node=None, ledger=None, contextual_query=None,
                            required_sections=None, section_references=(), section_filter=None,
                            require_retrieved_sections=False, use_routes=True):
    """Opt-in shadow adapter: the public engine result is returned unmodified.

    A caller must supply its own scope and candidate filter before enabling.
    Base lookup is deliberately identical in both paths; correction reads only
    happen when enabled. This adapter does not install or write route tables.
    """
    if enabled and use_routes and (scope is None or snapshot is None or not callable(candidate_filter) or not callable(authorize_node)):
        raise ValueError('Enabled shadow search requires scope, snapshot, pre-read authorization and candidate filter')
    if enabled and required_sections is not None and section_filter is None:
        raise ValueError('Explicit section authorization is required')
    base, total = memory.buscar_por_frase(text, limite=5)
    result = dict(base=base, total=total, supplemental=[])
    if enabled:
        proposed = CorrectionStore(memory.conn).suggest(
            scope=scope, snapshot=snapshot, query=dict(text=text, context=context), enabled=use_routes,
            authorize_node=authorize_node)
        by_id = {item['target']: item for item in proposed if candidate_filter(item)}
        merged = compose_suggestions([row[0] for row in base], (), list(by_id))
        result['supplemental'] = [by_id[node] for node in merged['supplemental']]
        if ledger is not None and contextual_query is not None:
            result['contextual_evidence'] = check_contextual_evidence(
                ledger, contextual_query, base, result['supplemental'])
        if required_sections is not None:
            from core.memory.source_evidence import verify_sections

            retrieved = {row[0] for row in base} | set(by_id)
            result['source_evidence'] = verify_sections(
                memory.conn, required_sections, section_references,
                authorize=lambda ref: (not require_retrieved_sections or ref.node in retrieved)
                and section_filter(ref))
            decision = result.get('contextual_evidence')
            result['evidence_ready'] = (result['source_evidence']['status'] == 'complete'
                                        and (decision is None or decision['status'] == 'resolved'))
    return result


def check_contextual_evidence(ledger, contextual_query, base, supplemental):
    """Assess a caller-declared current definition without altering either list."""
    from core.contextual.selector import Candidate, select

    candidates = {}
    for row in base:
        candidates.setdefault(row[0], Candidate(row[0], row[4]))
    for item in supplemental:
        candidates.setdefault(item['target'], Candidate(item['target'], 0.0))
    decision = select(ledger, contextual_query, candidates.values())
    return dict(status=decision.status, winner=decision.winner, claims=decision.claims,
                superseded=decision.superseded, missing_nodes=decision.missing_nodes)
