<script setup lang="ts">
import { computed, onScopeDispose, ref } from "vue";
import { plot } from "./trend";
import type { Metric, Point } from "./types";
const props = defineProps<{
  points: Point[];
  metric: Metric;
  interval: number;
  small?: boolean;
}>();
const visible = ref(!document.hidden);
const show = () => (visible.value = !document.hidden);
document.addEventListener("visibilitychange", show);
onScopeDispose(() => document.removeEventListener("visibilitychange", show));
const graph = computed(() =>
  visible.value ? plot(props.points, props.metric, props.interval) : null,
);
</script>
<template>
  <svg
    class="trend"
    viewBox="-1 -7 102 114"
    preserveAspectRatio="none"
    aria-hidden="true"
  >
    <path
      v-if="!small"
      d="M0 50H100"
      class="mid"
      vector-effect="non-scaling-stroke"
    />
    <template v-if="graph?.path">
      <path :d="graph.area" fill="currentColor" opacity="0.14" />
      <path
        :d="graph.path"
        fill="none"
        stroke="currentColor"
        :stroke-width="small ? 1.4 : 1.8"
        stroke-linejoin="round"
        stroke-linecap="round"
        vector-effect="non-scaling-stroke"
      />
    </template>
  </svg>
</template>
<style scoped>
.trend {
  width: 100%;
  height: 100%;
  display: block;
  overflow: hidden;
}
.mid {
  stroke: var(--stroke-divider);
  stroke-dasharray: 2 3;
}
</style>
