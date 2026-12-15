import sys

import pytest
from collectors.graphics.drm import Drm
from collectors.graphics.nvidia import Nvidia, parse_smi


def test_smi_uses_ids_and_keeps_unknown_different_from_zero():
    items = parse_smi(
        'GPU-a, "NVIDIA, A", 0, 0, 24576, 45\nGPU-b, B, N/A, 45, 8192, [N/A]\ninvalid'
    )
    assert items[0].name == "NVIDIA, A"
    assert items[0].total == 24 * 1024**3 and items[0].project()["vram"] == 0
    assert items[0].value == 0
    assert items[1].id == "GPU-b"
    assert items[1].value is None and items[1].temperature is None


def test_drm_device_survives_card_renumbering_and_partial_counters(tmp_path):
    node = tmp_path / "pci-device-0f"
    sensor = node / "hwmon" / "hwmon2"
    sensor.mkdir(parents=True)
    for file, value in {
        "vendor": "0x1002",
        "product_name": "AMD Radeon",
        "gpu_busy_percent": "73",
        "mem_info_vram_total": "8192",
        "mem_info_vram_used": "2048",
    }.items():
        (node / file).write_text(value)
    (sensor / "temp1_input").write_text("58100")
    card = tmp_path / "card1"
    card.mkdir()
    try:
        (card / "device").symlink_to(node, target_is_directory=True)
    except OSError:
        pytest.skip("directory symlinks unavailable")
    drm = Drm(tmp_path)
    drm.discover()
    item = drm.read()[0]
    assert item.temperature == 58.1 and item.value == 73 and item.project()["vram"] == 25
    card.rename(tmp_path / "card8")
    (node / "gpu_busy_percent").unlink()
    drm.discover()
    partial = drm.read()[0]
    assert partial.id == item.id and partial.value is None and partial.used == 2048
    node.rename(tmp_path / "removed")
    assert not drm.read()


@pytest.mark.skipif(sys.platform == "darwin", reason="NVML is unavailable on macOS")
def test_live_nvidia_or_graceful_absence():
    probe = Nvidia()
    try:
        probe.discover()
        items = probe.read()
        assert len(items) == len({d.id for d in items})
        assert all(d.total is None or d.total > 0 for d in items)
        for item in items:
            if item.reserved is not None:
                assert item.used is not None and item.total is not None
                assert item.used + item.reserved <= item.total
        assert [d.id for d in probe.read()] == [d.id for d in items]
    finally:
        probe.close()
    assert probe.lib is None and probe.devices == []
