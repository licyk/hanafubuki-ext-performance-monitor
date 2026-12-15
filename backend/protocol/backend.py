"""The settings subscription controls the only source of UI snapshots."""

from __future__ import annotations

from contextlib import suppress
from typing import Any

from hanafubuki_extension import Handler, Host, RpcError
from sampling.sampler import Sampler


class Backend(Handler):
    sampler: Sampler | None = None

    def activate(self, host: Host) -> None:
        host.events_subscribe({"topics": ["settings"]})

        def push(state: dict) -> None:
            with suppress(RpcError):
                host.emit_state(state)

        self.sampler = Sampler(push, host.settings_get()["values"])

    def ui_state(self, host: Host, context: dict[str, Any]) -> dict:
        return self.sampler.state if self.sampler else {}

    def notification(self, host: Host, method: str, params: Any) -> None:
        if method == "event" and params.get("topic") == "settings" and self.sampler:
            self.sampler.configure(params["data"]["values"])

    def deactivate(self, host: Host) -> None:
        if self.sampler:
            self.sampler.stop()
            self.sampler = None

    def shutdown(self, host: Host) -> None:
        self.deactivate(host)
