<script setup lang="ts">
import { ref } from "vue";
import { InfoBar, StatusBadge } from "@hanafubuki/extension-sdk/ui";
import type { Monitor } from "../../app/monitor";
import Icon from "../../shared/Icon.vue";
import Dashboard from "./Dashboard.vue";
import Details from "./Details.vue";
import Preferences from "../settings/Preferences.vue";
const { model } = defineProps<{ model: Monitor }>();
const { t, prefs, clock, status, paused, saving, failed } = model;
const page = ref<"title" | "settings" | "details">("title");
</script>
<template>
  <main class="float" :aria-label="t('title')">
    <header class="line">
      <button
        v-if="page !== 'title'"
        class="btn btn-icon btn-subtle btn-sm"
        :aria-label="t('back')"
        :title="t('back')"
        @click="page = 'title'"
      >
        <Icon name="arrow-left" />
      </button>
      <div
        class="line grow handle"
        :title="t('drag')"
        @pointerdown="model.drag"
      >
        <Icon name="grip-vertical" />
        <h3 class="clip">{{ t(page) }}</h3>
      </div>
      <button
        class="btn btn-icon btn-subtle btn-sm"
        :aria-label="t(paused ? 'resume' : 'pause')"
        :disabled="saving"
        :title="t(paused ? 'resume' : 'pause')"
        @click="model.toggle"
      >
        <Icon :name="paused ? 'play' : 'pause'" />
      </button>
      <button
        v-if="page !== 'settings'"
        class="btn btn-icon btn-subtle btn-sm"
        :aria-label="t('settings')"
        :title="t('settings')"
        @click="page = 'settings'"
      >
        <Icon name="settings" />
      </button>
      <button
        class="btn btn-icon btn-subtle btn-sm"
        :aria-label="t('close')"
        :title="t('close')"
        @click="model.close"
      >
        <Icon name="x" />
      </button>
    </header>
    <section class="pane" tabindex="0">
      <InfoBar v-if="failed" severity="error" :message="t('error')"
        ><template #action
          ><button class="btn btn-sm" @click="model.retry">
            {{ t("retry") }}
          </button></template
        ></InfoBar
      >
      <Transition name="fade-through" mode="out-in">
        <Dashboard v-if="page === 'title'" :model="model" />
        <Details v-else-if="page === 'details'" :model="model" />
        <Preferences v-else :model="model" compact />
      </Transition>
    </section>
    <footer class="line">
      <StatusBadge
        :tone="
          status === 'live'
            ? 'success'
            : status === 'waiting'
              ? 'neutral'
              : 'warning'
        "
        dot
        >{{ t(status) }}</StatusBadge
      >
      <span class="muted" :title="t('age')">{{ clock }}</span>
      <span
        v-if="prefs.floatingStyle === 'trend' && page === 'title'"
        class="muted grow clip"
        >{{ t("trend") }}</span
      >
      <span v-else class="grow" />
      <button
        v-if="page !== 'details'"
        class="btn btn-sm btn-subtle"
        @click="page = 'details'"
      >
        {{ t("more") }}<Icon name="chevron-right" :size="12" />
      </button>
    </footer>
  </main>
</template>
<style scoped>
.float {
  height: 100%;
  min-height: 0;
  box-sizing: border-box;
  background: var(--fill-layer-solid);
  border: 1px solid var(--stroke-surface);
  border-radius: var(--radius-overlay);
  display: grid;
  grid-template-rows: 32px minmax(0, 1fr) 28px;
  gap: var(--space-1-5);
  padding: var(--space-1-5) var(--space-2);
  overflow: hidden;
  container: monitor / inline-size;
}
.handle {
  height: 100%;
  cursor: move;
  user-select: none;
  touch-action: none;
}
.pane {
  overflow: auto;
  min-height: 0;
  scrollbar-width: thin;
}
.pane:focus-visible {
  outline-offset: -2px;
}
header,
footer {
  gap: var(--space-1-5);
}
footer {
  white-space: nowrap;
}
</style>
