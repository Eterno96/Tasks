---
name: studio-knowledge
description: Read and update the studio knowledge base (Obsidian vault in vault/) without duplicating notes. Use before answering questions about characters, episodes, scripts, prompts, assets, workflows, decisions, calendar or analytics, and whenever new durable knowledge appears.
---
# Studio knowledge base
1. Open `vault/00 Index.md`; follow links to the relevant folder.
2. Search first: `grep -ril "<term>" vault/` (case-insensitive). If a note exists, edit it.
3. New note: copy `vault/<Folder>/_Template.md`, fill frontmatter (`type`, `status`, `updated`), link related notes with `[[wikilinks]]`, add it to the folder's index line in `00 Index.md`.
4. Decisions → `vault/Decisions/ADR-NNNN-title.md` (context, decision, consequences, risks). Unknowns → `vault/Open Questions.md`.
5. Generated notes (`Publishing/Calendar.md`, `Analytics/Dashboard.md`) are overwritten by the CLI: never hand-edit; `*.jsonl` are append-only.
6. Never put secrets or media in the vault; reference media by path/hash in `Assets/`.
