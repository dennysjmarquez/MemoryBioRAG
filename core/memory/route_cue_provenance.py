"""Offline provenance contract; no storage, offers, or route mutations."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class VisibleResult:
    """Snapshot of actual outbound text, supplied by trusted server code."""
    session: str
    search_ref: str
    ordinal: int
    result_id: str
    text: str


@dataclass(frozen=True)
class UsedClue:
    search_ref: str
    result_id: str
    excerpt: str


def verify_intermediate(
    visible: VisibleResult,
    declared: UsedClue,
    *,
    session: str,
    miss_ordinal: int,
    recovery_ordinal: int,
    confirmed_destination: str,
) -> UsedClue | None:
    """Verify visibility, not causality. Caller owns ordering and receipts."""
    if not session or not confirmed_destination or visible.session != session:
        return None
    if not miss_ordinal < visible.ordinal < recovery_ordinal:
        return None
    if not visible.search_ref or not visible.result_id:
        return None
    if (declared.search_ref, declared.result_id) != (visible.search_ref, visible.result_id):
        return None
    if visible.result_id == confirmed_destination:
        return None
    raw = declared.excerpt
    if not raw or len(raw) > 240:
        return None
    normalize = lambda text: ' '.join(text.casefold().split())
    excerpt = normalize(raw)
    if not excerpt or not re.search(r'(?<!\w)' + re.escape(excerpt) + r'(?!\w)', normalize(visible.text)):
        return None
    return declared


class OutboundClues:
    """Bounded server-owned snapshots; caller serializes with the route lock."""

    def __init__(self):
        self._ordinal = 0
        self._frames = {}

    def capture(self, session, ref, payload):
        self._ordinal += 1
        texts = tuple(
            (item['concepto'], item['contenido'][:4096])
            for item in payload.get('resultados', ())[:64]
            if isinstance(item, dict) and isinstance(item.get('concepto'), str)
            and isinstance(item.get('contenido'), str)
        )
        self._frames[ref] = (session, self._ordinal, texts)

    def retain(self, live_refs):
        for ref in tuple(self._frames):
            if ref not in live_refs:
                del self._frames[ref]

    def verify(self, session, miss_ref, recovery_ref, destination, declared):
        miss = self._frames.get(miss_ref)
        middle = self._frames.get(declared.search_ref)
        recovery = self._frames.get(recovery_ref)
        if any(frame is None or frame[0] != session for frame in (miss, middle, recovery)):
            return None
        for result_id, text in middle[2]:
            if result_id == declared.result_id:
                verified = verify_intermediate(
                    VisibleResult(session, declared.search_ref, middle[1], result_id, text),
                    declared, session=session, miss_ordinal=miss[1],
                    recovery_ordinal=recovery[1], confirmed_destination=destination,
                )
                if verified is not None:
                    return verified
        return None
