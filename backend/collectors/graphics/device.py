"""Cross-platform adapter measurements. Dedicated and shared bytes stay separate."""

from __future__ import annotations

import subprocess
from dataclasses import asdict, dataclass


@dataclass
class Adapter:
    id: str
    name: str
    source: str
    value: int | float | None = None
    used: int | None = None
    total: int | None = None
    temperature: int | float | None = None
    shared: int | None = None
    unified: bool = False
    reserved: int | None = None

    def project(self) -> dict:
        return {
            **asdict(self),
            "vram": round(100 * self.used / self.total, 1)
            if self.total and self.used is not None
            else None,
            "issue": "unsupported" if self.value is None else None,
        }


def output(*argv: str) -> bytes:
    """A single bounded native query when a usable driver library is unavailable."""
    return subprocess.run(
        argv,
        capture_output=True,
        timeout=1.5,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout
