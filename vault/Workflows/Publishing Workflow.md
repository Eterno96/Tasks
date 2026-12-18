---
type: workflow
updated: 2026-12-18
---
# Publishing workflow (human + agent)
1. Agent: manifest from [[Episode Production]]; `check` → `plan` → dry-run `upload`.
2. Human: says go for a **private** live upload (`STUDIO_PUBLISHER_LIVE=1 … upload --live`).
3. Human: reviews in YouTube Studio (visuals, Content ID/claims, disclosure toggle, audience).
4. Human: `approve` in a terminal. 5. `promote --live` (human or agent at human's request).
6. Agent: `calendar`, analytics ingest at +24h/+7d, update [[Episode Production]] learnings.
First-ever live run checklist: OAuth client created (Desktop), consent screen in Testing with you as test user, channel verified, one throwaway private upload, check quota page, delete the test video.
