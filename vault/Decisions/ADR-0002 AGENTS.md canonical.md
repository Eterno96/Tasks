---
type: adr
status: accepted
date: 2026-12-18
---
# ADR-0002 `AGENTS.md` is canonical; `CLAUDE.md` imports it; skills live in `.agents/skills`
**Decision:** Rules in `AGENTS.md` (Codex reads it natively). `CLAUDE.md` = `@AGENTS.md` + Claude-only notes. Skills in `.agents/skills/`, symlinked at `.claude/skills`.
**Consequences:** One edit point. **Risks:** symlinks break on Windows checkouts without developer mode (fallback: copy script); Codex skill discovery path should be confirmed in the installed Codex version (see [[Codex Onboarding]]).
