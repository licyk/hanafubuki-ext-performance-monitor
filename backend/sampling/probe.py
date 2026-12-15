"""Bound the wait for device I/O and keep each driver on a single worker thread."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable


class Probe:
    def __init__(
        self,
        name: str,
        read: Callable[[float], list[dict]],
        close: Callable[[], None] | None = None,
    ) -> None:
        self.read = read
        self.close = close
        self.changed = threading.Condition()
        self.pending: float | None = None
        self.unread = False
        self.closed = False
        self.result: tuple[list[dict], str | None] = ([], "baseline")
        self.thread = threading.Thread(name="monitor-" + name, target=self.run, daemon=True)
        self.thread.start()

    def request(self, now: float) -> None:
        with self.changed:
            if self.pending is None and not self.unread and not self.closed:
                self.pending = now
                self.changed.notify()

    def latest(self, deadline: float) -> tuple[list[dict], str | None]:
        with self.changed:
            if not self.changed.wait_for(
                lambda: self.pending is None, max(0, deadline - time.monotonic())
            ):
                return [], "timeout"
            self.unread = False
            return self.result

    def run(self) -> None:
        try:
            while True:
                with self.changed:
                    self.changed.wait_for(lambda: self.pending is not None or self.closed)
                    if self.closed:
                        return
                    now = self.pending
                if now is None:
                    continue
                try:
                    items = self.read(now)
                    issue = None if items else "unavailable"
                except Exception:
                    # An optional device driver must never disable the other counters.
                    items, issue = [], "unavailable"
                with self.changed:
                    self.pending = None
                    self.unread = True
                    self.result = (items, issue)
                    self.changed.notify_all()
        finally:
            if self.close:
                self.close()

    def stop(self) -> None:
        with self.changed:
            self.closed = True
            self.changed.notify_all()
        self.thread.join(timeout=2)
