<script setup lang="ts">
import { InfoBar, StatusBadge } from "@hanafubuki/extension-sdk/ui";
import type { Monitor } from "../../app/monitor";
import Icon from "../../shared/Icon.vue";
import Preferences from "./Preferences.vue";
import Details from "../floating/Details.vue";
import Dashboard from "../floating/Dashboard.vue";
import Toolbar from "../toolbar/Toolbar.vue";
const { model } = defineProps<{ model: Monitor }>();
const { t, status, failed, clock, layout } = model;
</script>
<template>
  <main
    class="stack prefs"
    :class="layout?.density"
    :style="{
      '--preview-width':
        Math.min(
          160,
          Math.max(96, Math.round((layout?.width ?? 1000) * 0.15)),
        ) + 'px',
    }"
  >
    <header class="line between wrap">
      <div class="line wrap">
        <h2>{{ t("title") }}</h2>
        <StatusBadge :tone="status === 'live' ? 'success' : 'warning'" dot>{{
          t(status)
        }}</StatusBadge><span class="muted">{{ clock }}</span>
      </div>
      <button class="btn btn-primary" @click="model.open">
        <Icon name="panels-top-left" />{{ t("open") }}
      </button>
    </header>
    <InfoBar v-if="failed" severity="error" :message="t('error')"
      ><template #action
        ><button class="btn btn-sm" @click="model.retry">
          {{ t("retry") }}
        </button></template
      ></InfoBar
    >
    <div class="columns">
      <Preferences :model="model" />
      <section class="stack">
        <h3>{{ t("preview") }}</h3>
        <div class="surface-card stack preview">
          <div class="line wrap between">
            <b>{{ t("toolbar") }}</b>
            <div class="toolbar-preview"><Toolbar :model="model" /></div>
          </div>
          <p class="muted">{{ t("toolbarHint") }}</p>
          <h3>{{ t("floating") }}</h3>
          <div class="preview-board"><Dashboard :model="model" /></div>
        </div>
      </section>
    </div>
    <h3>{{ t("details") }}</h3>
    <Details :model="model" />
  </main>
</template>
<style scoped>
.prefs {
  gap: var(--space-4);
  container: preferences / inline-size;
  padding: var(--space-1);
}
.columns {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-4);
}
.preview {
  padding: var(--space-3);
}
.toolbar-preview {
  width: var(--preview-width);
  border: 1px solid var(--stroke-divider);
  border-radius: var(--radius-control);
  background: var(--fill-layer-solid);
}
.preview-board {
  height: 282px;
  container: monitor / inline-size;
}
@container preferences (min-width:780px) {
  .columns {
    grid-template-columns: minmax(0, 1fr) minmax(300px, 38%);
  }
}
@container preferences (max-width:379px) {
  .preview {
    padding: var(--space-2);
  }
  .preview-board {
    height: 312px;
  }
}
</style>
