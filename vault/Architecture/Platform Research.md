---
type: research
researched: 2026-12-18
---
# Platform research (dated; re-verify before live use)
## YouTube Data API v3
- `videos.insert` supports `status.containsSyntheticMedia` (AI disclosure), `selfDeclaredMadeForKids`, `privacyStatus`, `publishAt` (needs private). [insert reference](https://developers.google.com/youtube/v3/docs/videos/insert)
- **Private lock:** unaudited API projects created after 2020-07-28 upload as private; getting public requires an audit. One doc version disagrees — confirm. [quota & audits](https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits)
- **Quota cost of upload: disputed** (1,600 historically; a 2026 third-party post claims 1). [cost table](https://developers.google.com/youtube/v3/determine_quota_cost) — check the live table.
- **Shorts:** no API flag; square/vertical ≤ 3 min auto-classified (cutoff date differs by source). [help](https://support.google.com/youtube/answer/15424877)
- OAuth scopes used: `youtube.upload`, `youtube` (needed for `videos.update`), `yt-analytics.readonly` — least-privilege review pending.
- Content ID: no pre-check API.
## TikTok Content Posting API
- Unaudited clients: private-only posting, ~5 users/24h; audit lifts it. [guidelines](https://developers.tiktok.com/doc/content-sharing-guidelines)
- `is_aigc` documented for photo posts; video endpoint not confirmed in research. [direct post](https://developers.tiktok.com/doc/content-posting-api-reference-direct-post)
## Instagram Graph API (Reels)
- Two steps: create container (`media_type=REELS`, `video_url`) then `/media_publish`; ≤100 API posts/24h; resumable upload host `rupload.facebook.com`; no private state. [docs](https://developers.facebook.com/docs/instagram-platform/content-publishing/)
## Existing infrastructure found
- Connected **Higgsfield MCP** (generation + `tiktok_*` publishing tools, `virality_predictor`, `video_analysis_*`) — reuse for generation and TikTok before building anything.
- `ffmpeg`/`ffprobe` present locally — used for quality checks.
