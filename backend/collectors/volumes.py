"""Mount capacity is distinct from block-device throughput."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psutil

REMOTE = {
    "nfs",
    "nfs4",
    "cifs",
    "smbfs",
    "smb3",
    "sshfs",
    "fuse.sshfs",
    "9p",
    "ceph",
    "davfs",
    "autofs",
    "fuse.rclone",
}


def local_volumes() -> list[dict]:
    """Restrict capacity probes to local volumes, excluding file bind mounts and images."""
    result = {}
    try:
        partitions = psutil.disk_partitions(all=False)
    except (OSError, psutil.Error):
        partitions = []
    for part in partitions:
        point = part.mountpoint
        flags = part.opts.lower().split(",")
        if (
            part.fstype.lower() in REMOTE
            or "remote" in flags
            or "cdrom" in flags
            or part.device.startswith(("/dev/loop", "//", "\\"))
            or point.startswith(("/System/Volumes/", "/snap/"))
        ):
            continue
        if not os.path.isdir(point):
            continue
        result[point] = part.device

    root = Path.home().anchor if sys.platform == "win32" else "/"
    if not result:
        result[root] = ""
    points = sorted(result, key=lambda p: (p != root, p.casefold()))
    return [space(point, result[point]) for point in points]


def space(point: str, device: str) -> dict:
    block = block_name(device, point)
    base = {"id": point, "device": device, "block": block}
    try:
        usage = psutil.disk_usage(point)
    except (OSError, psutil.Error):
        return {
            **base,
            "total": None,
            "used": None,
            "free": None,
            "value": None,
            "issue": "unavailable",
        }
    return {
        **base,
        "total": usage.total,
        "used": usage.used,
        "free": usage.free,
        "value": usage.percent,
        "issue": None,
    }


def block_name(device: str, point: str) -> str | None:
    if sys.platform == "win32":
        from .windows import physical_disk

        return physical_disk(point)
    if device.startswith("/dev/"):
        return Path(os.path.realpath(device)).name
    return None


class Throughput:
    def __init__(self) -> None:
        self.previous: tuple[str | None, float, int, int] | None = None

    def read(self, volume: dict | None, now: float, reset: bool) -> dict:
        block = volume["block"] if volume else None
        try:
            device = (
                psutil.disk_io_counters(perdisk=True, nowrap=False).get(block) if block else None
            )
            if device is None:
                block = None
                device = psutil.disk_io_counters(nowrap=False)
            if device is not None:
                return self.delta(block, now, device.read_bytes, device.write_bytes, reset)
        except (OSError, psutil.Error, RuntimeError):
            pass
        self.previous = None
        return {"read": None, "write": None, "block": block, "issue": "unavailable"}

    def delta(
        self, block: str | None, now: float, read: int, write: int, reset: bool = False
    ) -> dict:
        previous = self.previous
        self.previous = (block, now, read, write)
        missing = {"read": None, "write": None, "block": block}
        if reset or not previous or previous[0] != block:
            return {**missing, "issue": "baseline"}
        _, then, old_read, old_write = previous
        elapsed = now - then
        if elapsed <= 0 or read < old_read or write < old_write:
            return {**missing, "issue": "reset"}
        return {
            "read": round((read - old_read) / elapsed),
            "write": round((write - old_write) / elapsed),
            "block": block,
            "issue": None,
        }
