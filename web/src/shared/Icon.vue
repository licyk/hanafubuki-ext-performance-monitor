<script setup lang="ts">
import { computed, type Component } from "vue";
const props = defineProps<{ name: string; size?: 12 | 16 | 20 | 24 }>();
const icon = computed(() => {
  const key = props.name.split("-").map(part => part.charAt(0).toUpperCase()+part.slice(1)).join("");
  const runtime = globalThis as { __hanafubukiRuntime?: { lucide?: Record<string, Component> } };
  return runtime.__hanafubukiRuntime?.lucide?.[key];
});
</script>
<template>
  <component v-if="icon" :is="icon" :size="size ?? 16" aria-hidden="true" />
  <span v-else aria-hidden="true">·</span>
</template>
