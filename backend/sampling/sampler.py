"""One worker owns the rates, the latest immutable snapshot and the publish sequence."""

from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable

from .metrics import Metrics, Options


class Sampler:
    def __init__(self, emit: Callable[[dict], None], values: dict) -> None:
        self.options = Options.read(values)
        self.emit = emit
        self.closed = False
        self.changed = threading.Event()
        self.state: dict = {
            "session": uuid.uuid4().hex,
            "seq": 0,
            "paused": self.options.paused,
            "interval": self.options.interval,
            "sample": None,
        }
        self.thread = threading.Thread(name="monitor-sampler", target=self.run, daemon=True)
        self.thread.start()

    def configure(self, values: dict) -> None:
        options = Options.read(values)
        if self.options != options:
            self.options = options
            self.changed.set()

    def publish(self, options: Options, sample: dict | None) -> None:
        if self.closed:
            return
        self.state = {
            "session": self.state["session"],
            "seq": self.state["seq"] + 1,
            "interval": options.interval,
            "paused": options.paused,
            "sample": sample,
        }
        self.emit(self.state)

    def run(self) -> None:
        metrics = Metrics()
        last = None
        try:
            while not self.closed:
                self.changed.clear()
                if self.closed:
                    break
                options = self.options
                if options.paused:
                    self.publish(options, self.state["sample"])
                    last = None
                    self.changed.wait()
                    continue
                start = time.monotonic()
                wall = time.time()
                reset = last is None or abs(wall - last) > options.interval * 2.5
                sample = metrics.sample(options, reset)
                last = wall
                self.publish(options, sample)
                self.changed.wait(max(0, options.interval - (time.monotonic() - start)))
        finally:
            metrics.close()

    def stop(self) -> None:
        self.closed = True
        self.changed.set()
        self.thread.join(timeout=5)
