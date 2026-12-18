@AGENTS.md

# Claude Code specifics
- Skills are discovered via `.claude/skills` (symlink to `.agents/skills`). Do not duplicate skill files.
- Claude's auto-memory is per-user and not shared; anything the team (including Codex) must know goes in `vault/`.
