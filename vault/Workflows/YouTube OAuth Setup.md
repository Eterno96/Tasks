---
type: workflow
status: awaiting-human   # needs the channel owner's Google account; agents cannot do these steps
updated: 2026-12-19
---
# YouTube OAuth setup (human steps, least privilege)
Agents cannot create the Google Cloud project or consent for you: no gcloud credentials exist in the agent sandbox, and consent must be given by the channel owner. Do these once on the machine that will upload.

**Scopes, three separate grants (authorize only what you need):**
| set | scopes | why |
|---|---|---|
| `publish` | `youtube.upload`, `youtube.readonly` | private upload; duplicate scan; post-upload processing/claim read |
| `analytics` | `yt-analytics.readonly` | metrics only. Skip until the first video exists |
| `manage` | `youtube` | **optional**; only for `promote` via API. Default: you flip visibility in YouTube Studio, which needs no scope |

1. console.cloud.google.com → new project `studio-publisher` (dedicated; nothing else in it).
2. APIs & Services → enable **YouTube Data API v3**.
3. Google Auth Platform → Branding (app name, your email) → Audience: **External**, publishing status *Testing*, add your Google account as **test user** → Data access: add only the `publish` scopes.
4. Clients → Create client → **Desktop app** → download JSON. Store it **outside every repo** (e.g. `%USERPROFILE%\.studio-publisher\client_secret.json`) and restrict it to your user (`icacls`). Never paste it into chat.
5. `pip install -e "publisher[youtube,keyring]"` then `studio-publisher auth youtube --client-secrets <file>`; a browser opens; pick the account/brand channel that owns the channel and approve. The token goes to the OS credential vault via `keyring` (Windows Credential Manager); fallback is a 0600 file in `~/.config/studio-publisher/`. It is never printed or committed.
6. First live run = one throwaway **private** upload (`STUDIO_PUBLISHER_LIVE=1 … upload --live`): confirm it is private, read the quota page, delete it.

**Gotchas (verify):**
- [Likely] External apps in *Testing* have refresh tokens that expire after 7 days. Re-run `auth` weekly, or move to *In production* (unverified-app warning at consent; fine for a single owner).
- [Guessing] Unaudited API projects upload as private and may not be allowed to go public even from YouTube Studio. The throwaway upload tests this; if blocked, file the YouTube API Services audit form.
- Revoke any time: myaccount.google.com → Security → third-party access.
