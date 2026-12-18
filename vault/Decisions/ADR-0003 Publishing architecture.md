---
type: adr
status: accepted
date: 2026-12-18
---
# ADR-0003 Adapter-based, dry-run-first publisher
**Decision:** `publisher/` Python package, stdlib-only core; platforms are adapters (`PlatformAdapter`: validate / build_request / upload / promote / fetch_analytics). YouTube uses the official Data API v3 + OAuth via lazy-imported Google client libs. Release = one JSON manifest. Dry run is the default everywhere; live needs `--live` AND `STUDIO_PUBLISHER_LIVE=1`. Uploads are structurally private (`build_request` asserts it).
**Rejected:** third-party aggregators (Ayrshare, Postiz, Blotato) — cost, an extra credential holder, less control over disclosure flags; browser automation (ToS risk).
**Risks:** the live YouTube path is untested without credentials; verify with the first private upload. Google client libs are an optional dependency (`pip install -e publisher[youtube]`).
See [[Publishing System]].
