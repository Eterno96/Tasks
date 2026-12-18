---
type: adr
status: accepted
date: 2026-12-18
---
# ADR-0004 Git-committed JSONL ledger instead of SQLite
**Decision:** `Publishing/history.jsonl`, `Publishing/approvals.jsonl`, `Analytics/snapshots.jsonl` are append-only, committed, `merge=union`.
**Why:** duplicate protection must work across machines/agents; SQLite is binary, unmergeable, and per-machine.
**Risks:** two machines uploading before syncing can still double-upload (mitigation: live mode also scans the channel's recent uploads; pull before uploading); ledger is only as honest as the tool that wrote it; fine up to thousands of rows, then migrate to SQLite export.
