"""Map a local single-disk volume to the name used for psutil disk counters."""

from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as wt

IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS = 0x560000


class DiskExtent(ct.Structure):
    _fields_ = [("disk", wt.DWORD), ("start", ct.c_longlong), ("length", ct.c_longlong)]


class VolumeExtents(ct.Structure):
    _fields_ = [("count", wt.DWORD), ("first", DiskExtent)]


def physical_disk(point: str) -> str | None:
    if len(point) != 3 or point[1] != ":":
        return None
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.c_void_p, wt.DWORD, wt.DWORD, wt.HANDLE]
    create.restype = wt.HANDLE
    control = kernel.DeviceIoControl
    control.argtypes = [
        wt.HANDLE,
        wt.DWORD,
        ct.c_void_p,
        wt.DWORD,
        ct.c_void_p,
        wt.DWORD,
        ct.POINTER(wt.DWORD),
        ct.c_void_p,
    ]
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    handle = create("\\\\.\\" + point[:2], 0, 3, None, 3, 0, None)
    if handle == ct.c_void_p(-1).value:
        return None
    try:
        extents = VolumeExtents()
        size = wt.DWORD()
        ok = control(
            handle,
            IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS,
            None,
            0,
            ct.byref(extents),
            ct.sizeof(extents),
            ct.byref(size),
            None,
        )
        return f"PhysicalDrive{extents.first.disk}" if ok and extents.count == 1 else None
    finally:
        kernel.CloseHandle(handle)
