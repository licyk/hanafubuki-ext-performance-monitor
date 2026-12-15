"""Use one NVML initialization and cached handles for all NVIDIA adapters."""

from __future__ import annotations

import contextlib
import csv
import importlib
import shutil
import subprocess
from typing import Any

from .device import Adapter, output


def text(value: bytes | str) -> str:
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


class Nvidia:
    def __init__(self) -> None:
        self.lib: Any = None
        self.devices: list[tuple[Any, str, str]] = []
        self.smi = shutil.which("nvidia-smi")

    def discover(self) -> None:
        if self.lib is None:
            try:
                api = importlib.import_module("pynvml")
            except (ImportError, OSError):
                return
            try:
                api.nvmlInit()
            except (api.NVMLError, OSError):
                return
            self.lib = api
        api = self.lib
        self.devices.clear()
        try:
            count = api.nvmlDeviceGetCount()
        except api.NVMLError:
            self.close()
            return
        for index in range(count):
            try:
                handle = api.nvmlDeviceGetHandleByIndex(index)
                identity = text(api.nvmlDeviceGetUUID(handle))
                name = text(api.nvmlDeviceGetName(handle))
                self.devices.append((handle, identity, name))
            except api.NVMLError:
                continue

    def read(self) -> list[Adapter]:
        if self.devices:
            return [self.sample(*device) for device in self.devices]
        if not self.smi:
            return []
        try:
            data = output(
                self.smi,
                "--query-gpu=uuid,name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                "--format=csv,noheader,nounits",
            )
            return parse_smi(text(data))
        except (OSError, subprocess.SubprocessError):
            return []

    def sample(self, handle: Any, identity: str, name: str) -> Adapter:
        api = self.lib
        item = Adapter(identity, name, "NVML")
        with contextlib.suppress(api.NVMLError):
            item.value = api.nvmlDeviceGetUtilizationRates(handle).gpu
        with contextlib.suppress(api.NVMLError):
            try:
                # NVML v1 folds the driver's reserved pages into "used".
                mem = api.nvmlDeviceGetMemoryInfo(handle, api.nvmlMemory_v2)
                item.reserved = mem.reserved
            except api.NVMLError:
                mem = api.nvmlDeviceGetMemoryInfo(handle)
            item.used, item.total = mem.used, mem.total
        with contextlib.suppress(api.NVMLError):
            item.temperature = api.nvmlDeviceGetTemperature(handle, api.NVML_TEMPERATURE_GPU)
        return item

    def close(self) -> None:
        if self.lib:
            api, self.lib = self.lib, None
            self.devices.clear()
            with contextlib.suppress(api.NVMLError):
                api.nvmlShutdown()


def parse_smi(report: str) -> list[Adapter]:
    result = []
    for row in csv.reader(report.splitlines(), skipinitialspace=True):
        if len(row) != 6 or not row[0].startswith("GPU-"):
            continue
        identity, name, busy, used, total, temp = row
        result.append(
            Adapter(
                identity,
                name,
                "nvidia-smi",
                number(busy),
                number(used, 1 << 20),
                number(total, 1 << 20),
                number(temp),
            )
        )
    return result


def number(value: str, scale: int = 1) -> int | None:
    try:
        return int(value) * scale
    except ValueError:
        return None
