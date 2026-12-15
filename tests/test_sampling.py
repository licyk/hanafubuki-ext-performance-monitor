import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

from guest_host import ExtensionGuest
from sampling.metrics import History, select
from sampling.probe import Probe
from sampling.sampler import Sampler

ROOT = Path(__file__).resolve().parents[1]


def test_minute_keeps_holes_and_never_mixes_gpus():
    history = History()
    item = {
        "cpu": {"value": 22},
        "ram": {"value": 37},
        "gpu": select([{"id": "a", "value": 75}], "", None),
        "storage": select([{"id": "/", "value": 46}], "", None),
    }
    for i in range(120):
        history.add({**item, "timestamp": i * 1000})
    rows = history.add({**item, "timestamp": 120000, "gpu": select([], "", "timeout")})
    assert len(rows) == 61 and rows[0]["t"] == 60000
    assert rows[-2]["gpu"] == 75 and rows[-1]["gpu"] is None
    newer = history.add(
        {**item, "timestamp": 121000, "gpu": select([{"id": "b", "value": 0}], "", None)}
    )
    assert newer[-2]["gpu"] is None and newer[-3]["disk"] == 46 and newer[-3]["gpu"] is None
    assert newer[-1]["gpu"] == 0
    assert rows[-2]["gpu"] == 75
    assert len(history.add({**item, "timestamp": 200000})) == 1
    assert select([{"id": "b"}], "a", None)["issue"] == "missing"


def test_delayed_driver_has_a_single_inflight_request_and_recovers_without_blocking():
    gate = threading.Event()
    calls = []

    def read(now):
        calls.append(now)
        gate.wait(3)
        if now == 2:
            raise OSError
        return [{"id": "ok"}]

    probe = Probe("slow", read)
    try:
        probe.request(1)
        assert probe.latest(time.monotonic() + 0.03) == ([], "timeout")
        probe.request(1.5)
        gate.set()
        assert probe.latest(time.monotonic() + 1) == ([{"id": "ok"}], None)
        assert calls == [1]
        probe.request(2)
        assert probe.latest(time.monotonic() + 1) == ([], "unavailable")
        probe.request(3)
        assert probe.latest(time.monotonic() + 1)[0][0]["id"] == "ok"
    finally:
        probe.stop()
    assert not probe.thread.is_alive()


def test_one_sampler_pauses_without_republishing_and_resets_baselines_on_resume():
    states = queue.Queue()
    sampler = Sampler(states.put, {})
    try:
        first = states.get(timeout=3)
        assert first["sample"]["cpu"]["value"] is None
        second = states.get(timeout=3)
        assert second["sample"]["cpu"]["value"] is not None
        assert len(second["sample"]["history"]) == 2
        sampler.configure({"paused": True})
        paused = states.get(timeout=2)
        assert paused["paused"] and paused["sample"] is second["sample"]
        time.sleep(1.1)
        assert states.empty()
        sampler.configure({"interval": "5"})
        resumed = states.get(timeout=2)
        assert resumed["seq"] == paused["seq"] + 1
        assert resumed["interval"] == 5 and resumed["sample"]["traffic"]["issue"] == "baseline"
    finally:
        sampler.stop()
    assert not sampler.thread.is_alive()
    assert not any(t.name.startswith("monitor-") for t in threading.enumerate())


def test_one_guest_serves_both_frames_and_pushes_bounded_latest_state():
    process = subprocess.Popen(
        [sys.executable, str(ROOT / "backend" / "main.py")],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    updates = queue.Queue()

    def reply(method, params):
        if method == "settings.get":
            return {"result": {"values": {"interval": "1"}}}
        if method == "events.subscribe":
            assert params == {"topics": ["settings"]}
            return {"result": params}
        assert method == "$notify" and params["method"] == "ui.emit"
        updates.put(params["params"]["state"])
        return {"result": {}}

    guest = ExtensionGuest(process, reply)
    try:
        info = guest.call("initialize", {"protocolVersion": 2})["result"]
        assert "ui" in info["hooks"]
        assert guest.call("activate") == {"result": {}}
        pushed = updates.get(timeout=5)
        first = guest.call("ui.state", {"context": {}})["result"]
        second = guest.call("ui.state", {"context": {}})["result"]
        assert pushed == first == second
        assert len(json.dumps(first).encode()) < 256 * 1024
        assert updates.get(timeout=3)["seq"] == first["seq"] + 1
        assert guest.call("deactivate") == {"result": {}}
    finally:
        guest.close()
