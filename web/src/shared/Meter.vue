<script setup lang="ts">
import type { NumberValue } from "./types";
defineProps<{ value: NumberValue }>();
</script>
<template>
  <span class="track" aria-hidden="true"
    ><span
      v-if="value != null"
      :style="{ transform: 'scaleX(' + value / 100 + ')' }"
    ></span
  ></span>
</template>
<style scoped>
.track {
  display: block;
  background: var(--fill-track);
  height: 4px;
  overflow: hidden;
  border-radius: var(--radius-full);
}
.track span {
  display: block;
  background: currentColor;
  width: 100%;
  height: 100%;
  transform-origin: left center;
  border-radius: inherit;
  transition: transform var(--motion-progress);
}
</style>
