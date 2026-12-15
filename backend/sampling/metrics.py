"""Take a snapshot and bound the trend for the selected devices to the last minute."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass

from collectors.graphics.catalog import Catalog
from collectors.system import Cpu, memory
from collectors.volumes import Throughput, local_volumes

from .probe import Probe


@dataclass(frozen=True)
class Options:
    interval: int = 1
    paused: bool = False
    gpu: str = ""
    volume: str = ""

    @classmethod
    def read(cls, values: dict) -> Options:
        return cls(
            int(values.get("interval", "1")),
            values.get("paused", False),
            values.get("gpu", ""),
            values.get("volume", ""),
        )


def select(items: list[dict], key: str, issue: str | None) -> dict:
    selected = next((item for item in items if not key or item["id"] == key), None)
    return {
        "items": items,
        "selected": selected["id"] if selected else None,
        "issue": issue or ("missing" if key and not selected else None),
    }


def chosen(devices: dict) -> dict | None:
    return next((item for item in devices["items"] if item["id"] == devices["selected"]), None)


class History:
    def __init__(self) -> None:
        self.rows: deque[dict] = deque(maxlen=61)
        self.pair: tuple[str | None, str | None] | None = None

    def add(self, snapshot: dict) -> list[dict]:
        stamp = snapshot["timestamp"]
        gpu = chosen(snapshot["gpu"]) or {}
        disk = chosen(snapshot["storage"]) or {}
        previous = self.pair or (None, None)
        pair = (gpu.get("id", previous[0]), disk.get("id", previous[1]))
        if self.pair and self.pair != pair:
            # Do not splice readings from another device into the same curve.
            self.rows = deque(
                (
                    {
                        **row,
                        **({"gpu": None, "vram": None} if pair[0] != self.pair[0] else {}),
                        **({"disk": None} if pair[1] != self.pair[1] else {}),
                    }
                    for row in self.rows
                ),
                maxlen=61,
            )
        self.pair = pair
        if self.rows and stamp < self.rows[-1]["t"]:
            self.rows.clear()
        while self.rows and stamp - self.rows[0]["t"] > 60000:
            self.rows.popleft()
        self.rows.append(
            {
                "t": stamp,
                "cpu": snapshot["cpu"]["value"],
                "ram": snapshot["ram"]["value"],
                "gpu": gpu.get("value"),
                "vram": gpu.get("vram"),
                "disk": disk.get("value"),
            }
        )
        return list(self.rows)


class Metrics:
    def __init__(self) -> None:
        self.cpu = Cpu()
        self.io = Throughput()
        self.history = History()
        catalog = Catalog()
        self.graphics = Probe("graphics", catalog.read, catalog.close)
        self.volumes = Probe("volumes", lambda _: local_volumes())
        self.next_space = 0.0

    def sample(self, options: Options, reset: bool = False) -> dict:
        start = time.monotonic()
        self.graphics.request(start)
        if reset or start >= self.next_space:
            self.volumes.request(start)
            self.next_space = start + 10
        cpu = self.cpu.read(reset)
        ram = memory()
        # Both probes share the same deadline, even when one driver is unresponsive.
        deadline = start + 0.18
        devices, issue = self.graphics.latest(deadline)
        gpu = select(devices, options.gpu, issue)
        volumes, issue = self.volumes.latest(deadline)
        storage = select(volumes, options.volume, issue)
        traffic = self.io.read(chosen(storage), time.monotonic(), reset)
        data = {
            "timestamp": round(time.time() * 1000),
            "cpu": cpu,
            "ram": ram,
            "gpu": gpu,
            "storage": storage,
            "traffic": traffic,
            "elapsedMs": round((time.monotonic() - start) * 1000, 2),
        }
        data["history"] = self.history.add(data)
        return data

    def close(self) -> None:
        self.graphics.stop()
        self.volumes.stop()
