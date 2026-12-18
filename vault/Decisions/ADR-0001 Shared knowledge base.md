---
type: adr
status: accepted
date: 2026-12-18
---
# ADR-0001 One git-synced Obsidian vault is the shared knowledge base
**Context:** Claude Code and Codex forget between sessions; Claude auto-memory is per-user and invisible to Codex.
**Decision:** Plain-markdown Obsidian vault in `vault/`, synced via private GitHub. Both agents read `vault/00 Index.md` first. Media and weights excluded (`.gitignore`, `scripts/hygiene_check.py`).
**Alternatives:** Obsidian Sync/iCloud (no history, agent-unfriendly); Notion (closed, API-gated); per-agent memory (not shared).
**Consequences:** Everything diffable and reviewable. **Risks:** merge conflicts on notes (mitigate: small commits, append-only jsonl with `merge=union`); repo must stay private — notes may contain business plans; vault grows slowly stale unless agents update it in the same commit as changes.
