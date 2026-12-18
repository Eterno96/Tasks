---
type: adr
status: accepted
date: 2026-12-18
---
# ADR-0005 Public release needs a typed, content-bound, signed human approval
**Decision:** upload is always private. `promote` (and `publish_at` scheduling, which is a public release) requires an approval created in an interactive TTY by typing `PUBLISH <release_id>`, HMAC-signed with a key in `~/.config/studio-publisher/`, bound to the content hash (video bytes + metadata + audience + disclosure + schedule), valid 7 days. Any change after review invalidates it.
**Risks (honest):** protects against accidental/scripted agent publishing, not a hostile process under the same OS user (it can read the key). Real hard stop: don't give agents a machine holding the OAuth token — keep live credentials only on the human's machine.
