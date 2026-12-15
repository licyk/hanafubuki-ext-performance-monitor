<script setup lang="ts">
import { h } from "vue";
import { ExtensionIcon } from "@hanafubuki/extension-sdk/ui";
defineProps<{ name: string; size?: 12 | 16 | 20 | 24 }>();
const fallback = () => h("span", { "aria-hidden": "true" }, "·");
</script>
<template>
  <ExtensionIcon
    :size="size ?? 16"
    :icon="{ lucide: name }"
    :fallback="fallback"
  />
</template>
