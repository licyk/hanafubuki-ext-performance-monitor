"""Read the kernel's AMD DRM counters without requiring a compute runtime."""

from __future__ import annotations

from pathlib import Path

from .device import Adapter


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def integer(path: Path) -> int | None:
    value = read_text(path)
    try:
        return int(value)
    except ValueError:
        return None


class Drm:
    def __init__(self, root: Path = Path("/sys/class/drm")) -> None:
        self.root = root
        self.cards: list[tuple[Path, str, str, Path | None]] = []

    def discover(self) -> None:
        self.cards.clear()
        for card in sorted(self.root.glob("card[0-9]*")):
            if not card.name[4:].isdigit():
                continue
            node = (card / "device").resolve()
            vendor = read_text(node / "vendor")
            if vendor not in ("0x1002", "0x8086"):
                continue
            label = "AMD" if vendor == "0x1002" else "Intel"
            name = read_text(node / "product_name") or f"{label} Graphics · {node.name}"
            sensor = next((node / "hwmon").glob("hwmon*/temp1_input"), None)
            self.cards.append((node, "drm:" + node.name, name, sensor))

    def read(self) -> list[Adapter]:
        items = []
        for node, identity, name, sensor in self.cards:
            if not node.exists():
                continue
            temp = integer(sensor) if sensor else None
            items.append(
                Adapter(
                    identity,
                    name,
                    "DRM",
                    integer(node / "gpu_busy_percent"),
                    integer(node / "mem_info_vram_used"),
                    integer(node / "mem_info_vram_total"),
                    temp / 1000 if temp is not None else None,
                )
            )
        return items

    def close(self) -> None:
        self.cards.clear()
