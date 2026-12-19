from __future__ import annotations

import argparse
import dataclasses
import json
import sys

from . import approval, config, pipeline, reports
from .adapters import REGISTRY, get_adapter
from .ledger import Ledger


def _print_issues(rep) -> None:
    for i in rep.issues:
        print(f"  [{i.severity.upper():5}] {i.code}: {i.message}")


def cmd_check(a) -> int:
    p = pipeline.prepare(a.manifest, loudness=not a.no_loudness)
    print(f"{p.release.release_id} ({p.release.platform})  video: {p.report.video_info or 'n/a'}")
    _print_issues(p.report)
    print("RESULT:", "PASS" if p.report.ok else "FAIL")
    return 0 if p.report.ok else 1


def cmd_plan(a) -> int:
    p = pipeline.prepare(a.manifest, loudness=not a.no_loudness)
    print("== DRY RUN PLAN (nothing is sent) ==")
    print(json.dumps({"release": p.release.release_id, "platform": p.release.platform, "content_hash": p.content_hash,
                      "video_sha256": p.video_sha256, "metadata": p.meta, "request": p.request,
                      "quota_costs": p.quota, "duplicates": p.duplicates}, indent=2, ensure_ascii=False))
    _print_issues(p.report)
    needs = bool(p.release.publish_at)
    print(f"\nupload privacy: private (always). Public release requires `approve` then `promote`. schedule needs approval first: {needs}")
    return 0 if p.report.ok and not p.duplicates else 1


def cmd_upload(a) -> int:
    try:
        out = pipeline.upload(a.manifest, live=a.live, force_duplicate=a.force_duplicate)
    except (pipeline.PublishBlocked, config.LiveRefused) as e:
        print("BLOCKED:", e, file=sys.stderr)
        return 2
    res = out["result"]
    print(("DRY RUN " if out["dry_run"] else "LIVE ") + f"upload ok: {res.remote_id} privacy={res.privacy} {res.url}")
    if out["dry_run"]:
        print("(nothing was sent or recorded)")
    return 0


def cmd_approve(a) -> int:
    p = pipeline.prepare(a.manifest, loudness=False)
    if not p.content_hash:
        print("video missing; cannot approve", file=sys.stderr)
        return 2
    try:
        e = approval.approve(p.release.release_id, p.content_hash, a.visibility)
    except approval.ApprovalError as err:
        print("NOT APPROVED:", err, file=sys.stderr)
        return 2
    print("approved", e["release_id"], e["visibility"], "by", e["approver"])
    return 0


def cmd_promote(a) -> int:
    try:
        out = pipeline.promote(a.manifest, a.visibility, live=a.live)
    except (pipeline.PublishBlocked, config.LiveRefused) as e:
        print("BLOCKED:", e, file=sys.stderr)
        return 2
    print(("DRY RUN " if out["dry_run"] else "LIVE ") + "promote:", out["result"])
    return 0


def cmd_history(a) -> int:
    for e in Ledger(config.history_path()).entries():
        print(json.dumps(e, ensure_ascii=False))
    return 0


def cmd_analytics(a) -> int:
    if a.action == "ingest":
        print(f"ingested {reports.ingest_snapshots(a.file)} snapshots")
    print("wrote", reports.write_dashboard())
    return 0


def cmd_calendar(a) -> int:
    print("wrote", reports.write_calendar())
    return 0


def cmd_auth(a) -> int:
    if a.platform != "youtube":
        print("only youtube supports auth", file=sys.stderr)
        return 2
    print("token saved to:", get_adapter("youtube").authorize(a.client_secrets, a.scope_set))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="studio-publisher", description="Dry-run-first publishing. Uploads are always private.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def man(p):
        p.add_argument("manifest", help="path to a release manifest JSON")

    p = sub.add_parser("check"); man(p); p.add_argument("--no-loudness", action="store_true"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("plan"); man(p); p.add_argument("--no-loudness", action="store_true"); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("upload"); man(p)
    p.add_argument("--live", action="store_true", help="also requires STUDIO_PUBLISHER_LIVE=1")
    p.add_argument("--force-duplicate", metavar="REASON"); p.set_defaults(fn=cmd_upload)
    p = sub.add_parser("approve", help="human only: interactive terminal required"); man(p)
    p.add_argument("--visibility", choices=["public", "unlisted"], default="public"); p.set_defaults(fn=cmd_approve)
    p = sub.add_parser("promote"); man(p)
    p.add_argument("--visibility", choices=["public", "unlisted"], default="public")
    p.add_argument("--live", action="store_true"); p.set_defaults(fn=cmd_promote)
    sub.add_parser("history").set_defaults(fn=cmd_history)
    p = sub.add_parser("analytics"); p.add_argument("action", choices=["ingest", "report"])
    p.add_argument("--file"); p.set_defaults(fn=cmd_analytics)
    sub.add_parser("calendar").set_defaults(fn=cmd_calendar)
    p = sub.add_parser("auth"); p.add_argument("platform"); p.add_argument("--client-secrets", required=True); p.add_argument("--scope-set", choices=["publish", "analytics", "manage"], default="publish"); p.set_defaults(fn=cmd_auth)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
