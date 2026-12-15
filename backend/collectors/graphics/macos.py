"""Use macOS adapter-wide IOAccelerator statistics where the driver publishes them."""

from __future__ import annotations

import json
import plistlib
import subprocess

from .device import Adapter, output


def sample(devices: list[dict], inventory: list[dict]) -> list[Adapter]:
    cards = []
    for index, node in enumerate(devices):
        driver = str(node.get("IOClass", ""))
        stats = node.get("PerformanceStatistics", {})
        if not isinstance(stats, dict):
            continue
        model = stats.get("model") or node.get("model")
        if isinstance(model, bytes):
            model = model.rstrip(b"\0").decode(errors="replace")
        apple = "agx" in driver.lower()
        if not model and len(devices) == len(inventory) == 1:
            model = inventory[0].get("sppci_model")
        name = model or ("Apple GPU" if apple else driver or "GPU")
        key = node.get("IORegistryEntryID", f"{driver}-{index}")
        value = stats.get("Device Utilization %", stats.get("GPU Activity(%)"))
        cards.append(
            Adapter(
                f"iokit:{key}",
                str(name),
                "IOKit",
                value if isinstance(value, (float, int)) else None,
                shared=stats.get("In use system memory"),
                unified=apple,
            )
        )
    if not cards:
        for i, entry in enumerate(inventory):
            name = entry.get("sppci_model") or entry.get("_name") or "GPU"
            cards.append(
                Adapter(
                    f"display:{name}-{i}",
                    name,
                    "System Profiler",
                    unified=entry.get("sppci_vendor") == "sppci_vendor_Apple",
                )
            )
    return cards


class MacOS:
    def __init__(self) -> None:
        self.inventory: list[dict] = []

    def discover(self) -> None:
        try:
            data = output("/usr/sbin/system_profiler", "-json", "SPDisplaysDataType")
            self.inventory = json.loads(data).get("SPDisplaysDataType", [])
        except (ValueError, OSError, subprocess.SubprocessError):
            pass

    def read(self) -> list[Adapter]:
        try:
            data = output("/usr/sbin/ioreg", "-a", "-r", "-d", "1", "-c", "IOAccelerator")
            devices = plistlib.loads(data)
        except (ValueError, OSError, subprocess.SubprocessError, plistlib.InvalidFileException):
            devices = []
        return sample(devices, self.inventory)

    def close(self) -> None:
        self.inventory.clear()
