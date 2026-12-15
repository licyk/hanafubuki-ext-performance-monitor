import { computed, ref, shallowRef } from "vue";
import type { FrameLayout } from "@hanafubuki/extension-sdk/frame";
import type { Client, Packet, Settings } from "../shared/types";
import { defaults, translate, type Key } from "../shared/strings";
import { readings } from "../shared/readings";

export type Monitor = ReturnType<typeof monitor>;
export function monitor(client: Client, initial: string) {
  const locale = ref(initial);
  const layout = shallowRef<FrameLayout | null>(null);
  const t = (key: Key) => translate(locale.value, key);
  const packet = shallowRef<Packet | null>(null);
  const data = computed(() => packet.value?.sample ?? null);
  const cards = computed(() => readings(data.value, t));
  const prefs = shallowRef<Settings>(defaults);
  const offline = ref(false),
    stale = ref(false),
    failed = ref(false),
    saving = ref(false);
  const paused = computed(() => prefs.value.paused);
  const status = computed<Key>(() =>
    offline.value
      ? "offline"
      : paused.value
        ? "paused"
        : stale.value
          ? "stale"
          : !data.value
            ? "waiting"
            : "live",
  );
  const primary = computed(() => cards.value[prefs.value.primary]);
  const secondary = computed(() => cards.value[prefs.value.secondary]);
  const clock = computed(() =>
    data.value
      ? new Date(data.value.timestamp).toLocaleTimeString(locale.value, {
          hour12: false,
        })
      : "—",
  );
  let timer: ReturnType<typeof setTimeout> | undefined;
  let epoch = 0,
    version = 0,
    disposed = false;

  function accept(next: Packet) {
    if (!next?.session || offline.value || disposed) return;
    if (packet.value?.session === next.session && packet.value.seq >= next.seq)
      return;
    packet.value = next;
    clearTimeout(timer);
    stale.value = false;
    if (!next.paused) {
      const expiry =
        (next.sample?.timestamp ?? Date.now()) +
        Math.max(3500, next.interval * 2600);
      timer = setTimeout(
        () => (stale.value = true),
        Math.max(0, expiry - Date.now()),
      );
    }
  }
  function settings(values: Record<string, unknown>) {
    version++;
    prefs.value = { ...defaults, ...values };
  }
  async function refresh() {
    const request = ++epoch;
    const before = packet.value;
    try {
      const next = await client.state<Packet>();
      if (
        request === epoch &&
        (!packet.value ||
          packet.value === before ||
          packet.value.session === next.session)
      )
        accept(next);
    } catch {
      if (request === epoch && packet.value === before) stale.value = true;
    }
  }
  async function loadPreferences() {
    const current = version;
    try {
      const result = await client.getSettings();
      if (!disposed && current === version) settings(result.values);
    } catch {
      if (!disposed && current === version) failed.value = true;
    }
  }
  async function change(patch: Partial<Settings>) {
    if (saving.value) return;
    saving.value = true;
    failed.value = false;
    try {
      settings((await client.patchSettings(patch)).values);
    } catch {
      failed.value = true;
    } finally {
      saving.value = false;
    }
  }
  async function perform(action: () => Promise<void>) {
    failed.value = false;
    try {
      await action();
    } catch {
      failed.value = true;
    }
  }
  function start() {
    const resize = (box: FrameLayout) => (layout.value = box);
    const stop = [
      client.onLayoutReady(resize),
      client.onLayout(resize),
      client.onLocale((lang) => (locale.value = lang)),
      client.onSettings(settings),
      client.onState<Packet>(accept),
      client.onBackend((backend) => {
        const wasOffline = offline.value;
        offline.value = backend.state !== "active";
        if (offline.value) {
          epoch++;
          clearTimeout(timer);
          packet.value = null;
        } else if (wasOffline) void refresh();
      }),
    ];
    client.ready();
    void refresh();
    void loadPreferences();
    return () => {
      disposed = true;
      clearTimeout(timer);
      epoch++;
      stop.forEach((off) => off());
    };
  }
  return {
    start,
    packet,
    data,
    locale,
    t,
    prefs,
    cards,
    clock,
    layout,
    primary,
    secondary,
    paused,
    status,
    saving,
    failed,
    change,
    retry: () => {
      failed.value = false;
      void refresh();
      void loadPreferences();
    },
    open: () => perform(() => client.openWindow("monitor")),
    close: () => perform(client.closeWindow),
    toggle: () => change({ paused: !paused.value }),
    drag: (event: PointerEvent) => {
      if (event.button === 0 && event.isPrimary)
        void perform(client.startWindowDrag);
    },
  };
}
