"""Instagram Reels adapter STUB (Instagram Graph API, two-step container publish).

Constraints to design around (verify before building):
- Requires a Business/Creator account linked to a Facebook Page and a Meta app (review needed for production use).
- The API pulls video from a PUBLIC URL (video_url), so private media needs temporary signed hosting.
- No private/draft state through the API: media_publish is immediately public => approval gate must run BEFORE container publish.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..checks import ERROR, INFO, Issue
from ..models import Release
from .base import PlatformAdapter, UploadResult


class InstagramAdapter(PlatformAdapter):
    name = "instagram"
    implemented = False

    def validate(self, r: Release, meta: Dict[str, Any]) -> List[Issue]:
        iss = [Issue(INFO, "ig.stub", "Instagram adapter is a stub; no private state exists, so publish == public")]
        if len(meta["description"]) > 2200:
            iss.append(Issue(ERROR, "ig.caption", "caption over 2200 chars"))
        return iss

    def build_request(self, r: Release, meta: Dict[str, Any], privacy: str = "private", publish_at: Optional[str] = None) -> Dict[str, Any]:
        return {
            "endpoint": "POST /{ig-user-id}/media then POST /{ig-user-id}/media_publish",
            "body": {"media_type": "REELS", "video_url": "<temporary signed URL>", "caption": meta["description"], "share_to_feed": True},
            "note": "AI-label API support unverified; may need manual toggle in-app",
        }

    def upload(self, r, meta, *, live):
        if live:
            raise NotImplementedError("Instagram live upload not implemented")
        return UploadResult(self._dry_id(r), "", "private", True, self.build_request(r, meta))

    def promote(self, remote_id, visibility, *, live):
        raise NotImplementedError("Instagram has no private state; publish happens at media_publish")

    def fetch_analytics(self, remote_id, start, end, *, live):
        if live:
            raise NotImplementedError("Instagram insights not implemented")
        return {"dry_run": True}
