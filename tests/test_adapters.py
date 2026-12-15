import time

from collectors.graphics.catalog import Catalog
from collectors.graphics.dxgi import Card
from collectors.graphics.macos import sample
from collectors.graphics.pdh import aggregate


def test_per_engine_counters_are_grouped_by_luid_and_engine_before_taking_the_peak():
    a = "0x00000000_0x000009b0"
    b = "0x00000000_0x00194093"
    adapters = [Card(a, "Device", 1, 12288, "a"), Card(b, "Device", 2, 256, "b")]

    def engine(pid, luid, index):
        return f"pid_{pid}_luid_{luid}_phys_0_eng_{index}_engtype_Compute"

    data = aggregate(
        adapters,
        {
            "engine": [
                (engine(15, a, 0), 22.5),
                (engine(18, a, 0), 60),
                (engine(18, a, 2), 67),
                (engine(4, b, 2), 0),
            ],
            "dedicated": [(f"luid_{a}_phys_0", 4100)],
            "shared": [(f"luid_{b}_phys_0", 54)],
        },
    )
    assert data[0].value == 82.5 and data[0].used == 4100
    assert data[1].value == 0 and data[1].shared == 54 and data[1].used is None
    assert all(d.value is None for d in aggregate(adapters, {}))


def test_mac_device_statistics_do_not_substitute_renderer_load_or_process_memory():
    registry = [
        {
            "IOClass": "AGXAccelerator",
            "IORegistryEntryID": 101,
            "PerformanceStatistics": {
                "Device Utilization %": 0,
                "Renderer Utilization %": 15,
                "In use system memory": 450,
            },
        }
    ]
    displays = [{"sppci_model": "Apple M4", "sppci_vendor": "sppci_vendor_Apple"}]
    apple = sample(registry, displays)[0]
    assert apple.unified and apple.used is None and apple.total is None
    assert apple.name == "Apple M4" and apple.value == 0 and apple.shared == 450
    assert sample([], displays)[0].value is None
    assert (
        sample(
            [
                {
                    "IOClass": "IntelAccelerator",
                    "PerformanceStatistics": {"Renderer Utilization %": 41},
                }
            ],
            [],
        )[0].value
        is None
    )


def test_current_platform_queries_and_closes_its_drivers():
    catalog = Catalog()
    try:
        one = catalog.read(time.monotonic())
        two = catalog.read(time.monotonic())
        print(
            "Available GPU counters:",
            [
                (
                    card["source"],
                    [
                        key
                        for key in ("value", "total", "used", "temperature", "shared")
                        if card[key] is not None
                    ],
                )
                for card in two
            ],
        )
        assert len({card["id"] for card in one}) == len(one)
        for card in two:
            assert card["value"] is None or 0 <= card["value"] <= 100
            assert card["name"] and card["source"]
    finally:
        catalog.close()
    assert not catalog.drivers
