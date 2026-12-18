from __future__ import annotations

from typing import Dict, Type

from .base import PlatformAdapter, UploadResult
from .instagram import InstagramAdapter
from .tiktok import TikTokAdapter
from .youtube import YouTubeShortsAdapter

REGISTRY: Dict[str, Type[PlatformAdapter]] = {
    "youtube": YouTubeShortsAdapter,
    "tiktok": TikTokAdapter,
    "instagram": InstagramAdapter,
}


def get_adapter(name: str) -> PlatformAdapter:
    try:
        return REGISTRY[name]()
    except KeyError:
        raise KeyError(f"unknown platform '{name}'; known: {', '.join(REGISTRY)}")


__all__ = ["REGISTRY", "get_adapter", "PlatformAdapter", "UploadResult"]
