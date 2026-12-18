"""Orchestration. Every mutating step is dry-run unless BOTH --live and STUDIO_PUBLISHER_LIVE=1."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from . import approval, config
from .adapters import get_adapter
from .checks import Issue, Report, run_all
from .ledger import Ledger
from .metadata import build_metadata
from .models import Release, content_hash, load_release, sha256_file


class PublishBlocked(RuntimeError):
    pass


@dataclass
class Prepared:
    release: Release
    meta: Dict[str, Any]
    report: Report
    video_sha256: Optional[str]
    content_hash: Optional[str]
    duplicates: List[str] = field(default_factory=list)
    request: Dict[str, Any] = field(default_factory=dict)
    quota: Dict[str, int] = field(default_factory=dict)


def prepare(manifest_path, *, loudness: bool = True) -> Prepared:
    r = load_release(manifest_path)
    adapter = get_adapter(r.platform)
    meta = build_metadata(r)
    rep = run_all(r, meta, loudness=loudness)
    rep.issues.extend(adapter.validate(r, meta))
    sha = chash = None
    path = r.video_path()
    if path.is_file():
        sha = sha256_file(path)
        chash = content_hash(r, meta, sha)
    dups: List[str] = []
    if sha:
        dups = Ledger(config.history_path()).find_duplicates(
            platform=r.platform, video_sha256=sha, episode_id=r.episode_id, variant=r.variant, title=meta["title"])
    return Prepared(r, meta, rep, sha, chash, dups, adapter.build_request(r, meta, "private", r.publish_at), dict(adapter.quota))


def upload(manifest_path, *, live: bool = False, force_duplicate: Optional[str] = None) -> Dict[str, Any]:
    p = prepare(manifest_path)
    r = p.release
    adapter = get_adapter(r.platform)
    if not p.report.ok:
        raise PublishBlocked("checks failed: " + "; ".join(f"{i.code}" for i in p.report.errors))
    if p.duplicates and not force_duplicate:
        raise PublishBlocked("duplicate upload blocked: " + "; ".join(p.duplicates))
    if r.publish_at and not approval.find_valid_approval(r.release_id, p.content_hash, "public"):
        raise PublishBlocked("publish_at schedules a public release; run `studio-publisher approve` first")
    is_live = config.require_live_gate(live)
    if is_live:
        remote = adapter.find_remote_duplicates(r, p.meta, live=True)
        if remote and not force_duplicate:
            raise PublishBlocked("remote duplicate blocked: " + "; ".join(remote))
    res = adapter.upload(r, p.meta, live=is_live)
    if is_live:
        Ledger(config.history_path()).append({
            "event": "uploaded", "release_id": r.release_id, "platform": r.platform, "episode_id": r.episode_id,
            "variant": r.variant, "remote_id": res.remote_id, "url": res.url, "privacy": res.privacy,
            "title": p.meta["title"], "video_sha256": p.video_sha256, "content_hash": p.content_hash,
            "scheduled_for": r.publish_at, "forced_duplicate_reason": force_duplicate, "processing": res.processing})
    return {"dry_run": not is_live, "result": res}


def promote(manifest_path, visibility: str = "public", *, live: bool = False) -> Dict[str, Any]:
    p = prepare(manifest_path, loudness=False)
    r = p.release
    adapter = get_adapter(r.platform)
    ledger = Ledger(config.history_path())
    up = ledger.latest_upload(r.release_id)
    if not up:
        raise PublishBlocked("no recorded private upload for this release; upload first and review it on the platform")
    if ledger.is_promoted(up["remote_id"]):
        raise PublishBlocked("already promoted")
    if p.content_hash != up["content_hash"]:
        raise PublishBlocked("content changed since the reviewed upload (video/metadata/audience/disclosure differ); re-upload and re-review")
    if not p.report.ok:
        raise PublishBlocked("checks failed: " + "; ".join(i.code for i in p.report.errors))
    if not approval.find_valid_approval(r.release_id, p.content_hash, visibility):
        raise PublishBlocked(f"no valid human approval for {visibility} release of this exact content")
    is_live = config.require_live_gate(live)
    res = adapter.promote(up["remote_id"], visibility, live=is_live)
    if is_live:
        ledger.append({"event": "promoted", "release_id": r.release_id, "platform": r.platform,
                       "remote_id": up["remote_id"], "visibility": visibility, "content_hash": p.content_hash})
    return {"dry_run": not is_live, "result": res}
