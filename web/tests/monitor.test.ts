import { expect, test, afterEach } from "bun:test";
import { monitor } from "../src/app/monitor";
import { percent, rate, capacity, selected } from "../src/shared/readings";
import { plot } from "../src/shared/trend";
import { choices, defaults } from "../src/shared/strings";
import type { Client, Packet, Point } from "../src/shared/types";

function sample(seq: number, session = "s"): Packet {
  return { session, seq, interval: 1, paused: false, sample: null };
}
const stops: Array<() => void> = [];
afterEach(() => {
  for (const stop of stops.splice(0)) stop();
});
const ready = () => new Promise((resolve) => setTimeout(resolve, 0));
function mockFrame() {
  let resolve!: (p: Packet) => void;
  const stale = new Promise<Packet>((ok) => (resolve = ok));
  const listeners = new Map<string, (value: unknown) => void>();
  const register = (id: string) => (fn: (v: unknown) => void) => {
    listeners.set(id, fn);
    return () => listeners.delete(id);
  };
  const errors: string[] = [];
  const requests: string[] = [];
  let calls = 0;
  const client = {
    ready() {},
    onState: register("push"),
    onLocale: register("locale"),
    onBackend: register("backend"),
    onSettings: register("prefs"),
    onLayoutReady: register("layoutReady"),
    onLayout: register("layout"),
    getSettings: async () => ({ values: {} }),
    patchSettings: async (patch: object) => {
      if (errors.length) throw Error(errors.pop());
      return { values: patch };
    },
    openWindow: async (name: string) => requests.push(name),
    startWindowDrag: async () => requests.push("drag"),
    closeWindow: async () => requests.push("close"),
    state: async () => {
      expect(listeners.has("push")).toBe(true);
      return ++calls === 1 ? stale : sample(1, "new");
    },
  } as unknown as Client;
  const ui = monitor(client, "en");
  const stop = ui.start();
  stops.push(stop);
  return {
    ui,
    resolve,
    listeners,
    stop,
    requests,
    errors,
    fire: (k: string, v: unknown) => listeners.get(k)!(v),
  };
}

test("subscribes first, ignores superseded snapshots and restarts at the new session's sequence", async () => {
  const { ui, resolve, fire, stop, listeners } = mockFrame();
  fire("push", sample(20));
  fire("push", sample(19));
  resolve(sample(2, "old"));
  await ready();
  expect(ui.packet.value?.seq).toBe(20);
  fire("backend", { state: "failed" });
  expect(ui.status.value).toBe("offline");
  fire("push", sample(50));
  expect(ui.packet.value).toBeNull();
  fire("backend", { state: "active" });
  await ready();
  expect(ui.packet.value?.session).toBe("new");
  fire("layoutReady", { width: 96, dpr: 1 });
  fire("layout", { width: 150, dpr: 2 });
  expect(ui.layout.value?.dpr).toBe(2);
  stop();
  expect(listeners.size).toBe(0);
});

test("settings arriving before the read win, failures preserve preferences and pause is explicit", async () => {
  const { ui, fire, errors } = mockFrame();
  fire("prefs", { toolbarStyle: "numbers", primary: "vram" });
  fire("locale", "zh-CN");
  await ready();
  expect(ui.primary.value.metric).toBe("vram");
  expect(ui.t("title")).toBe("性能监测");
  errors.push("offline");
  await ui.change({ gpu: "offline" });
  expect(ui.failed.value).toBe(true);
  expect(ui.prefs.value.gpu).toBe("");
  await ui.toggle();
  expect(ui.status.value).toBe("paused");
  expect(ui.failed.value).toBe(false);
});

test("pointer activation and keyboard actions address one floating window", async () => {
  const { ui, requests } = mockFrame();
  await ui.open();
  await ui.open();
  ui.drag({ isPrimary: true, button: 2 } as PointerEvent);
  ui.drag({ isPrimary: true, button: 0 } as PointerEvent);
  await ui.close();
  expect(requests).toEqual(["monitor", "monitor", "drag", "close"]);
});

test("missing values, real zeroes and byte scales are distinguishable", () => {
  expect(percent(0)).toBe("0%");
  expect(percent(null)).toBe("—");
  expect(rate(0)).toBe("0 B/s");
  expect(rate(1024 * 1024)).toBe("1 MiB/s");
  expect(capacity(2 ** 30, 2 ** 33)).toBe("1 / 8 GiB");
  expect(capacity(0, 2 ** 33)).toBe("0 B / 8 GiB");
  expect(
    selected({ items: [{ id: "one" }], selected: "gone", issue: "missing" }),
  ).toBeUndefined();
});

test("a missing sample or a sleep splits the trend, a real 0 stays on its baseline", () => {
  const points = [0, 42, null, 50, 60].map(
    (gpu, i) => ({ t: i === 4 ? 13000 : i * 1000, gpu }) as Point,
  );
  const graph = plot(points, "gpu", 1);
  expect(graph.path.match(/M/g)).toHaveLength(3);
  expect(graph.path).toContain(" 100l");
  expect(graph.area.match(/Z/g)).toHaveLength(3);
  expect(plot([], "ram", 5).path).toBe("");
});

test("settings use the manifest's offered time intervals, metrics and styles in both languages", () => {
  expect(choices("interval", "zh").items.map((option) => option.value)).toEqual(
    ["1", "2", "5"],
  );
  for (const locale of ["zh", "en"]) {
    for (const field of [
      "toolbarStyle",
      "floatingStyle",
      "primary",
      "secondary",
    ] as const) {
      expect(choices(field, locale).items.map((o) => o.value)).toContain(
        defaults[field],
      );
    }
  }
});
