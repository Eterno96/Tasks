"""Paths and safety gates. All lookups are lazy so tests can override via env."""
from __future__ import annotations

import os
from pathlib import Path


def repo_root() -> Path:
    env = os.environ.get("STUDIO_REPO_ROOT")
    # publisher/src/studio_publisher/config.py -> repo root is parents[3]
    return Path(env) if env else Path(__file__).resolve().parents[3]


def vault_dir() -> Path:
    return Path(os.environ.get("STUDIO_VAULT_DIR") or repo_root() / "vault")


def media_dir() -> Path:
    return Path(os.environ.get("STUDIO_MEDIA_DIR") or repo_root() / "media")


def history_path() -> Path:
    return vault_dir() / "Publishing" / "history.jsonl"


def approvals_path() -> Path:
    return vault_dir() / "Publishing" / "approvals.jsonl"


def snapshots_path() -> Path:
    return vault_dir() / "Analytics" / "snapshots.jsonl"


def releases_dir() -> Path:
    return vault_dir() / "Publishing" / "releases"


def config_dir() -> Path:
    """Per-machine secrets live OUTSIDE the repo."""
    env = os.environ.get("STUDIO_CONFIG_DIR")
    return Path(env) if env else Path.home() / ".config" / "studio-publisher"


def live_env_enabled() -> bool:
    return os.environ.get("STUDIO_PUBLISHER_LIVE") == "1"


class LiveRefused(RuntimeError):
    pass


def require_live_gate(live_flag: bool) -> bool:
    """Live calls need BOTH --live and STUDIO_PUBLISHER_LIVE=1. Returns True when live."""
    if not live_flag:
        return False
    if not live_env_enabled():
        raise LiveRefused("--live given but STUDIO_PUBLISHER_LIVE=1 is not set; refusing (dry run only).")
    return True
