import * as vue from "vue";
import { strict as assert } from "node:assert";

const source = await Bun.file("../dist/index.js").text();
assert.ok(!/^\s*import\s/m.test(source), "production ESM must not contain unresolved bare imports");
assert.ok(source.includes("__hanafubukiRuntime"));
assert.ok(source.length < 150_000, "do not duplicate the Vue runtime");
const stub = vue.defineComponent({ setup: () => () => null });
const g = globalThis as any;
g.__hanafubukiRuntime = { vue, ui: Object.fromEntries(["InfoBar", "StatusBadge", "BaseDropdown", "SettingsGroup", "SettingsRow", "SettingsSwitch"].map(name => [name, stub])) };
g.document = { documentElement: { lang: "zh" } };
g.window = { location: { hash: "#/" } };
g.MutationObserver = class { observe() {} disconnect() {} };
const module = await import(new URL("../../dist/index.js", import.meta.url).href);
const slots: any[] = [], callbacks: any[] = [], native: any[] = [];
const packet = { session: "test", seq: 1, sample: null, interval: 1, paused: false };
const snapshot = { revision: 1, packet, settings: {} };
const response = () => new Response(new ReadableStream({ start(controller) {
  controller.enqueue(new TextEncoder().encode(`data: ${JSON.stringify(snapshot)}\n\n`));
} }));
const api = {
  meta: { host: { bridgeToken: "fixture" } },
  backend: { url: "http://127.0.0.1:12345", fetch: (_: string, init: any) => { assert.equal(init.headers.Authorization, "Bearer fixture"); return response(); }, json: async () => snapshot },
  settings: { get: async () => ({}), patch: async (values: unknown) => values },
  contribute: { slot: (slot: unknown) => { slots.push(slot); return { dispose() {} }; } },
  windows: { open: async (options: unknown) => { native.push(options); return "fixture"; }, close: async () => {} },
  onDispose: (fn: unknown) => { callbacks.push(fn); return { dispose() {} }; },
};
// Ensure stream reader can exit when our mock frontend teardown aborts.
api.backend.fetch = (_: string, init: any) => {
  assert.equal(init.headers.Authorization, "Bearer fixture");
  return new Response(new ReadableStream({ start(controller) {
    controller.enqueue(new TextEncoder().encode(`data: ${JSON.stringify(snapshot)}\n\n`));
    init.signal.addEventListener("abort", () => controller.close(), { once: true });
  } }));
};
await module.default.activate(api);
await new Promise(r => setTimeout(r, 10));
assert.deepEqual(slots.map(s => [s.slot, s.title]), [["titlebar:right", "性能监控"], ["settings:sections", "性能监控"]]);
assert.equal(native.length, 0);
for (const callback of callbacks.splice(0).reverse()) await callback();
g.window.location.hash = "#/ext-window/io.github.licyk.performance-monitor/monitor";
await module.default.activate(api);
assert.equal(native.length, 1);
assert.equal(native[0].id, "monitor");
assert.equal(native[0].frameless, true);
assert.equal(native[0].alwaysOnTop, true);
for (const callback of callbacks.splice(0).reverse()) await callback();
console.log("Native ESM loads with shared host Vue; slot and child window registrations verified.");
