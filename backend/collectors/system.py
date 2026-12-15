"""Non-blocking, per-sampler CPU baselines and available-memory accounting."""

import psutil


class Cpu:
    def __init__(self) -> None:
        self.primed = False

    def read(self, reset: bool = False) -> dict:
        try:
            total = psutil.cpu_percent(interval=None)
            cores = psutil.cpu_percent(interval=None, percpu=True)
        except (OSError, psutil.Error):
            self.primed = False
            return {"value": None, "cores": [], "issue": "unavailable"}
        first = not self.primed or reset
        self.primed = True
        return {
            "value": None if first else total,
            "cores": [] if first else cores,
            "issue": "baseline" if first else None,
        }


def memory() -> dict:
    try:
        ram = psutil.virtual_memory()
        used = ram.total - ram.available
        return {
            "total": ram.total,
            "available": ram.available,
            "used": used,
            "value": round(used * 100 / ram.total, 1),
            "issue": None,
        }
    except (OSError, psutil.Error, ZeroDivisionError):
        return {
            "total": None,
            "available": None,
            "used": None,
            "value": None,
            "issue": "unavailable",
        }
