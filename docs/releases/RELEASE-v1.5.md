MemoryBioRAG 1.5.0 — Automatic Update Channel Detection, Stable Updater Fixes, and Clearer Assistant Guidance

MemoryBioRAG 1.5.0 fixes Stable-channel updates in the CLI and MCP planner, adds automatic channel detection, and improves update guidance so non-technical users can review and apply updates smoothly.

## Highlights of 1.5.0

- **Automatic Channel Detection (`detect_channel`):** Both `biorag update` and the MCP `planificar_actualizacion_sistema` tool now auto-detect `stable` vs `dev` from the installed repository (`BIORAG_CHANNEL` override, `git remote`, or `update_policy.json`) instead of defaulting to `dev`.
- **Stable Channel Update Fixes:** `core/updater.py` now validates the Stable policy explicitly (`channel="stable"`), fetches approved tags from `MemoryBioRAG-Stable.git`, and reports a clear `CHANNEL_MISMATCH` error if `--channel stable` is invoked on a development checkout.
- **PEP 668 Python Compatibility:** `_run_pip_install` automatically retries with `--break-system-packages` when `pip install .` encounters `externally-managed-environment` outside a virtual environment.
- **Actionable Update Notices & Preview Guidance:** Update alerts now instruct AI assistants to call `planificar_actualizacion_sistema()`, explain what will change in plain language, and ask for explicit confirmation before running `apply_command` or `biorag update`. `planificar_actualizacion_sistema()` also returns `detected_channel`, `preview_command` (`--dry-run`), and `agent_guidance`.

## Installation & Quick Start

```bash
git clone --branch v1.5 https://github.com/dennysjmarquez/MemoryBioRAG-Stable.git
cd MemoryBioRAG-Stable
python3 install.py
```

## Quick Verification

```bash
python3 biorag.py update --dry-run
```

## Distribution Note

This release is published under the stable distribution channel: tag `v1.5` on `https://github.com/dennysjmarquez/MemoryBioRAG-Stable`.
