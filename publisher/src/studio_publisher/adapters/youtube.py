"""YouTube Shorts via the official YouTube Data API v3 (videos.insert) + OAuth 2.0.

STATUS: dry-run path is tested. The live path follows Google's documented client usage but has NOT
been exercised against a real channel (no credentials were available). Verify on the first private upload.

Facts this relies on (verify against current docs before first live run, see vault/Architecture/Platform-Research.md):
- videos.insert quota cost is DISPUTED between sources (1,600 units historically; a 2026 third-party claim says 1). Treated as unverified.
- Unaudited API projects (created after 2020-07-28) have uploads locked to private (one doc version disagrees; confirm in the console).
- Shorts have no API flag: a vertical/square video <= 3 min is classified automatically.
- status.containsSyntheticMedia declares AI/synthetic content; status.selfDeclaredMadeForKids is mandatory in practice.
- publishAt requires privacyStatus=private and publishes automatically at that time.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .. import secrets_store
from ..checks import ERROR, INFO, WARN, Issue
from ..models import Release
from .base import PlatformAdapter, UploadResult

# Least privilege: three separate grants, each with its own token. Authorize only what you need.
#   publish   : upload private videos + read-only checks (duplicate scan, post-upload claim/processing status)
#   analytics : read-only channel analytics
#   manage    : OPTIONAL. Needed only for promote() via API. By default the human flips visibility in
#               YouTube Studio, which needs no extra scope and is a stronger approval gate.
SCOPE_SETS = {
    "publish": ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"],
    "analytics": ["https://www.googleapis.com/auth/yt-analytics.readonly"],
    "manage": ["https://www.googleapis.com/auth/youtube"],
}
ANALYTICS_METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained"


class YouTubeShortsAdapter(PlatformAdapter):
    name = "youtube"
    implemented = True
    quota = {"videos.insert": 1600,  # legacy documented figure; UNVERIFIED, check console quota page
              "videos.update": 50, "videos.list": 1, "search.list": 100}

    # ---- pure, testable ----
    def validate(self, r: Release, meta: Dict[str, Any]) -> List[Issue]:
        issues: List[Issue] = []
        if r.platform != "youtube":
            issues.append(Issue(ERROR, "yt.platform", f"manifest platform is '{r.platform}', not youtube"))
        if r.thumbnail:
            issues.append(Issue(INFO, "yt.thumbnail", "custom thumbnails need a verified channel and do not apply to most Shorts surfaces"))
        issues.append(Issue(INFO, "yt.quota", f"upload quota cost assumed {self.quota['videos.insert']} units (UNVERIFIED; docs conflict). Check the quota page after the first real upload"))
        return issues

    def build_request(self, r: Release, meta: Dict[str, Any], privacy: str = "private", publish_at: Optional[str] = None) -> Dict[str, Any]:
        assert privacy == "private", "uploads are always private; promote() changes visibility"
        status: Dict[str, Any] = {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": bool(r.made_for_kids),
            "containsSyntheticMedia": bool(r.ai_synthetic),
            "embeddable": True,
            "publicStatsViewable": True,
            "license": "youtube",
        }
        if publish_at:
            status["publishAt"] = publish_at
        return {
            "endpoint": "youtube.videos.insert",
            "params": {"part": "snippet,status", "notifySubscribers": False},
            "body": {
                "snippet": {
                    "title": meta["title"],
                    "description": meta["description"],
                    "tags": meta["tags"],
                    "categoryId": meta["category_id"],
                    "defaultLanguage": meta["language"],
                    "defaultAudioLanguage": meta["language"],
                },
                "status": status,
            },
        }

    # ---- adapter API ----
    def upload(self, r: Release, meta: Dict[str, Any], *, live: bool) -> UploadResult:
        req = self.build_request(r, meta, "private", r.publish_at)
        if not live:
            rid = self._dry_id(r)
            return UploadResult(rid, f"https://youtube.com/shorts/{rid}", "private", True, req)
        yt = self._service("youtube", "v3")
        from googleapiclient.http import MediaFileUpload  # type: ignore

        media = MediaFileUpload(str(r.video_path()), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/*")
        call = yt.videos().insert(media_body=media, body=req["body"], **req["params"])
        resp = None
        while resp is None:
            _, resp = call.next_chunk()
        vid = resp["id"]
        return UploadResult(vid, f"https://youtube.com/shorts/{vid}", "private", False, req,
                            processing=self._status(yt, vid))

    def promote(self, remote_id: str, visibility: str, *, live: bool) -> Dict[str, Any]:
        if visibility not in ("public", "unlisted"):
            raise ValueError("visibility must be public or unlisted")
        if not live:
            return {"dry_run": True, "would_set": {"id": remote_id, "privacyStatus": visibility}}
        yt = self._service("youtube", "v3", "manage")
        cur = yt.videos().list(part="status", id=remote_id).execute()["items"][0]["status"]
        cur["privacyStatus"] = visibility
        cur.pop("publishAt", None)
        yt.videos().update(part="status", body={"id": remote_id, "status": cur}).execute()
        return {"dry_run": False, "id": remote_id, "privacyStatus": visibility}

    def fetch_analytics(self, remote_id: str, start: str, end: str, *, live: bool) -> Dict[str, Any]:
        if not live:
            return {"dry_run": True}
        ya = self._service("youtubeAnalytics", "v2", "analytics")
        res = ya.reports().query(ids="channel==MINE", startDate=start, endDate=end,
                                 metrics=ANALYTICS_METRICS, dimensions="video", filters=f"video=={remote_id}").execute()
        cols = [h["name"] for h in res.get("columnHeaders", [])]
        row = (res.get("rows") or [[None] * len(cols)])[0]
        return dict(zip(cols, row))

    def find_remote_duplicates(self, r: Release, meta: Dict[str, Any], *, live: bool) -> List[str]:
        if not live:
            return []
        yt = self._service("youtube", "v3")
        ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
        uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]  # 1 unit/page vs 100 for search.list
        items = yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=50).execute().get("items", [])
        want = meta["title"].strip().lower()
        return [f"channel already has '{i['snippet']['title']}' ({i['snippet']['resourceId']['videoId']})"
                for i in items if i["snippet"]["title"].strip().lower() == want]

    # ---- live plumbing (untested without credentials) ----
    def authorize(self, client_secrets: str, scope_set: str = "publish") -> str:
        """One-time interactive OAuth for ONE scope set (opens a browser; human only)."""
        from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore

        creds = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPE_SETS[scope_set]).run_local_server(port=0)
        return secrets_store.save(f"youtube-{scope_set}", creds.to_json())

    def _service(self, api: str, version: str, scope_set: str = "publish"):
        from google.auth.transport.requests import Request  # type: ignore
        from google.oauth2.credentials import Credentials  # type: ignore
        from googleapiclient.discovery import build  # type: ignore

        raw = secrets_store.load(f"youtube-{scope_set}")
        if not raw:
            raise RuntimeError(f"no '{scope_set}' token; human must run `studio-publisher auth youtube --scope-set {scope_set} --client-secrets <file>`")
        creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPE_SETS[scope_set])
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            secrets_store.save(f"youtube-{scope_set}", creds.to_json())
        return build(api, version, credentials=creds, cache_discovery=False)

    @staticmethod
    def _status(yt, vid: str) -> Dict[str, Any]:
        """Post-upload read of processing/claim state (the only place Content ID outcomes surface)."""
        item = yt.videos().list(part="status,contentDetails,processingDetails", id=vid).execute()["items"][0]
        return {"uploadStatus": item["status"].get("uploadStatus"),
                "rejectionReason": item["status"].get("rejectionReason"),
                "licensedContent": item.get("contentDetails", {}).get("licensedContent"),
                "processing": item.get("processingDetails", {}).get("processingStatus")}
