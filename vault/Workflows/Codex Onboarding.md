---
type: workflow
updated: 2026-12-18
---
# Joining with OpenAI Codex
1. Clone the private repo (same GitHub account/org, SSH or `gh auth login`). Create a branch; never work on the default branch.
2. Codex reads `AGENTS.md` automatically from the repo root — nothing to configure. It is the same file Claude uses.
3. Skills: `.agents/skills/*/SKILL.md`. Recent Codex versions discover repo skills there; **verify in your installed version** (`codex` → `/skills` or equivalent). If not listed, tell Codex: "read .agents/skills/<name>/SKILL.md and follow it".
4. Python: `python3 -m venv .venv && . .venv/bin/activate && pip install -e "publisher[youtube]"`; needs `ffmpeg`.
5. Secrets: **do not** give Codex the YouTube OAuth token or approval key. They live in `~/.config/studio-publisher/` on the human's machine only. Codex works in dry-run.
6. MCP tools (e.g. Higgsfield) are configured per-agent: add them to Codex separately (`codex mcp add …` / `~/.codex/config.toml`); they are not shared through git.
7. Sandbox: let Codex run with network off for dry runs; the dry-run path needs none.
8. Before every commit: `python3 scripts/hygiene_check.py`. Update the vault in the same commit.
9. Conflicts between agents: `git pull --rebase` before work; ledgers merge by union.
