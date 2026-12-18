---
type: workflow
updated: 2026-12-18
---
# Importing the existing studio repo / vault (no duplication)
1. Do NOT copy blindly. Inventory the old vault: `find OLD -name '*.md' | sort`.
2. Map each old note to a folder here (Characters/Episodes/Scripts/Prompts/Assets/Workflows/Architecture/Decisions). Same fact twice → keep the richer note, link the other.
3. Copy (not move) notes in; keep filenames so existing `[[links]]` survive; add frontmatter `type/status/updated`.
4. Old `AGENTS.md`/`CLAUDE.md` content: merge rules into root `AGENTS.md`, delete duplicates, note the merge in a new ADR.
5. Move any media/weights/credentials out; run `python3 scripts/hygiene_check.py`.
6. Update [[00 Index]] states and close item 1 in [[Open Questions]].
Fastest path: tell an agent "import <path> following Importing Existing Knowledge" in a session that has the old repo attached.
