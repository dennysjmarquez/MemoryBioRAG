MemoryBioRAG 1.4.0 — Clearer chronological recall and search guidance

This release makes chronological recall easier to interpret and helps agents change search strategy when retrieved evidence is insufficient.

## Highlights of 1.4.0

- Chronological `recordar` results include `timestamp_creado` and `fecha_legible`, both derived from the stored creation date. The selected records and their order are unchanged.
- Weak-retrieval notices distinguish a search that already ran a broad recall pass from one that did not. They suggest following new clues or using an explicit date range instead of repeating the same search or writing to memory because of a warning.

- The MCP connection now starts with concise memory guidance for agents; detailed guidance remains available.

## Installation & Quick Start

```bash
git clone --branch v1.4 https://github.com/dennysjmarquez/MemoryBioRAG-Stable.git
cd MemoryBioRAG-Stable
python3 install.py
```

## Quick Verification

```bash
python3 biorag.py help
```

This checks that the CLI displays its command reference. To verify chronological recall in a configured MCP client, call `recordar` with a date range that contains a known record, and check that both creation-date fields appear on the returned record.

## Distribution Note

This release is intended for the stable distribution channel under tag `v1.4`.
