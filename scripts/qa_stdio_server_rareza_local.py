#!/usr/bin/env python3
"""Servidor FastMCP real por stdio para el experimento de rareza local (DEV, en sombra).

Igual que `qa_stdio_server_intuicion.py` (BIORAG_PATH obligatoriamente dentro de BIORAG_QA_TEMP_ROOT, reloj fijo),
más un único cambio dentro de ESTE proceso: `core.memory.anchor_c2.rank` se envuelve según BIORAG_QA_RAREZA:

  congelada  → el `rank` original (A0, C3 de producción)
  local      → `rareza_local_c3.rank_local` (A1)

Ambos brazos pasan por el mismo envoltorio, que anota cada llamada y cada fallo en BIORAG_QA_RAREZA_LOG (jsonl).
Así una excepción que el motor taparía con el orden histórico queda registrada y el arnés la detecta. `core/` no
se modifica.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def main() -> int:
    db_path = Path(os.environ["BIORAG_PATH"]).resolve()
    temp_root = Path(os.environ["BIORAG_QA_TEMP_ROOT"]).resolve()
    try:
        db_path.relative_to(temp_root)
    except ValueError as exc:
        raise SystemExit("Guardrail: BIORAG_PATH está fuera del temporal QA") from exc
    brazo = os.environ["BIORAG_QA_RAREZA"]
    log = Path(os.environ["BIORAG_QA_RAREZA_LOG"]).resolve()
    log.relative_to(temp_root)

    fixed_time = float(os.environ.get("BIORAG_QA_RELOJ_FIJO", "1793059200.0"))
    time.time = lambda: fixed_time

    from core.memory import anchor_c2
    import rareza_local_c3 as RL

    original = anchor_c2.rank
    cache = RL.CacheRarezaLocal()
    if brazo == "congelada":
        elegido = original
    elif brazo == "local":
        def elegido(cursor, root, pool, **kw):
            return RL.rank_local(cursor, root, pool, cache=cache)
    else:
        raise SystemExit(f"BIORAG_QA_RAREZA desconocido: {brazo}")

    def envoltorio(cursor, root, pool, **kw):
        try:
            out = elegido(cursor, root, pool, **kw)
            evento = dict(brazo=brazo, raiz=root, n=len(pool), ok=True)
            return out
        except Exception as exc:  # se registra y se relanza: el motor caerá al histórico, el arnés lo verá
            evento = dict(brazo=brazo, raiz=root, n=len(pool), ok=False, error=repr(exc)[:300])
            raise
        finally:
            with log.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(evento, ensure_ascii=False) + "\n")

    anchor_c2.rank = envoltorio

    from core.mcp_server.server import _build_server, _proteger_canal_stdio

    _proteger_canal_stdio()
    app = _build_server()
    app.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
