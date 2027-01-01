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
const slots: any[] = [], callbacks: any[] = [], native: any[] = [], registrations: any[] = [], closed: any[] = [];
const packet = { session: "test", seq: 1, sample: null, interval: 1, paused: false };
const snapshot = { revision: 1, packet, settings: {} };
const response = () => new Response(new ReadableStream({ start(controller) {
  controller.enqueue(new TextEncoder().encode(`data: ${JSON.stringify(snapshot)}\n\n`));
} }));
const api = {
  meta: { windowLabel: "main", isExtensionWindow: false, host: { bridgeToken: "fixture" } },
  backend: { url: "http://127.0.0.1:12345", fetch: (_: string, init: any) => { assert.equal(init.headers.Authorization, "Bearer fixture"); return response(); }, json: async () => snapshot },
  settings: { get: async () => ({}), patch: async (values: unknown) => values },
  contribute: {
    slot: (slot: unknown) => { slots.push(slot); return { dispose() {} }; },
    window: (entry: unknown) => { registrations.push(entry); return { dispose() {} }; },
  },
  windows: { open: async (options: unknown) => { native.push(options); return "fixture"; }, close: async (id: string) => { closed.push(id); } },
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
assert.equal(registrations.length, 1);
assert.equal(registrations[0].id, "monitor");
assert.equal(native.length, 0);
assert.equal(typeof slots[0].onActivate, "function");
slots[0].onActivate();
await new Promise(r => setTimeout(r, 10));
assert.equal(native.length, 1);
assert.equal(native[0].id, "monitor");
assert.equal(native[0].frameless, true);
assert.equal(native[0].alwaysOnTop, true);
assert.equal(native[0].component, undefined, "open only the registered native window");
for (const callback of callbacks.splice(0).reverse()) await callback();
assert.deepEqual(closed, ["monitor"]);
api.meta.windowLabel = "ext-win-io-github-licyk-performance-monitor-monitor";
api.meta.isExtensionWindow = true;
await module.default.activate(api);
assert.equal(registrations.length, 2);
assert.equal(registrations[1].id, "monitor");
assert.equal(native.length, 1, "child registration must not reopen its own window");
assert.equal(slots.length, 2, "child must not register shell widgets");
for (const callback of callbacks.splice(0).reverse()) await callback();
assert.deepEqual(closed, ["monitor"], "child teardown does not close its own window again");
console.log("Native ESM loads with shared host Vue; overflow activation and isolated child registration verified.");
