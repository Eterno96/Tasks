"""Deterministic metadata generation. No LLM call, no spend: agents may draft richer copy
into the manifest (hook/summary/keywords); this module only assembles and enforces limits."""
from __future__ import annotations

import re
from typing import Any, Dict, List

from .models import Release

TITLE_MAX = 100
DESC_MAX_BYTES = 5000
TAGS_MAX_CHARS = 500


def _dedupe(items: List[str]) -> List[str]:
    seen, out = set(), []
    for i in items:
        k = i.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(i.strip())
    return out


def _hashtag(s: str) -> str:
    return "#" + re.sub(r"[^A-Za-z0-9_]", "", s.title().replace(" ", ""))


def build_title(r: Release, suffix: str = " #Shorts") -> str:
    base = (r.hook or r.episode_title).strip()
    room = TITLE_MAX - len(suffix)
    if len(base) > room:
        base = base[: room - 1].rstrip() + "…"
    return base + suffix


def build_description(r: Release) -> str:
    parts: List[str] = []
    if r.summary:
        parts.append(r.summary.strip())
    if r.series:
        parts.append(f"{r.series} — {r.episode_title}")
    if r.characters:
        parts.append("Characters: " + ", ".join(r.characters))
    if r.ai_synthetic:
        tools = f" Made with: {', '.join(r.ai_tools)}." if r.ai_tools else ""
        parts.append("Disclosure: this video contains AI-generated or synthetic content." + tools)
    tags = ["#Shorts"] + [_hashtag(k) for k in r.keywords[:2]]
    parts.append(" ".join(dict.fromkeys(tags)))  # <=3 hashtags; >15 makes YouTube ignore all
    desc = "\n\n".join(parts)
    while len(desc.encode("utf-8")) > DESC_MAX_BYTES:
        desc = desc[:-1]
    return desc


def build_tags(r: Release) -> List[str]:
    tags = _dedupe(r.keywords + r.characters + ([r.series] if r.series else []) + ["Shorts"])
    out, used = [], 0
    for t in tags:
        cost = len(t) + (2 if " " in t else 0) + (1 if out else 0)  # YouTube counts quotes + commas
        if used + cost > TAGS_MAX_CHARS:
            break
        out.append(t)
        used += cost
    return out


def build_metadata(r: Release) -> Dict[str, Any]:
    return {
        "title": build_title(r),
        "description": build_description(r),
        "tags": build_tags(r),
        "language": r.language,
        "category_id": r.category_id,
    }
