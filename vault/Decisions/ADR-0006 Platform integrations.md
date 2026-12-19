---
type: adr
status: proposed
date: 2026-12-18
---
# ADR-0006 Platform integration order
1. **YouTube Shorts** — official Data API (implemented, dry-run verified).
2. **TikTok** — *proposed:* reuse the already-connected Higgsfield MCP `tiktok_connect / tiktok_prepare_publish / tiktok_publish_status` instead of registering our own TikTok developer app and passing an audit. Read-only comparison done 2026-12-19: see [[TikTok Route Comparison]] (human-submitted form is a plus; Higgsfield-hosted media only; no analytics). Remaining unknowns need one owner-approved test. Original text: needs a spike to confirm it supports private/self-only posting and AI-content labelling. Own-app fallback documented in [[Platform Research]].
3. **Instagram Reels** — Graph API; requires Business/Creator account, Meta app, public video URL, and has no private state, so the approval gate must precede `media_publish`.
