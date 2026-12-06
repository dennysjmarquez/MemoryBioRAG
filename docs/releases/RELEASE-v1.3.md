MemoryBioRAG 1.3.0 — Dual Associative Neurons, Contextual Corrections Ledger, and Lifecycle Hardening

MemoryBioRAG 1.3.0 introduces dual neural scoring for synaptic birth weights and Channel-2 neighbor ranking, non-destructive contextual fact replacements, and unified database lifecycle, backup, and schema-compatibility hardening.

Highlights of 1.3.0

- Associative Birth-Weight Neuron (`core/neurona_asociativa.py`): Assigns initial synaptic weights for automatic co-occurrence and synonym associations during memory consolidation while leaving manual agent-created links untouched (configurable via `BIORAG_NEURONA_ASOCIATIVA`).
- Frozen C3 Channel-2 Ranking Neuron (`core/memory/anchor_c2.py`): Provides deterministic associative-neighbor ordering (`BIORAG_CANAL2_MODO=ancla_c3`) backed by checksum-verified frozen model assets (`pesos_congelados_ciclo3.json`, `rareza_EV.json`) with explicit error reporting instead of silent fallback.
- Contextual Corrections & Ledger (`ctx_*`): Added `core/contextual/` and local `stdio` MCP/CLI tools (`registrar_correccion`, `revisar_correccion`, `confirmar_correccion`, and `biorag correcciones`) to propose, review, and atomically approve fact replacements without erasing historical memories or altering associative weights.
- Lifecycle, Backup & Recovery Hardening: Unified post-install/post-update preparation in `core/lifecycle.py` with additive schema migrations (`user_version` tracking), verified SQLite Backup API snapshots (`core/database_backup.py`), cooperative database access leases (`core/database_access.py`), and `core/updater.py` / `core/recovery.py` rollback tooling.
- MCP Resilience & Schema Guard: Enforced explicit schema-version checks (`SCHEMA_NEWER_THAN_CODE`) on incompatible databases, preserved retry handling when maintenance begins mid-request, and ranked the MCP tool catalog by daily agent utility.
- CLI Help & Zero-Side-Effect Entry Points: Added `core/cli.py`, `core/cli_help.py`, and `core/cli_notes.py` so `--help`, `help <command>`, and argument errors run without opening databases or importing NLP dependencies.

Requirements

- Python >= 3.11, < 3.13
- SQLite with FTS5 (bundled with standard Python builds)
- Runtime dependencies pinned in `requirements.txt` (`numpy`, `pydantic`, `nltk`, `mcp`, `python-dotenv`, `fastapi`, `uvicorn`, `psutil`)

Installation & Quick Start

```bash
# Clone the stable repository
git clone https://github.com/dennysjmarquez/MemoryBioRAG-Stable.git
cd MemoryBioRAG-Stable

# Run the automated installer
python3 install.py
```

Distribution Note

This release is published under the stable distribution channel: tag `v1.3` on `https://github.com/dennysjmarquez/MemoryBioRAG-Stable`.
