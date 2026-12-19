"""Token storage OUTSIDE the repo. Prefers the OS credential vault (Windows Credential Manager,
macOS Keychain, Secret Service) via the optional `keyring` package; falls back to a 0600 file under
STUDIO_CONFIG_DIR / ~/.config/studio-publisher. Never logs or prints token contents."""
from __future__ import annotations

from typing import Optional

from . import config

SERVICE = "studio-publisher"


def _keyring():
    try:
        import keyring  # type: ignore
        return keyring
    except ImportError:
        return None


def save(name: str, value: str) -> str:
    kr = _keyring()
    if kr is not None:
        try:
            kr.set_password(SERVICE, name, value)
            return "os-keyring"
        except Exception:  # noqa: BLE001  (no usable backend, e.g. headless Linux)
            pass
    p = config.config_dir() / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value)
    p.chmod(0o600)
    return str(p)


def load(name: str) -> Optional[str]:
    kr = _keyring()
    if kr is not None:
        try:
            v = kr.get_password(SERVICE, name)
            if v:
                return v
        except Exception:  # noqa: BLE001
            pass
    p = config.config_dir() / f"{name}.json"
    return p.read_text() if p.is_file() else None
