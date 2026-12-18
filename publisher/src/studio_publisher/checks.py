"""Pre-publish checks: video quality, rights/copyright hygiene, disclosure, audience, metadata.

Honest limit: no public API can pre-check YouTube Content ID. `check_rights` verifies that every
asset has a declared, acceptable license and proof; YouTube's own claim status is read AFTER upload."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .metadata import DESC_MAX_BYTES, TAGS_MAX_CHARS, TITLE_MAX
from .models import Release

ERROR, WARN, INFO = "error", "warn", "info"

OK_LICENSES = {"original", "owned", "commissioned", "cc0", "cc-by", "cc-by-sa", "licensed", "ai-generated"}
BAD_TYPES = {"reference", "ripped", "unlicensed"}
PROOF_REQUIRED_TYPES = {"music", "audio", "sfx", "voice", "footage", "image"}  # when not original/owned/ai-generated
SELF_LICENSES = {"original", "owned", "ai-generated", "cc0"}


@dataclass
class Issue:
    severity: str
    code: str
    message: str


@dataclass
class Report:
    issues: List[Issue] = field(default_factory=list)
    video_info: Dict[str, Any] = field(default_factory=dict)

    def add(self, sev: str, code: str, msg: str) -> None:
        self.issues.append(Issue(sev, code, msg))

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == ERROR]

    @property
    def ok(self) -> bool:
        return not self.errors


def probe_video(path: Path) -> Dict[str, Any]:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe not found; install ffmpeg")
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, timeout=60,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "ffprobe failed")
    return json.loads(out.stdout)


def measure_loudness(path: Path) -> Optional[Dict[str, float]]:
    if not shutil.which("ffmpeg"):
        return None
    p = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, timeout=300,
    )
    tail = p.stderr.split("Summary:")[-1] if "Summary:" in p.stderr else ""
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    pk = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    if not i:
        return None
    return {"integrated_lufs": float(i.group(1)), "true_peak_dbfs": float(pk.group(1)) if pk else 0.0}


def check_video(r: Release, rep: Report, loudness: bool = True) -> None:
    path = r.video_path()
    if not path.is_file() or path.stat().st_size == 0:
        rep.add(ERROR, "video.missing", f"video file not found or empty: {path}")
        return
    try:
        info = probe_video(path)
    except Exception as e:  # noqa: BLE001
        rep.add(ERROR, "video.unreadable", f"cannot probe video: {e}")
        return
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v:
        rep.add(ERROR, "video.no_video_stream", "no video stream")
        return
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    dur = float(info.get("format", {}).get("duration") or v.get("duration") or 0)
    num, _, den = (v.get("avg_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den) if den and float(den) else 0.0
    rep.video_info = {"width": w, "height": h, "duration_s": round(dur, 2), "fps": round(fps, 2),
                      "vcodec": v.get("codec_name"), "acodec": a.get("codec_name") if a else None,
                      "size_bytes": path.stat().st_size}
    if h < w:
        rep.add(ERROR, "video.orientation", f"{w}x{h} is landscape; Shorts must be vertical or square")
    elif (w, h) != (1080, 1920):
        rep.add(WARN, "video.resolution", f"{w}x{h}; 1080x1920 (9:16) is recommended")
    if dur < 1:
        rep.add(ERROR, "video.too_short", f"duration {dur:.1f}s")
    elif dur > 180:
        rep.add(ERROR, "video.too_long", f"duration {dur:.1f}s exceeds the 3-minute Shorts limit")
    elif dur > 60:
        rep.add(INFO, "video.over_60s", f"duration {dur:.0f}s; fine for Shorts but 60s or less is the safe default")
    if v.get("codec_name") != "h264":
        rep.add(WARN, "video.codec", f"video codec {v.get('codec_name')}; H.264 is the safe upload choice")
    if not a:
        rep.add(WARN, "video.no_audio", "no audio track")
    elif a.get("codec_name") != "aac":
        rep.add(WARN, "video.audio_codec", f"audio codec {a.get('codec_name')}; AAC recommended")
    if fps > 60:
        rep.add(WARN, "video.fps", f"{fps:.0f} fps; 60 or less recommended")
    if path.stat().st_size > 500 * 1024 * 1024:
        rep.add(WARN, "video.size", "file over 500 MB")
    if loudness and a:
        m = measure_loudness(path)
        if m:
            rep.video_info.update(m)
            if m["true_peak_dbfs"] > -1.0:
                rep.add(WARN, "audio.clipping_risk", f"peak {m['true_peak_dbfs']} dBFS; leave -1 dBFS headroom")
            if m["integrated_lufs"] < -24:
                rep.add(WARN, "audio.quiet", f"integrated loudness {m['integrated_lufs']} LUFS is quiet")


def check_rights(r: Release, rep: Report) -> None:
    if not r.assets:
        rep.add(ERROR, "rights.no_assets", "no assets declared; list every visual, audio and voice asset with its license")
    for a in r.assets:
        aid = a.get("id", "<no id>")
        lic = (a.get("license") or "").lower()
        typ = (a.get("type") or "").lower()
        if not a.get("id"):
            rep.add(ERROR, "rights.asset_id", "asset without id")
        if typ in BAD_TYPES:
            rep.add(ERROR, "rights.bad_type", f"asset {aid}: type '{typ}' is not publishable")
        if lic not in OK_LICENSES:
            rep.add(ERROR, "rights.license", f"asset {aid}: license '{lic or 'missing'}' not in allowed set {sorted(OK_LICENSES)}")
        elif lic not in SELF_LICENSES and not a.get("proof"):
            rep.add(ERROR, "rights.proof", f"asset {aid}: third-party license '{lic}' needs 'proof' (license id/URL/receipt)")
        if a.get("ai_generated") and not a.get("generator"):
            rep.add(WARN, "rights.generator", f"asset {aid}: AI-generated but no 'generator' recorded")
        if a.get("real_person") and not a.get("consent_ref"):
            rep.add(ERROR, "rights.likeness", f"asset {aid}: depicts a real person without 'consent_ref'")
        if typ in ("music", "audio") and lic in ("original", "owned") and not a.get("proof"):
            rep.add(WARN, "rights.music_origin", f"asset {aid}: audio claimed {lic} without proof; Content ID false claims are common")
    rep.add(INFO, "rights.content_id", "Content ID cannot be pre-checked via API; claim status is read after the private upload")


def check_disclosure_and_audience(r: Release, rep: Report) -> None:
    if r.made_for_kids is None:
        rep.add(ERROR, "audience.unset", "audience.made_for_kids must be set explicitly (true/false); no default is assumed")
    if r.ai_synthetic is None:
        rep.add(ERROR, "disclosure.unset", "ai_disclosure.synthetic must be set explicitly (true/false)")
    elif r.ai_synthetic is False and any(a.get("ai_generated") for a in r.assets):
        rep.add(ERROR, "disclosure.mismatch", "assets are marked ai_generated but ai_disclosure.synthetic is false")
    elif r.ai_synthetic and not r.ai_tools:
        rep.add(WARN, "disclosure.tools", "synthetic=true but no ai_disclosure.tools listed")


def check_metadata(meta: Dict[str, Any], rep: Report) -> None:
    if len(meta["title"]) > TITLE_MAX:
        rep.add(ERROR, "meta.title_len", f"title {len(meta['title'])} > {TITLE_MAX}")
    if len(meta["description"].encode("utf-8")) > DESC_MAX_BYTES:
        rep.add(ERROR, "meta.desc_len", "description over 5000 bytes")
    if sum(len(t) + 1 for t in meta["tags"]) > TAGS_MAX_CHARS:
        rep.add(ERROR, "meta.tags_len", "tags over 500 chars")
    for key in ("title", "description"):
        if "<" in meta[key] or ">" in meta[key]:
            rep.add(ERROR, "meta.angle_brackets", f"{key} contains < or >, which YouTube rejects")
    if len(re.findall(r"#\w+", meta["description"])) > 15:
        rep.add(WARN, "meta.hashtags", "more than 15 hashtags makes YouTube ignore all of them")


def check_schedule(r: Release, rep: Report) -> None:
    if not r.publish_at:
        return
    try:
        dt = datetime.fromisoformat(r.publish_at.replace("Z", "+00:00"))
    except ValueError:
        rep.add(ERROR, "schedule.format", f"publish_at '{r.publish_at}' is not ISO-8601")
        return
    if dt.tzinfo is None:
        rep.add(ERROR, "schedule.tz", "publish_at needs a timezone offset")
    elif dt <= datetime.now(timezone.utc):
        rep.add(ERROR, "schedule.past", "publish_at is in the past")
    rep.add(INFO, "schedule.needs_approval", "publish_at schedules a PUBLIC release: human approval is required before upload")


def run_all(r: Release, meta: Dict[str, Any], loudness: bool = True) -> Report:
    rep = Report()
    check_video(r, rep, loudness=loudness)
    check_rights(r, rep)
    check_disclosure_and_audience(r, rep)
    check_metadata(meta, rep)
    check_schedule(r, rep)
    return rep
