"""Append-only JSONL ledger committed to the vault: publishing history AND duplicate-upload guard.

Chosen over SQLite so history syncs through git between Claude Code and Codex machines
(`*.jsonl merge=union` in .gitattributes avoids append conflicts). See ADR-0004."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _norm(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class JsonlStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def entries(self) -> List[Dict[str, Any]]:
        if not self.path.is_file():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
        return out

    def append(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        entry = {"ts": now_iso(), **entry}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n"
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, line.encode("utf-8"))
        finally:
            os.close(fd)
        return entry


class Ledger(JsonlStore):
    def uploads(self, platform: Optional[str] = None) -> List[Dict[str, Any]]:
        return [e for e in self.entries() if e.get("event") == "uploaded" and (platform is None or e.get("platform") == platform)]

    def latest_upload(self, release_id: str) -> Optional[Dict[str, Any]]:
        ups = [e for e in self.uploads() if e.get("release_id") == release_id]
        return ups[-1] if ups else None

    def is_promoted(self, remote_id: str) -> bool:
        return any(e.get("event") == "promoted" and e.get("remote_id") == remote_id for e in self.entries())

    def find_duplicates(self, *, platform: str, video_sha256: str, episode_id: str, variant: str, title: str) -> List[str]:
        reasons = []
        for e in self.uploads(platform):
            if e.get("video_sha256") == video_sha256:
                reasons.append(f"identical video bytes already uploaded as {e.get('remote_id')} (release {e.get('release_id')})")
            elif e.get("episode_id") == episode_id and e.get("variant") == variant:
                reasons.append(f"episode {episode_id}/{variant} already uploaded as {e.get('remote_id')}")
            elif _norm(e.get("title", "")) == _norm(title) and title:
                reasons.append(f"same title already uploaded as {e.get('remote_id')}")
        return reasons
