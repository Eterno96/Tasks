# studio-publisher

Dry-run-first publishing for short video. YouTube Shorts via the official Data API v3 + OAuth; TikTok/Instagram are stub adapters.

```
pip install -e "publisher[youtube]"     # google libs only needed for live calls
scripts/make-sample-video.sh
export PYTHONPATH=publisher/src
python3 -m studio_publisher.cli check  vault/Publishing/releases/EXAMPLE-yt-short.json
python3 -m studio_publisher.cli plan   vault/Publishing/releases/EXAMPLE-yt-short.json
python3 -m studio_publisher.cli upload vault/Publishing/releases/EXAMPLE-yt-short.json   # dry run
```

## Guarantees
- Uploads are private by construction. Public = separate `approve` (human, TTY) + `promote`.
- Live needs `--live` **and** `STUDIO_PUBLISHER_LIVE=1`. Dry runs write nothing.
- Blocks: failed checks, duplicate (hash / episode+variant / title), stale approval (content changed), explicit audience/AI-disclosure missing.

## Manifest (`vault/Publishing/releases/*.json`)
See `EXAMPLE-yt-short.json`. Required: `release_id, episode_id, platform, video, episode_title`, plus explicit `audience.made_for_kids`, `ai_disclosure.synthetic`, and declared `assets` with licenses.

## Live setup (human, once)
1. Google Cloud project → enable YouTube Data API v3 + YouTube Analytics API → OAuth consent screen (Testing, add yourself) → OAuth client "Desktop app" → download JSON to a path **outside the repo**.
2. `pip install -e "publisher[youtube]"`; `studio-publisher auth youtube --client-secrets <file>` (token → `~/.config/studio-publisher/`).
3. First run: one throwaway private upload; check quota page; see `vault/Workflows/Publishing Workflow.md`.
Status: live path **untested** (no credentials existed when written).

## Tests
`python3 -m unittest discover -s publisher/tests` (needs ffmpeg).
