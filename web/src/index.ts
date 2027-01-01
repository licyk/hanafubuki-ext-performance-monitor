import { defineExtension, type Disposable } from "@hanafubuki/extension-sdk";
import { defineComponent, h, onMounted, ref } from "vue";
import { backendClient } from "./app/client";
import { monitor } from "./app/monitor";
import Toolbar from "./features/toolbar/Toolbar.vue";
import Floating from "./features/floating/Floating.vue";
import Settings from "./features/settings/Settings.vue";
import Icon from "./shared/Icon.vue";
import "./app/style.css";

export default defineExtension({
  async activate(api) {
    const locale = () => document.documentElement.lang || navigator.language;
    const title = () => locale().startsWith("zh") ? "性能监控" : "Performance monitor";
    const open = async () => {
      await api.windows.open({
        id: "monitor", title: title(),
        width: 378, height: 358, frameless: true, alwaysOnTop: true,
      });
    };
    const model = monitor(backendClient(api, open), locale());
    // Registered components all share one model and stream in each realm. The
    // separate native webview uses its own realm and subscribes to the same sampler.
    const ToolbarView = defineComponent({ inheritAttrs: false, setup: () => () =>
      h("div", { class: "hf-perf hf-perf-toolbar" }, h(Toolbar, { model })) });
    const SettingsView = defineComponent({ inheritAttrs: false, setup: () => () =>
      h("div", { class: "hf-perf" }, h(Settings, { model })) });
    const FloatingView = defineComponent({ inheritAttrs: false, setup() {
      const container = ref<HTMLElement | null>(null);
      onMounted(() => container.value?.focus({ preventScroll: true }));
      return () => h("div", {
        ref: container, class: "hf-perf hf-perf-floating", tabindex: -1,
        onKeydown: (event: KeyboardEvent) => {
          if (event.key === "Escape" && !event.defaultPrevented) {
            event.stopPropagation();
            void model.close();
          }
        },
      }, h(Floating, { model }));
    } });
    const SectionIcon = defineComponent({ setup: () => () => h(Icon, { name: "activity" }) });
    api.contribute.window({ id: "monitor", component: FloatingView });
    api.onDispose(model.start());
    // Floating shell loads only this owning extension. It registers the view
    // with its local monitor model, without reopening itself or adding slots.
    if (api.meta.isExtensionWindow) return;
    let slots: Disposable[] = [];
    function register() {
      slots.forEach((slot) => slot.dispose());
      slots = [
        api.contribute.slot({ id: "meters", slot: "titlebar:right", title: title(), order: 10, component: ToolbarView, onActivate: () => { void model.open(); } }),
        api.contribute.slot({ id: "preferences", slot: "settings:sections", title: title(), icon: SectionIcon, order: 10, component: SettingsView }),
      ];
    }
    register();
    const observer = new MutationObserver(register);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
    api.onDispose(() => { observer.disconnect(); slots.forEach((slot) => slot.dispose()); });
    if (api.meta.windowLabel === "main") api.onDispose(() => api.windows.close("monitor").catch(() => undefined));
  },
});
