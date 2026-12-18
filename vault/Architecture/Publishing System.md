---
type: architecture
updated: 2026-12-18
---
# Publishing system
```
manifest.json ─► prepare ─► checks (video/rights/disclosure/audience/metadata/schedule)
                    │         └► metadata builder (title ≤100, desc ≤5000B, tags ≤500, ≤3 hashtags, disclosure line)
                    ├► content_hash = sha256(video bytes + metadata + audience + disclosure + schedule)
                    └► duplicate guard (history.jsonl: hash | episode+variant | title)
upload  (always private; dry-run unless --live + env) ─► history.jsonl "uploaded"
human reviews private video in platform UI
approve (TTY, typed phrase, signed, hash-bound) ─► approvals.jsonl
promote (requires: recorded upload, same hash, valid approval) ─► history.jsonl "promoted"
analytics ingest/report ─► snapshots.jsonl ─► Analytics/Dashboard.md ;  calendar ─► Publishing/Calendar.md
```
Code: `publisher/src/studio_publisher/` (`checks.py`, `metadata.py`, `ledger.py`, `approval.py`, `pipeline.py`, `adapters/`). Add a platform: subclass `PlatformAdapter`, register in `adapters/__init__.py`, add a test.
Verified by dry run: 17 unit tests + CLI end-to-end on a synthetic clip. **Not verified:** any live API call.
Rights caveat: Content ID cannot be pre-checked; the tool enforces declared licenses/proofs and reads claim state after upload.
