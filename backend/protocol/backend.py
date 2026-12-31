"""One sampler fans out bounded latest snapshots directly to SSE consumers."""

from __future__ import annotations

import hmac
import json
import logging
import threading
from contextlib import suppress

from hanafubuki_sdk import ExtensionApp, HostClient
from sampling.sampler import Sampler


class MonitorApp(ExtensionApp):
    def __init__(self, host: HostClient | None = None) -> None:
        super().__init__(host)
        self.changed = threading.Condition()
        self.closed = threading.Event()
        self.configure_lock = threading.Lock()
        self.values: dict = {}
        self.packet: dict = {}
        self.revision = 0

        @self.route("/snapshot", "GET")
        def snapshot(_payload: dict, _host: HostClient) -> dict:
            with self.changed:
                return self.snapshot()

        @self.route("/configure")
        def configure(_payload: dict, _host: HostClient) -> dict:
            # Always re-read the authoritative persisted settings, never use a
            # possibly stale HTTP request body from a concurrent window.
            self.load_settings()
            with self.changed:
                return self.snapshot()

    def snapshot(self) -> dict:
        return {"revision": self.revision, "packet": self.packet, "settings": self.values}

    def publish(self, packet: dict) -> None:
        with self.changed:
            self.packet = packet
            self.revision += 1
            self.changed.notify_all()

    def load_settings(self) -> None:
        with self.configure_lock:
            values = self.host.get_settings()
            with self.changed:
                if values != self.values:
                    self.sampler.configure(values)
                    self.values = values
                    self.revision += 1
                    self.changed.notify_all()

    def watch_settings(self) -> None:
        # v2 frontend settings.patch emits a native Tauri event, not a Host
        # Bridge websocket event. Reconcile periodically for external edits,
        # including while sampling is paused; interactive /configure is instant.
        while not self.closed.wait(2):
            try:
                self.load_settings()
            except Exception:
                logging.warning("Could not reconcile performance monitor settings")

    def create_server(self, port: int | None = None):
        server = super().create_server(port)
        app = self
        base = server.RequestHandlerClass

        class Handler(base):
            def authorized(self) -> bool:
                token = self.headers.get("Authorization", "")
                if app.host.host_token and hmac.compare_digest(
                    token, f"Bearer {app.host.host_token}"
                ):
                    return True
                self._send_json(403, {"error": "forbidden"})
                return False

            def do_GET(self) -> None:
                path = self.path.split("?", 1)[0]
                if path == "/health":
                    super().do_GET()
                elif self.authorized():
                    if path == "/stream":
                        self.stream()
                    else:
                        super().do_GET()

            def do_POST(self) -> None:
                if self.authorized():
                    super().do_POST()

            def stream(self) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.connection.settimeout(4)
                revision = -1
                with suppress(OSError):
                    while not app.closed.is_set():
                        with app.changed:
                            changed = app.changed.wait_for(
                                lambda revision=revision: (
                                    revision != app.revision or app.closed.is_set()
                                ),
                                timeout=10,
                            )
                            if app.closed.is_set():
                                break
                            snapshot = app.snapshot()
                            revision = app.revision
                        event = (
                            f"data: {json.dumps(snapshot, separators=(',', ':'))}\n\n"
                            if changed
                            else ": heartbeat\n\n"
                        )
                        # Each client reads the current immutable packet with no
                        # queue; a slow reader cannot block sampling or others.
                        self.wfile.write(event.encode("utf-8"))
                        self.wfile.flush()

        server.RequestHandlerClass = Handler
        return server

    def run(self, port: int | None = None) -> None:
        self.values = self.host.get_settings()
        self.sampler = Sampler(self.publish, self.values)
        with self.changed:
            if not self.packet:
                self.packet = self.sampler.state
        watcher = threading.Thread(target=self.watch_settings, name="monitor-settings", daemon=True)
        watcher.start()
        try:
            super().run(port)
        finally:
            self.closed.set()
            with self.changed:
                self.changed.notify_all()
            self.sampler.stop()
            watcher.join(timeout=3)
