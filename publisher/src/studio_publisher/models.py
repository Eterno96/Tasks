"""Release manifest model. A manifest is one JSON file per (episode, platform, variant)."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import config

_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class ManifestError(ValueError):
    pass


@dataclass
class Release:
    release_id: str
    episode_id: str
    platform: str
    video: str
    episode_title: str
    series: str = ""
    variant: str = "main"
    hook: str = ""
    summary: str = ""
    characters: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    language: str = "en"
    made_for_kids: Optional[bool] = None   # must be set explicitly
    ai_synthetic: Optional[bool] = None    # must be set explicitly
    ai_tools: List[str] = field(default_factory=list)
    assets: List[Dict[str, Any]] = field(default_factory=list)
    publish_at: Optional[str] = None       # ISO-8601 with tz; implies public release -> needs approval
    category_id: str = "1"                 # YouTube "Film & Animation"
    thumbnail: Optional[str] = None
    source_path: Optional[str] = None

    def video_path(self) -> Path:
        p = Path(self.video)
        return p if p.is_absolute() else config.media_dir() / p


def load_release(path) -> Release:
    path = Path(path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ManifestError(f"cannot read manifest {path}: {e}")
    missing = [k for k in ("release_id", "episode_id", "platform", "video", "episode_title") if not raw.get(k)]
    if missing:
        raise ManifestError(f"manifest {path} missing required keys: {', '.join(missing)}")
    if not _ID_RE.match(raw["release_id"]):
        raise ManifestError("release_id may only contain letters, digits, '.', '_' and '-'")
    aud = raw.get("audience") or {}
    ai = raw.get("ai_disclosure") or {}
    return Release(
        release_id=raw["release_id"],
        episode_id=raw["episode_id"],
        platform=raw["platform"],
        video=raw["video"],
        episode_title=raw["episode_title"],
        series=raw.get("series", ""),
        variant=raw.get("variant", "main"),
        hook=raw.get("hook", ""),
        summary=raw.get("summary", ""),
        characters=list(raw.get("characters", [])),
        keywords=list(raw.get("keywords", [])),
        language=raw.get("language", "en"),
        made_for_kids=aud.get("made_for_kids"),
        ai_synthetic=ai.get("synthetic"),
        ai_tools=list(ai.get("tools", [])),
        assets=list(raw.get("assets", [])),
        publish_at=raw.get("publish_at"),
        category_id=str(raw.get("category_id", "1")),
        thumbnail=raw.get("thumbnail"),
        source_path=str(path),
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def content_hash(r: Release, meta: Dict[str, Any], video_sha256: str) -> str:
    """Identity of exactly what a human reviewed: bytes + metadata + audience + disclosure + schedule."""
    payload = {
        "video_sha256": video_sha256,
        "platform": r.platform,
        "metadata": meta,
        "made_for_kids": r.made_for_kids,
        "ai_synthetic": r.ai_synthetic,
        "publish_at": r.publish_at,
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()
