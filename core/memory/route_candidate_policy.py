"""Pure decision policy for a route candidate; callers own atomic persistence."""
from dataclasses import dataclass
from typing import Callable, Literal

Verdict = Literal['confirmar', 'descartar']


@dataclass(frozen=True)
class CandidateScope:
    memory: str
    connection: str
    episode: str


@dataclass(frozen=True)
class CandidateState:
    scope: CandidateScope
    expires_at: float
    stamp: str
    verdict: Verdict | None = None


def decide_verdict(
    *, enabled: bool, candidate: CandidateState | None, scope: CandidateScope,
    now: float, verdict: object, active_stamp: Callable[[], str | None],
) -> str:
    """Return a decision only. Check and persist within one database transaction."""
    if not enabled or candidate is None or candidate.scope != scope or now >= candidate.expires_at:
        return 'no_disponible'
    if not isinstance(verdict, str) or verdict not in ('confirmar', 'descartar'):
        return 'veredicto_invalido'
    if candidate.verdict is not None:
        return 'ya_registrado' if candidate.verdict == verdict else 'conflicto'
    if active_stamp() != candidate.stamp:
        return 'no_disponible'
    return 'registrar'
