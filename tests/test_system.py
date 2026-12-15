import time
from types import SimpleNamespace

import psutil
import pytest
from collectors.system import Cpu, memory
from collectors.volumes import Throughput, local_volumes


def test_live_baselines_and_available_memory():
    cpu = Cpu()
    assert cpu.read()["value"] is None
    time.sleep(0.05)
    sample = cpu.read()
    assert 0 <= sample["value"] <= 100
    assert len(sample["cores"]) == psutil.cpu_count()
    assert cpu.read(reset=True)["issue"] == "baseline"
    ram = memory()
    assert ram["used"] + ram["available"] == ram["total"] > 0
    assert ram["value"] == pytest.approx(psutil.virtual_memory().percent, abs=2)
    volumes = local_volumes()
    assert any(v["total"] and v["total"] > 0 for v in volumes)


def test_rates_handle_changed_device_reset_sleep_and_zeroes():
    rate = Throughput()
    assert rate.delta("one", 1, 1, 5)["issue"] == "baseline"
    assert rate.delta("one", 3, 19, 11) == dict(block="one", read=9, write=3, issue=None)
    assert rate.delta("one", 4, 19, 11)["read"] == 0
    assert rate.delta("one", 5, 1, 6)["issue"] == "reset"
    assert rate.delta("two", 6, 50, 90)["write"] is None
    assert rate.delta("two", 3600, 5100, 900, reset=True)["read"] is None
    assert rate.delta("two", 3605, 5110, 900)["read"] == 2
    assert rate.delta(None, 3606, 6200, 920)["issue"] == "baseline"


def test_disconnected_remote_volumes_skipped_and_unavailable_local_retained(tmp_path, monkeypatch):
    def part(path, filesystem):
        return SimpleNamespace(mountpoint=str(path), device="/dev/a", fstype=filesystem, opts="rw")

    local = tmp_path / "local"
    remote = tmp_path / "remote"
    local.mkdir()
    remote.mkdir()
    monkeypatch.setattr(
        psutil, "disk_partitions", lambda all: [part(local, "ext4"), part(remote, "nfs4")]
    )

    def unavailable(point):
        assert point == str(local)
        raise PermissionError

    monkeypatch.setattr(psutil, "disk_usage", unavailable)
    result = local_volumes()
    assert len(result) == 1 and result[0]["issue"] == "unavailable" and result[0]["free"] is None


def test_unmapped_volume_falls_back_to_whole_machine(monkeypatch):
    def counters(perdisk=False, nowrap=True):
        assert not nowrap
        return {} if perdisk else SimpleNamespace(read_bytes=10, write_bytes=12)

    monkeypatch.setattr(psutil, "disk_io_counters", counters)
    io = Throughput()
    io.read({"block": "unknown"}, 1, False)
    assert io.read({"block": "unknown"}, 2, False) == dict(read=0, write=0, block=None, issue=None)
