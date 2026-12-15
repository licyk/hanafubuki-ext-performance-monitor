"""Windows GPU Engine counters are per process and engine, memory is per adapter."""

from __future__ import annotations

import ctypes as ct
import re
from collections import defaultdict
from ctypes import wintypes as wt

from .device import Adapter
from .dxgi import Card, devices

COUNTERS = {
    "engine": r"\GPU Engine(*)\Utilization Percentage",
    "dedicated": r"\GPU Adapter Memory(*)\Dedicated Usage",
    "shared": r"\GPU Adapter Memory(*)\Shared Usage",
}
INSTANCE = re.compile(r"luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys_(\d+)(?:_eng_(\d+))?", re.I)
PDH_FMT_DOUBLE = 0x200
PDH_MORE_DATA = 0x800007D2


class DoubleValue(ct.Structure):
    _fields_ = [("status", wt.DWORD), ("number", ct.c_double)]


class CounterItem(ct.Structure):
    _fields_ = [("name", wt.LPWSTR), ("value", DoubleValue)]


def aggregate(cards: list[Card], counters: dict[str, list[tuple[str, float]]]) -> list[Adapter]:
    engines: dict[str, dict[tuple[str, str], float]] = defaultdict(lambda: defaultdict(float))
    memory: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for kind, entries in counters.items():
        for name, value in entries:
            match = INSTANCE.search(name.lower())
            if not match:
                continue
            luid, physical, engine = match.groups()
            if kind == "engine" and engine is not None:
                engines[luid][physical, engine] += value
            elif kind != "engine":
                memory[luid][kind] += int(value)
    items = []
    for card in cards:
        usage = engines.get(card.luid)
        ram = memory.get(card.luid, {})
        # Several processes can run on one engine. Independent engines can overlap.
        value = round(min(100.0, max(usage.values())), 1) if usage else None
        items.append(
            Adapter(
                card.identity,
                card.name,
                "DXGI / PDH",
                value,
                ram.get("dedicated"),
                card.total or None,
                shared=ram.get("shared"),
            )
        )
    return items


class Windows:
    def __init__(self) -> None:
        self.cards: list[Card] = []
        self.query = wt.HANDLE()
        self.handles: dict[str, wt.HANDLE] = {}
        lib = ct.WinDLL("pdh")
        self.open = lib.PdhOpenQueryW
        self.open.argtypes = [wt.LPCWSTR, ct.c_size_t, ct.POINTER(wt.HANDLE)]
        self.add = lib.PdhAddEnglishCounterW
        self.add.argtypes = [wt.HANDLE, wt.LPCWSTR, ct.c_size_t, ct.POINTER(wt.HANDLE)]
        self.collect = lib.PdhCollectQueryData
        self.collect.argtypes = [wt.HANDLE]
        self.array = lib.PdhGetFormattedCounterArrayW
        self.array.argtypes = [
            wt.HANDLE,
            wt.DWORD,
            ct.POINTER(wt.DWORD),
            ct.POINTER(wt.DWORD),
            ct.c_void_p,
        ]
        self.close_query = lib.PdhCloseQuery
        self.close_query.argtypes = [wt.HANDLE]

    def discover(self) -> None:
        self.cards = devices()
        if self.query or not self.cards or self.open(None, 0, ct.byref(self.query)) != 0:
            return
        for kind, path in COUNTERS.items():
            handle = wt.HANDLE()
            if self.add(self.query, path, 0, ct.byref(handle)) == 0:
                self.handles[kind] = handle

    def values(self, counter: wt.HANDLE) -> list[tuple[str, float]]:
        size = wt.DWORD()
        count = wt.DWORD()

        def fetch(buffer: ct.Array | None) -> int:
            return (
                self.array(counter, PDH_FMT_DOUBLE, ct.byref(size), ct.byref(count), buffer)
                & 0xFFFFFFFF
            )

        if fetch(None) != PDH_MORE_DATA or not size.value:
            return []
        buf = ct.create_string_buffer(size.value)
        if fetch(buf) != 0:
            return []
        records = ct.cast(buf, ct.POINTER(CounterItem))
        return [
            (records[i].name, records[i].value.number)
            for i in range(count.value)
            if records[i].value.status in (0, 1)
        ]

    def read(self) -> list[Adapter]:
        samples = {}
        if self.query and self.collect(self.query) == 0:
            samples = {key: self.values(handle) for key, handle in self.handles.items()}
        return aggregate(self.cards, samples)

    def close(self) -> None:
        if self.query:
            self.close_query(self.query)
            self.query = wt.HANDLE()
            self.handles.clear()
