"""Platform adapter contract. Adding a platform = one subclass + one registry line."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..checks import Issue
from ..models import Release


@dataclass
class UploadResult:
    remote_id: str
    url: str
    privacy: str
    dry_run: bool
    request: Dict[str, Any] = field(default_factory=dict)
    processing: Dict[str, Any] = field(default_factory=dict)


class PlatformAdapter(ABC):
    name: str = ""
    implemented: bool = False
    #: API quota/cost units per operation, for plan output
    quota: Dict[str, int] = {}

    @abstractmethod
    def validate(self, r: Release, meta: Dict[str, Any]) -> List[Issue]:
        """Platform-specific rules on top of the shared checks."""

    @abstractmethod
    def build_request(self, r: Release, meta: Dict[str, Any], privacy: str, publish_at: Optional[str]) -> Dict[str, Any]:
        """The exact payload that would be sent. Used for dry runs and tests."""

    @abstractmethod
    def upload(self, r: Release, meta: Dict[str, Any], *, live: bool) -> UploadResult:
        """Upload PRIVATE (or the platform's most restrictive equivalent). Never public."""

    @abstractmethod
    def promote(self, remote_id: str, visibility: str, *, live: bool) -> Dict[str, Any]:
        """Change visibility. Caller must already have verified human approval."""

    @abstractmethod
    def fetch_analytics(self, remote_id: str, start: str, end: str, *, live: bool) -> Dict[str, Any]:
        """Return a flat metrics dict, or {'dry_run': True} when not live."""

    def find_remote_duplicates(self, r: Release, meta: Dict[str, Any], *, live: bool) -> List[str]:
        """Optional remote-side duplicate scan (covers uploads made outside this tool)."""
        return []

    def _dry_id(self, r: Release) -> str:
        return f"dryrun-{r.release_id}"
