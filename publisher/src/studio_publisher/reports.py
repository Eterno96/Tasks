"""Obsidian-friendly generated notes: publishing calendar and analytics dashboard."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from . import config
from .ledger import JsonlStore, Ledger, now_iso

METRIC_COLS = ["views", "estimatedMinutesWatched", "averageViewPercentage", "likes", "comments", "shares", "subscribersGained"]


def ingest_snapshots(path) -> int:
    """Append analytics snapshots from a JSON file: [{release_id, platform, remote_id, start, end, metrics{...}}]."""
    rows = json.loads(open(path, encoding="utf-8").read())
    store = JsonlStore(config.snapshots_path())
    for row in rows:
        if "metrics" not in row or "release_id" not in row:
            raise ValueError("each snapshot needs release_id and metrics")
        store.append({"event": "snapshot", **row})
    return len(rows)


def write_dashboard() -> str:
    latest: Dict[str, Dict[str, Any]] = {}
    for e in JsonlStore(config.snapshots_path()).entries():
        latest[e["release_id"]] = e  # later lines win
    lines = ["---", "type: analytics-dashboard", f"generated: {now_iso()}", "generated_by: studio-publisher analytics report", "---",
             "# Analytics dashboard", "", "> Generated. Edit `snapshots.jsonl` sources, not this file.", ""]
    if not latest:
        lines.append("_No snapshots yet._")
    else:
        lines.append("| release | platform | window | " + " | ".join(METRIC_COLS) + " |")
        lines.append("|" + "---|" * (3 + len(METRIC_COLS)))
        for rid, e in sorted(latest.items()):
            m = e["metrics"]
            lines.append(f"| {rid} | {e.get('platform','')} | {e.get('start','')}→{e.get('end','')} | "
                         + " | ".join(str(m.get(c, "")) for c in METRIC_COLS) + " |")
    out = config.vault_dir() / "Analytics" / "Dashboard.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(out)


def write_calendar() -> str:
    ledger = Ledger(config.history_path())
    promoted = {e["remote_id"] for e in ledger.entries() if e.get("event") == "promoted"}
    rows: List[List[str]] = []
    for e in ledger.uploads():
        state = "public" if e["remote_id"] in promoted else ("scheduled" if e.get("scheduled_for") else "private")
        rows.append([e.get("scheduled_for") or e["ts"], e["release_id"], e["platform"], state, e.get("url", "")])
    for f in sorted(config.releases_dir().glob("*.json")) if config.releases_dir().is_dir() else []:
        raw = json.loads(f.read_text(encoding="utf-8"))
        if not any(r[1] == raw.get("release_id") for r in rows):
            rows.append([raw.get("publish_at") or "unscheduled", raw.get("release_id", f.stem), raw.get("platform", ""), "planned", ""])
    rows.sort(key=lambda r: r[0])
    lines = ["---", "type: publishing-calendar", f"generated: {now_iso()}", "generated_by: studio-publisher calendar", "---",
             "# Publishing calendar", "", "> Generated from `Publishing/releases/*.json` and `history.jsonl`.", "",
             "| when | release | platform | state | url |", "|---|---|---|---|---|"]
    lines += [f"| {' | '.join(r)} |" for r in rows] or ["| _nothing planned_ | | | | |"]
    out = config.vault_dir() / "Publishing" / "Calendar.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(out)
