---
name: biorag-memory
description: Use BioRAG's persistent local memory through its configured MCP server or command-line interface when prior user or project context is relevant.
---

# BioRAG Memory Skill

## Purpose

BioRAG provides persistent, local memory tools to an AI agent. The host agent remains responsible for reasoning and composing the answer; BioRAG stores and retrieves context.

## Operating rules

1. Search memory when a request depends on earlier project decisions, durable facts, or user preferences and BioRAG is available.
2. Treat retrieved records as evidence, not as unquestionable truth. Check dates and conflicts, and tell the user when the memory is missing or ambiguous.
3. Store information only when the user asks or clearly approves a durable update. Do not save credentials, tokens, passwords, private databases, or unrelated personal information.
4. Create associations only when the relationship is meaningful. Do not run write or consolidation operations just to satisfy a routine.
5. If BioRAG is unavailable, continue without it and do not invent a memory result.

## MCP tools

Use the server's published descriptions and schemas, not guessed parameter values.

- **Retrieve:** use `recordar` with a short query and concrete `sustantivos_clave`. If no useful result appears, reformulate or report that this search did not retrieve it. Searching can create automatic links; it is not guaranteed read-only.
- **Save:** use `aprender` for a new record. Saving is not the same as consolidation. `consolidar` can affect other pending records and links; run it only when the intended workflow calls for it.
- **Check what is current:** use `recordar` with `contexto_vigencia` when the scope and date are known. Do not treat the first result as authoritative if there is no resolved winner.
- **Record a replacement:** if evidence shows an earlier value was replaced in the same scope, use `registrar_correccion` → `revisar_correccion` → `confirmar_correccion` through authorized local stdio. Do not use `actualizar` to erase that history or write anything just to answer a question.
- **Inspect or connect:** use `introspeccion` for status and `vincular` for a meaningful relationship. Use a hub only to find a reference through alternative wording, not to change which fact is current.

- **Confirm a recovery:** if `feedback` advertises `confirmar_ruta`, set it to `true` with `util=true` when the user explicitly recognizes the recovered memory after an earlier omission for the same objective. In the same call, pass `intento_ruta` and `recuperacion_ruta` from the actual search receipts. Select the relevant attempts even if unrelated searches or full reads intervened. If a chronological receipt marked `tipo=pista` exposed the association you followed, include its reference as `pista_ruta`, never as the missed attempt. Ordinary usefulness is just feedback. Report a saved route only when the route receipt says `guardada_en_observacion`.
- **Handle a route contribution:** identify `aporte_ruta` as a route contribution. Evaluate the contribution itself with `evaluar_aporte_ruta`. If it is not the answer, continue without repeating it. Use `revocar_ruta_provisional` only for a clear contextual correction identifying an association that should not recur; the memory is preserved.

## Command-line fallback

From the cloned BioRAG repository, run `python biorag.py help` for the full command reference. The CLI includes search, write, association, listing, status, and consolidation commands. Do not put secrets or private evaluation data into example memories.

## Installation location

The installer copies this file to supported agent skill directories. The source copy remains at `skills/biorag-memory/SKILL.md` in the repository. Common installed locations include `~/.claude/skills/biorag-memory/SKILL.md`, `~/.config/opencode/skills/biorag-memory/SKILL.md`, and `~/.agents/skills/biorag-memory/SKILL.md`.

This file is an agent instruction document; copying it does not run code or grant permission to read or write memory.
