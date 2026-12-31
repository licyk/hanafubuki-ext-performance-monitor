"""Start the performance monitor's supervised loopback HTTP service."""

import sys

sys.dont_write_bytecode = True

from protocol.backend import MonitorApp  # noqa: E402

if __name__ == "__main__":
    MonitorApp().run()
