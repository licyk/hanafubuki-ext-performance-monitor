import type { ExtensionApi } from "@hanafubuki/extension-sdk";
import type { Client, Packet, Settings } from "../shared/types";

interface Snapshot {
  revision: number;
  packet: Packet;
  settings: Record<string, unknown>;
}

/** Incremental SSE parser handling arbitrary UTF-8/chunk boundaries. */
export async function* readSnapshots(stream: ReadableStream<Uint8Array>) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      buffer += decoder.decode(value, { stream: true });
      // Reject malformed/unbounded input rather than let a faulty backend grow memory.
      if (buffer.length > 1024 * 1024) throw Error("Monitor stream frame too large");
      let end: number;
      while ((end = buffer.indexOf("\n\n")) !== -1) {
        const block = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        if (block.startsWith("data: ")) yield JSON.parse(block.slice(6)) as Snapshot;
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}

/** One shared direct-backend stream per host JavaScript realm. No core IPC for samples. */
export function backendClient(api: ExtensionApi, open: () => Promise<void>): Client {
  let packetListener: ((packet: Packet) => void) | undefined;
  let settingsListener: ((values: Record<string, unknown>) => void) | undefined;
  let backendListener: ((status: { state: string }) => void) | undefined;
  let stream: AbortController | undefined;
  let reconnect: ReturnType<typeof setTimeout> | undefined;
  let latest: Snapshot | undefined;
  let status: string | undefined;
  function credentials() {
    const token = api.meta.host?.bridgeToken;
    const endpoint = api.backend.url ? new URL(api.backend.url) : null;
    if (!token || !endpoint || endpoint.protocol !== "http:" || endpoint.hostname !== "127.0.0.1" || !endpoint.port) {
      throw Error("Missing supervised loopback backend");
    }
    return { Authorization: `Bearer ${token}` };
  }
  function backendState(next: string) {
    if (status !== next) {
      status = next;
      backendListener?.({ state: next });
    }
  }
  function accept(value: Snapshot) {
    if (!value.packet?.session || !value.settings) return;
    if (latest?.packet.session === value.packet.session && latest.revision >= value.revision) return;
    latest = value;
    backendState("active");
    settingsListener?.(value.settings);
    packetListener?.(value.packet);
  }
  async function connect(controller: AbortController) {
    try {
      const response = await api.backend.fetch("/stream", {
        headers: credentials(),
        redirect: "error",
        signal: controller.signal,
        cache: "no-store",
      });
      if (!response.ok || !response.body) throw Error("Monitor stream unavailable");
      for await (const value of readSnapshots(response.body)) {
        if (controller.signal.aborted) return;
        accept(value);
      }
    } catch {
      // Loss of the network stream is recoverable; preserve only fresh samples.
    } finally {
      if (!controller.signal.aborted) {
        latest = undefined;
        backendState("offline");
        reconnect = setTimeout(() => void connect(controller), 1000);
      }
    }
  }
  return {
    onLocale(fn) {
      const notify = () => fn(document.documentElement.lang || navigator.language);
      const observer = new MutationObserver(notify);
      observer.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
      notify();
      return () => observer.disconnect();
    },
    onBackend(fn) {
      backendListener = fn;
      if (status) fn({ state: status });
      return () => { backendListener = undefined; };
    },
    async state<T>() {
      // A late HTTP snapshot from an old session cannot replace data received
      // from the live stream while this request was in flight.
      const before = latest;
      const value = await api.backend.json<Snapshot>("/snapshot", { headers: credentials(),
        redirect: "error", cache: "no-store" });
      if (!latest || latest === before || latest.packet.session === value.packet.session) accept(value);
      return (latest?.packet ?? value.packet) as T;
    },
    onState<T>(fn: (value: T) => void) {
      packetListener = (packet) => fn(packet as T);
      const controller = new AbortController();
      stream = controller;
      void connect(controller);
      return () => {
        packetListener = undefined;
        stream?.abort();
        stream = undefined;
        clearTimeout(reconnect);
      };
    },
    async getSettings() { return { values: await api.settings.get() }; },
    onSettings(fn) {
      settingsListener = fn;
      return () => { settingsListener = undefined; };
    },
    async patchSettings(patch: Partial<Settings>) {
      const values = await api.settings.patch(patch);
      // Backend watches out-of-band saves too. If the immediate notification
      // fails, the persisted setting is still valid and will be reconciled.
      try {
        accept(await api.backend.json<Snapshot>("/configure", {
          method: "POST",
          redirect: "error",
          headers: { ...credentials(), "Content-Type": "application/json" },
          body: "{}",
        }));
      } catch { /* reconcile on next stream reconnect */ }
      return { values };
    },
    openWindow: open,
    closeWindow: () => api.windows.close("monitor"),
    startWindowDrag: () => api.windows.startDrag("monitor"),
  };
}
