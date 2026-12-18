"""Human approval gate for anything that makes content public (promote, or upload with publish_at).

An approval is bound to the exact content hash (video bytes + metadata + audience + disclosure + schedule),
so changing anything after review invalidates it. It is HMAC-signed with a per-machine key that lives
outside the repo, and can only be created from an interactive terminal by typing a confirmation phrase.

Limit (be honest): this stops accidental or scripted publishing by an agent. It is not a defence against
a hostile process running as the same OS user, which can read the key. See ADR-0005."""
from __future__ import annotations

import getpass
import hashlib
import hmac
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, Optional

from . import config
from .ledger import JsonlStore

MAX_AGE_DAYS = 7


class ApprovalError(RuntimeError):
    pass


def _key_path():
    return config.config_dir() / "approval.key"


def _key(create: bool) -> Optional[bytes]:
    p = _key_path()
    if p.is_file():
        return p.read_bytes()
    if not create:
        return None
    p.parent.mkdir(parents=True, exist_ok=True)
    k = secrets.token_bytes(32)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(k)
    return k


def _sig(key: bytes, e: Dict[str, Any]) -> str:
    msg = "|".join(str(e[k]) for k in ("release_id", "content_hash", "visibility", "approver", "ts"))
    return hmac.new(key, msg.encode(), hashlib.sha256).hexdigest()


def approve(release_id: str, content_hash: str, visibility: str = "public", *,
            confirm: Optional[Callable[[str], str]] = None) -> Dict[str, Any]:
    """Record approval. With confirm=None this demands a real TTY and prompts the human."""
    if visibility not in ("public", "unlisted"):
        raise ApprovalError("visibility must be 'public' or 'unlisted'")
    phrase = f"PUBLISH {release_id}"
    if confirm is None:
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            raise ApprovalError("approval needs an interactive terminal; agents cannot approve")
        confirm = input
    answer = confirm(f"Review the private upload first. Type exactly '{phrase}' to approve {visibility} release: ")
    if answer.strip() != phrase:
        raise ApprovalError("confirmation phrase did not match; nothing approved")
    entry = {"event": "approved", "release_id": release_id, "content_hash": content_hash,
             "visibility": visibility, "approver": getpass.getuser(),
             "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    entry["sig"] = _sig(_key(create=True), entry)
    JsonlStore(config.approvals_path()).append(entry)
    return entry


def find_valid_approval(release_id: str, content_hash: str, visibility: str = "public") -> Optional[Dict[str, Any]]:
    key = _key(create=False)
    if key is None:
        return None
    cutoff = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)
    for e in reversed(JsonlStore(config.approvals_path()).entries()):
        if e.get("release_id") != release_id or e.get("content_hash") != content_hash or e.get("visibility") != visibility:
            continue
        if not hmac.compare_digest(e.get("sig", ""), _sig(key, e)):
            continue
        if datetime.fromisoformat(e["ts"]) < cutoff:
            continue
        return e
    return None
