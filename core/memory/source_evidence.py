"""Explicit, bounded reopening of source passages for the shadow adapter."""
from dataclasses import dataclass
import hashlib

MAX_REQUIREMENTS = 8
MAX_SECTION_CHARS = 4096


def section_digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class SectionRef:
    requirement: str
    node: str
    source_id: int
    start: int  # Zero-based character offset, not a byte offset.
    length: int
    sha256: str


def verify_sections(connection, requirements, references, *, authorize):
    """Open only explicit, authorized references; don't infer missing obligations.

    Authorization receives the reference before any source lookup. A reference
    is evidence only if it still names the same source row and exact excerpt.
    """
    requirements, references = tuple(requirements), tuple(references)
    if (not 1 <= len(requirements) <= MAX_REQUIREMENTS or len(references) > MAX_REQUIREMENTS
            or any(not isinstance(r, str) or not r.strip() for r in requirements)
            or len(set(requirements)) != len(requirements)):
        raise ValueError('Expected 1–8 distinct required sections and at most 8 references')
    by_key = {}
    for ref in references:
        if (ref.requirement not in requirements or ref.requirement in by_key
                or ref.source_id <= 0 or ref.start < 0 or not 1 <= ref.length <= MAX_SECTION_CHARS
                or len(ref.sha256) != 64):
            raise ValueError('Invalid or duplicate section reference')
        by_key[ref.requirement] = ref
    verified, unavailable = [], []
    reads = 0
    for requirement in requirements:
        ref = by_key.get(requirement)
        if ref is None or not authorize(ref):
            unavailable.append(requirement)
            continue
        reads += 1
        row = connection.execute('''SELECT substr(contenido, ?, ?) FROM largo_plazo
                                   WHERE id=? AND concepto=? AND estado='activo' ''',
                                 (ref.start + 1, ref.length, ref.source_id, ref.node)).fetchone()
        if (row is None or not isinstance(row[0], str) or len(row[0]) != ref.length
                or section_digest(row[0]) != ref.sha256):
            unavailable.append(requirement)
            continue
        verified.append(dict(requirement=requirement, node=ref.node, source_id=ref.source_id,
                             start=ref.start, length=ref.length, sha256=ref.sha256, text=row[0]))
    return dict(status='incomplete' if unavailable else 'complete', verified=verified,
                missing=unavailable, source_reads=reads)
