"""TikTok adapter STUB (Content Posting API). Request shape only; live methods intentionally unimplemented.

Constraints to design around (verify before building; see vault/Architecture/Platform-Research.md):
- Direct Post needs an app audit; unaudited clients can only post with privacy_level SELF_ONLY (private).
- AI-generated content must be labelled; the API exposes an AIGC flag on post_info.
- The connected Higgsfield MCP already exposes tiktok_* tools (accounts, prepare_publish, publish_status):
  prefer routing through it (reuse) instead of registering our own TikTok developer app. See ADR-0006.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..checks import ERROR, INFO, Issue
from ..models import Release
from .base import PlatformAdapter, UploadResult


class TikTokAdapter(PlatformAdapter):
    name = "tiktok"
    implemented = False

    def validate(self, r: Release, meta: Dict[str, Any]) -> List[Issue]:
        iss = [Issue(INFO, "tt.stub", "TikTok adapter is a stub; dry-run request preview only")]
        if len(meta["title"]) > 2200:
            iss.append(Issue(ERROR, "tt.caption", "caption over 2200 chars"))
        return iss

    def build_request(self, r: Release, meta: Dict[str, Any], privacy: str = "private", publish_at: Optional[str] = None) -> Dict[str, Any]:
        return {
            "endpoint": "POST /v2/post/publish/video/init/",
            "body": {
                "post_info": {"title": meta["title"], "privacy_level": "SELF_ONLY", "is_aigc": bool(r.ai_synthetic)},
                "source_info": {"source": "FILE_UPLOAD"},
            },
            "note": "shape unverified; confirm against current TikTok docs before implementing",
        }

    def upload(self, r, meta, *, live):
        if live:
            raise NotImplementedError("TikTok live upload not implemented; see ADR-0006")
        return UploadResult(self._dry_id(r), "", "private", True, self.build_request(r, meta))

    def promote(self, remote_id, visibility, *, live):
        raise NotImplementedError("TikTok promote not implemented")

    def fetch_analytics(self, remote_id, start, end, *, live):
        if live:
            raise NotImplementedError("TikTok analytics not implemented")
        return {"dry_run": True}
