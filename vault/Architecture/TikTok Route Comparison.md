---
type: research
researched: 2026-12-19
method: read-only. Tool contracts read; `tiktok_accounts` called and returned no accounts. Nothing connected, prepared, posted or spent.
---
# TikTok: Higgsfield MCP route vs direct official API
Higgsfield tools seen: `tiktok_accounts`, `tiktok_connect`, `tiktok_reconnect`, `tiktok_prepare_publish`, `tiktok_publish_status`, `tiktok_music_trending`, `tiktok_music_tune`. **No TikTok account is connected**, so everything below is from tool contracts and public docs, not a live test.

| | Higgsfield MCP route | Direct official Content Posting API |
|---|---|---|
| TikTok token held by | Higgsfield | us (own app) |
| Setup | `tiktok_connect` OAuth link, user clicks | developer app + review + **audit** for public posting; unaudited = private only, ~5 users/24h |
| Human approval | **built in**: `prepare_publish` opens a publish form the user submits; contract says the agent must not publish itself | we build it (our approval gate) |
| Media | must be a **Higgsfield-hosted URL** → master must be uploaded to Higgsfield | local `FILE_UPLOAD`, or `PULL_FROM_URL` from a verified domain |
| Modes / privacy | `DIRECT_POST` or `UPLOAD_TO_DRAFT`; includes `SELF_ONLY` | same, subject to audit state |
| AI label | `is_aigc` prefill, confirmed in form | AI flag on post info (video shape unconfirmed) |
| Limits | MP4/WebM/MOV ≤1 GB, 3–600 s, ≥360 px, 23–60 fps; title ≤150, description ≤4000 | similar; verify |
| Music | Commercial Music Library browse/tune (DIRECT_POST only) | verify |
| Analytics | **none** (`publish_status` only) | Display API video stats: verify scopes |
| Scheduling | none seen | none in API |
| Data exposure | master leaves the local machine | stays local |
| Spend | unknown whether any call consumes credits | free API; engineering cost |

**Recommendation [Likely]:**
1. Start with Higgsfield as a *human-in-the-loop handoff*: our tool prepares caption, disclosure and checks and records the outcome; the owner submits the form in a chat client, `SELF_ONLY` first. Each publish needs explicit approval to upload that one master.
2. Only if TikTok becomes a primary channel, register an own app and start the audit; unaudited private testing is free and can begin immediately.
3. Do not build a live TikTok adapter before step 1 proves worthwhile.

**Unknowns needing one owner-approved test:** does `prepare_publish` consume credits? does the hosted upload persist or get indexed? can a `SELF_ONLY` direct post be reached from Claude Code (needs MCP Apps support)?
