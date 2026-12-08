MemoryBioRAG 1.6.0 — Reliable Stable-Channel Updates Across Unsynced Databases

MemoryBioRAG 1.6.0 fixes a Stable-channel update edge case where pending local database synchronization could block remote release-policy validation.

## Highlights of 1.6.0

- **Stable Update Policy Resolution Fix:** `core/updater.py` now invokes `UpdateChecker.check_once(check_db_sync=False)` when resolving Stable releases, ensuring `db_sync_required` on a fresh or restored database never blocks `biorag update` from fetching the approved `MemoryBioRAG-Stable` tag (`core.lifecycle` synchronizes the database during the update).

## Installation & Quick Start

```bash
git clone --branch v1.6 https://github.com/dennysjmarquez/MemoryBioRAG-Stable.git
cd MemoryBioRAG-Stable
python3 install.py
```

## Quick Verification

```bash
python3 biorag.py update --dry-run
```

## Distribution Note

This release is published under the stable distribution channel: tag `v1.6` on `https://github.com/dennysjmarquez/MemoryBioRAG-Stable`.
