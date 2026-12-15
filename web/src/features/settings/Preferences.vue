<script setup lang="ts">
import { computed } from "vue";
import {
  SettingsGroup,
  SettingsRow,
  SettingsSwitch,
  BaseDropdown,
} from "@hanafubuki/extension-sdk/ui";
import type { Monitor } from "../../app/monitor";
import { choices } from "../../shared/strings";
import { gpuLabel } from "../../shared/readings";
import type { Settings } from "../../shared/types";

const { model, compact = false } = defineProps<{
  model: Monitor;
  compact?: boolean;
}>();
const { locale, t, prefs, saving, paused, data } = model;
const field = (key: keyof Settings) => ({ key, ...choices(key, locale.value) });
const displays = computed(() => [
  field("toolbarStyle"),
  field("floatingStyle"),
  ...(prefs.value.toolbarStyle !== "bars" ? [field("primary")] : []),
  ...(prefs.value.toolbarStyle === "numbers" ? [field("secondary")] : []),
]);
const devices = computed(() => {
  const list = [
    {
      ...field("gpu"),
      items: (data.value?.gpu.items ?? []).map((gpu, i) => ({
        value: gpu.id,
        label: gpuLabel(gpu, i),
      })),
    },
    {
      ...field("volume"),
      items: (data.value?.storage.items ?? []).map((disk) => ({
        value: disk.id,
        label: [disk.id, disk.device].filter(Boolean).join(" · "),
      })),
    },
  ];
  return list.map((row) => {
    const value = prefs.value[row.key] as string;
    const missing =
      value !== "" && !row.items.some((item) => item.value === value);
    return {
      ...row,
      missing,
      items: [
        { value: "", label: t("auto") },
        ...row.items,
        ...(missing
          ? [{ value, label: t("missingDevice") + " · " + value }]
          : []),
      ],
    };
  });
});
function edit(key: keyof Settings, value: string) {
  const patch: Partial<Settings> = { [key]: value };
  if (key === "primary" && value === prefs.value.secondary)
    patch.secondary = prefs.value.primary;
  if (key === "secondary" && value === prefs.value.primary)
    patch.primary = prefs.value.secondary;
  void model.change(patch);
}
</script>
<template>
  <div class="stack">
    <SettingsGroup :title="t('style')">
      <SettingsRow
        v-for="row in displays"
        :key="row.key"
        :title="row.title"
        :stacked="compact"
        :control-id="row.key"
      >
        <BaseDropdown
          :id="row.key"
          :options="row.items"
          :model-value="String(prefs[row.key])"
          :disabled="saving"
          :label="row.title"
          @update:model-value="edit(row.key, $event)"
        />
      </SettingsRow>
    </SettingsGroup>
    <SettingsGroup :title="t('devices')">
      <SettingsRow
        v-for="row in devices"
        :key="row.key"
        :title="row.title"
        :description="row.missing ? t('missing') : undefined"
        :stacked="compact"
        :control-id="row.key"
      >
        <BaseDropdown
          :id="row.key"
          :options="row.items"
          :model-value="String(prefs[row.key])"
          :disabled="saving"
          :label="row.title"
          @update:model-value="edit(row.key, $event)"
        />
      </SettingsRow>
    </SettingsGroup>
    <SettingsGroup :title="t('metrics')">
      <SettingsRow
        :title="field('interval').title"
        :description="compact ? undefined : t('intervalHint')"
        control-id="interval"
        :stacked="compact"
      >
        <BaseDropdown
          id="interval"
          :options="field('interval').items"
          :model-value="prefs.interval"
          :disabled="saving"
          :label="field('interval').title"
          @update:model-value="edit('interval', $event)"
        />
      </SettingsRow>
      <SettingsRow :title="t('pause')"
        ><SettingsSwitch
          :model-value="paused"
          :aria-label="t('pause')"
          :disabled="saving"
          @update:model-value="model.toggle"
      /></SettingsRow>
    </SettingsGroup>
  </div>
</template>
