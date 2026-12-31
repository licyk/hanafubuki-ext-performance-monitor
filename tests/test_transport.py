"""Exercise the actual supervised process against a mock v2 Host Bridge."""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "test-bridge-token"


def test_two_streams_share_sampler_and_settings(tmp_path):
    values = {"interval": "1"}

    class Host(BaseHTTPRequestHandler):
        def do_POST(self):
            assert self.headers["Authorization"] == f"Bearer {TOKEN}"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert body["method"] == "extensions.settings.get"
            raw = json.dumps({"result": values}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *_args):
            pass

    host = ThreadingHTTPServer(("127.0.0.1", 0), Host)
    thread = threading.Thread(target=host.serve_forever, daemon=True)
    thread.start()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = {
        **os.environ,
        "HANAFUBUKI_EXT_ID": "io.github.licyk.performance-monitor",
        "HANAFUBUKI_EXT_PORT": str(port),
        "HANAFUBUKI_EXT_DATA": str(tmp_path),
        "HANAFUBUKI_HOST_URL": f"http://127.0.0.1:{host.server_port}",
        "HANAFUBUKI_HOST_TOKEN": TOKEN,
    }

    def get(path, auth=True, body=None):
        headers = {"Authorization": f"Bearer {TOKEN}"} if auth else {}
        return urllib.request.urlopen(
            urllib.request.Request(url + path, headers=headers, data=body), timeout=12
        )

    def read_event(stream):
        while line := stream.readline():
            if line.startswith(b"data: "):
                payload = json.loads(line[6:])
                assert stream.readline() == b"\n"
                return payload
        pytest.fail("stream unexpectedly closed")

    process = subprocess.Popen([sys.executable, str(ROOT / "backend/main.py")], env=env)
    try:
        for _ in range(100):
            try:
                with get("/health", auth=False) as response:
                    assert json.load(response)["ok"]
                break
            except OSError:
                time.sleep(0.1)
        else:
            pytest.fail("backend never started")
        for path in ("/snapshot", "/stream", "/configure"):
            with pytest.raises(urllib.error.HTTPError) as err:
                get(path, auth=False, body=b"{}" if path == "/configure" else None)
            assert err.value.code == 403
            err.value.close()
        with ExitStack() as stack:
            a = stack.enter_context(get("/stream"))
            b = stack.enter_context(get("/stream"))
            first, second = read_event(a), read_event(b)
            assert first["packet"]["session"] == second["packet"]["session"]
            assert len(json.dumps(second).encode()) < 256 * 1024
            updated = read_event(a)
            assert updated["packet"]["seq"] > first["packet"]["seq"]
            with get("/snapshot") as response:
                assert json.load(response)["packet"]["seq"] >= updated["packet"]["seq"]
            values.update(paused=True, toolbarStyle="numbers")
            with get("/configure", body=b"{}") as response:
                assert json.load(response)["settings"]["paused"]
            for _ in range(5):
                paused = read_event(a)
                if paused["packet"]["paused"]:
                    break
            else:
                pytest.fail("pause did not reach sampler")
            assert paused["settings"]["toolbarStyle"] == "numbers"
            # External preference changes still propagate while paused.
            values["toolbarStyle"] = "bars"
            while (new := read_event(b))["settings"].get("toolbarStyle") != "bars":
                pass
            assert new["packet"]["paused"]
            assert new["packet"]["session"] == paused["packet"]["session"]
    finally:
        process.terminate()
        process.wait(timeout=10)
        host.shutdown()
        host.server_close()
        thread.join(timeout=3)
