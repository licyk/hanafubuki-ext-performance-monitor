import { defineConfig, type Plugin } from "vite";
import vue from "@vitejs/plugin-vue";
import * as hostVue from "vue";
import { hanafubukiExtension } from "@hanafubuki/extension-sdk/vite";

/** Host 0.5.0 native loader import()s the extension URL without an import map.
 * Keep SDK's single-ESM output but bridge its externals to the exact host Vue
 * runtime in both serve and build, including compiler-generated Vue helpers.
 */
function sharedRuntime(): Plugin {
  const modules = {
    vue: { key: "vue", names: Object.keys(hostVue).filter(k => /^[A-Za-z_$][\w$]*$/.test(k) && k !== "default") },
    "@hanafubuki/extension-sdk/ui": { key: "ui", names: ["InfoBar", "StatusBadge", "BaseDropdown", "SettingsGroup", "SettingsRow", "SettingsSwitch"] },
  };
  return {
    name: "performance-shared-host-runtime",
    enforce: "pre",
    configResolved(config) {
      config.build.rollupOptions.external = () => false;
    },
    resolveId(id) { return Object.hasOwn(modules, id) ? "\0monitor-host:" + id : undefined; },
    load(id) {
      if (!id.startsWith("\0monitor-host:")) return;
      const spec = modules[id.slice("\0monitor-host:".length) as keyof typeof modules];
      return `const mod = globalThis.__hanafubukiRuntime?.${spec.key};\nif (!mod) throw Error("Missing Hanafubuki runtime: ${spec.key}");\nexport const { ${spec.names.join(", ")} } = mod;\nexport default mod;`;
    },
  };
}
export default defineConfig({
  plugins: [sharedRuntime(), vue(), hanafubukiExtension({ manifest: "../extension.json" }) as unknown as Plugin],
  build: { outDir: "../dist", emptyOutDir: false },
});
