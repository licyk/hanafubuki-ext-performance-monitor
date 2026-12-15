"""Resolve Windows performance counter LUIDs to physical DXGI adapters."""

from __future__ import annotations

import ctypes as ct
import uuid
from ctypes import wintypes as wt
from dataclasses import dataclass
from typing import Any


@dataclass
class Card:
    luid: str
    name: str
    vendor: int
    total: int
    identity: str


class Description(ct.Structure):
    _fields_ = [
        ("description", wt.WCHAR * 128),
        ("vendor", wt.UINT),
        ("device", wt.UINT),
        ("subsystem", wt.UINT),
        ("revision", wt.UINT),
        ("dedicated", ct.c_size_t),
        ("system", ct.c_size_t),
        ("shared", ct.c_size_t),
        ("low", wt.DWORD),
        ("high", wt.LONG),
        ("flags", wt.UINT),
    ]


def method(interface: ct.c_void_p, slot: int, *arguments: Any) -> Any:
    table = ct.cast(interface, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
    return ct.WINFUNCTYPE(wt.LONG, ct.c_void_p, *arguments)(table[slot])


def devices() -> list[Card]:
    dxgi = ct.WinDLL("dxgi")
    create = dxgi.CreateDXGIFactory1
    create.argtypes = [ct.c_void_p, ct.POINTER(ct.c_void_p)]
    create.restype = wt.LONG
    factory = ct.c_void_p()
    iid = uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le
    if create(iid, ct.byref(factory)) < 0:
        return []
    result = []
    counts: dict[str, int] = {}
    try:
        # IDXGIFactory1::EnumAdapters1, IDXGIAdapter1::GetDesc1, IUnknown::Release.
        enum = method(factory, 12, wt.UINT, ct.POINTER(ct.c_void_p))
        adapter = ct.c_void_p()
        index = 0
        while enum(factory, index, ct.byref(adapter)) == 0:
            index += 1
            try:
                desc = Description()
                describe = method(adapter, 10, ct.POINTER(Description))
                if describe(adapter, ct.byref(desc)) < 0 or desc.flags & 2:
                    continue
                luid = f"0x{desc.high & 0xFFFFFFFF:08x}_0x{desc.low:08x}"
                type_id = f"{desc.vendor:04x}:{desc.device:04x}:{desc.subsystem:08x}"
                ordinal = counts.get(type_id, 0)
                counts[type_id] = ordinal + 1
                result.append(
                    Card(
                        luid,
                        desc.description,
                        desc.vendor,
                        desc.dedicated,
                        f"dxgi:{type_id}:{ordinal}",
                    )
                )
            finally:
                method(adapter, 2)(adapter)
    finally:
        method(factory, 2)(factory)
    return result
