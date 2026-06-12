from dataclasses import dataclass
from pathlib import Path
from typing import override

from session_hijacker.models import BundleId


class SessionHijackerError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class BundleNotFoundError(SessionHijackerError):
    bundle_id: BundleId

    @override
    def __str__(self) -> str:
        return f"bundle not found: {self.bundle_id}"


@dataclass(frozen=True, slots=True)
class StoreLockedError(SessionHijackerError):
    path: Path

    @override
    def __str__(self) -> str:
        return f"bundle store is locked: {self.path}"


@dataclass(frozen=True, slots=True)
class CaptureSourceError(SessionHijackerError):
    source: str
    detail: str

    @override
    def __str__(self) -> str:
        return f"{self.source}: {self.detail}"
