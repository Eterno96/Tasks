# AGENTS.md — shared instructions for Claude Code and OpenAI Codex

This file is the single source of truth for both agents. `CLAUDE.md` only imports it. Edit here, never fork the rules.

> **Note 2026-12-19:** the production studio is the separate private repo `Eterno96/ai-generation-studio`; its rules take precedence over this file. This repo is a staging area. Do not copy that repo's content here.

## What this repo is
- `vault/` — Obsidian vault = the persistent production knowledge base (open `vault/` in Obsidian).
- `publisher/` — `studio-publisher`, a dry-run-first publishing CLI (YouTube Shorts first).
- `.agents/skills/` — reusable skills for both agents (`.claude/skills` is a symlink to it).
- Top-level `article*`, `next-article.js`, `fisherman game/` are unrelated legacy exercises: do not touch.

## Read first, write once
1. Start every task by reading `vault/00 Index.md`, then the notes it links for your task.
2. Search the vault before creating anything. Extend an existing note instead of duplicating it.
3. Record durable decisions as ADRs in `vault/Decisions/` (next free number). Record open gaps in `vault/Open Questions.md`.
4. Notes use the templates in each folder (`_Template.md`), YAML frontmatter, and `[[wikilinks]]`. One fact lives in one place; link to it.

## Hard safety rules (both agents)
- **Never publish publicly.** Uploads are private. Only a human can run `studio-publisher approve`; agents must not try to bypass it, edit `approvals.jsonl`, or read `~/.config/studio-publisher/`.
- **Dry run first.** Do not pass `--live` or set `STUDIO_PUBLISHER_LIVE=1` unless the user explicitly asks in this session for that specific action.
- **No spending** (paid generation, GPU rental, ads, API quota extensions) without the user's explicit go-ahead naming the amount or scope.
- **Never commit** credentials, OAuth tokens, `client_secret*.json`, `.env`, private media, or model weights. Run `python3 scripts/hygiene_check.py` before committing; `scripts/install-hooks.sh` installs it as a pre-commit hook.
- Media lives in `media/` (gitignored) or external storage; the vault stores manifests, hashes and links only.
- Do not invent facts about characters, episodes or analytics. If it isn't in the vault, ask or mark it `status: unknown`.
- Report uncertainty about platform API behaviour in `vault/Architecture/Platform-Research.md` with a date and source.

## Commands
```
python3 -m unittest discover -s publisher/tests          # tests (needs ffmpeg)
PYTHONPATH=publisher/src python3 -m studio_publisher.cli check|plan|upload vault/Publishing/releases/<id>.json
scripts/make-sample-video.sh                              # synthetic clip for dry runs
python3 scripts/hygiene_check.py                          # secrets/media/weights guard
```

## Skills (`.agents/skills/<name>/SKILL.md`)
- `studio-knowledge` — how to read/write the vault without duplication.
- `episode-pipeline` — idea → script → prompts → assets → release manifest.
- `publish-short` — check → plan → private upload → human review → approve → promote.

## Working agreements
- Branch per task; small commits; never push to the default branch directly.
- Update the vault in the same commit as the change it documents.
- Codex onboarding: `vault/Workflows/Codex Onboarding.md`.
