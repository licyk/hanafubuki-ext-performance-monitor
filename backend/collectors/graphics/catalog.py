"""Discover adapters outside the rendering path, using one driver session per sampler."""

from __future__ import annotations

import sys
from collections.abc import Callable
from typing import Protocol

from .device import Adapter


class Driver(Protocol):
    def discover(self) -> None: ...
    def read(self) -> list[Adapter]: ...
    def close(self) -> None: ...


def sources() -> list[Callable[[], Driver]]:
    from .nvidia import Nvidia

    if sys.platform == "linux":
        from .drm import Drm

        return [Nvidia, Drm]
    if sys.platform == "win32":
        from .pdh import Windows

        return [Nvidia, Windows]
    if sys.platform == "darwin":
        from .macos import MacOS

        return [MacOS]
    return []


class Catalog:
    def __init__(self) -> None:
        self.drivers: list[Driver] = []
        self.next_scan = 0.0

    def read(self, now: float) -> list[dict]:
        scan = now >= self.next_scan
        if scan:
            if not self.drivers:
                for source in sources():
                    try:
                        self.drivers.append(source())
                    except (OSError, ImportError):
                        continue
            self.next_scan = now + 30
        result: list[dict] = []
        for driver in self.drivers:
            try:
                if scan:
                    driver.discover()
                items = driver.read()
            except (OSError, RuntimeError, ValueError):
                continue
            # Windows also enumerates NVIDIA. Keep NVML / nvidia-smi when present.
            if sys.platform == "win32" and result:
                names = [item["name"].casefold() for item in result]
                remaining = []
                for card in items:
                    if card.name.casefold() in names:
                        names.remove(card.name.casefold())
                    else:
                        remaining.append(card)
                items = remaining
            result.extend(item.project() for item in items)
        return result

    def close(self) -> None:
        for driver in self.drivers:
            driver.close()
        self.drivers.clear()
        self.next_scan = 0.0
