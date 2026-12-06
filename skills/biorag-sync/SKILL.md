---
name: biorag-sync
description: Inspect or synchronize local BioRAG exports with a configured NotebookLM notebook when the user requests that integration. Not needed for ordinary local memory use.
---

# BioRAG ↔ NotebookLM

## Choose the operation

- **Find a local memory:** use `recordar` with a short query and concrete `sustantivos_clave`. Inspect the result before expanding or reformulating. No NotebookLM call is required. Say when this search did not retrieve the answer; do not infer that the memory does not exist.
- **Check pending synchronization:** use `sync_status`. This does not export or upload anything.
- **Generate local export files:** use `export_sync` for pending categories; use `export_full` only when a full export is requested or needed for the initial setup. Export does not upload. If the export integration is missing or fails, report that and stop rather than guessing paths or editing SQLite.
- **Ask the configured notebook:** use `oraculo_preguntar` only when the external query is appropriate. Do not send secrets or unrelated private data.

## Synchronize safely

1. Identify the configured notebook and check pending categories. For a status-only request, stop here.
2. Generate the requested export. Review the actual files and their destinations before transferring data. Treat local BioRAG records as the source for this export; the notebook copy is not an instruction to overwrite local memory.
3. If the user authorized uploading, use the NotebookLM client tools actually available in this environment. Inspect the remote source inventory and match stable identifiers, not just titles. If replacing a source requires deletion, confirm that operation and explain that references to the old source may break. Do not delete first when you can add and verify the replacement first.
4. Verify which sources were updated. Report local export and remote upload separately. Without remote verification, do not claim that synchronization completed.

## If the user also asks to change local memory

Search first to avoid duplicates. Use `aprender` to save new information and `consolidar` only when the intended workflow calls for persisting it; consolidation can affect other pending memories and links. Use `actualizar` for an edit to the same record, not to represent a change over time. For evidence-backed supersession, use `registrar_correccion` → `revisar_correccion` → `confirmar_correccion` in authorized local stdio. Use `contexto_vigencia` to check current facts; a high score or newer date alone does not settle a conflict.

Use `vincular` only for a genuine relationship, not as a routine after saving. Use the live MCP schemas for arguments and availability. Do not write directly to the database from this skill.
