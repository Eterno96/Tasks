---
name: publish-short
description: Publish a short video to YouTube Shorts through the studio-publisher CLI — checks, dry-run plan, private upload, human approval, promotion. Use for any upload, scheduling, or release question.
---
# Publish a Short (agents stop at step 4)
All commands: `PYTHONPATH=publisher/src python3 -m studio_publisher.cli <cmd> <manifest>`.
1. `check` — video quality, rights, disclosure, audience, metadata. Fix every ERROR.
2. `plan` — prints the exact API request, hashes, duplicate matches. Read it.
3. `upload` (no flags) — dry run. Show the user the output.
4. Live private upload only if the user explicitly asks this session: `STUDIO_PUBLISHER_LIVE=1 ... upload --live`. Then **stop**: tell the user to review the private video in YouTube Studio.
5. Human only: `approve <manifest>` (interactive terminal, typed phrase). Agents never run, script, or work around this.
6. `promote --live` flips to public only with a valid approval for the exact current content hash. Do it only if the user asks.
7. `calendar`, `analytics ingest --file x.json` / `analytics report` refresh generated vault notes.
Duplicates are blocked by video hash, episode+variant and title; `--force-duplicate "reason"` only with the user's stated reason.
