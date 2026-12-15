<script setup lang="ts">
import type { Monitor } from "../../app/monitor";
import {
  bytes,
  capacity,
  degrees,
  percent,
  rate,
  gpuLabel,
} from "../../shared/readings";
import Meter from "../../shared/Meter.vue";
const { model } = defineProps<{ model: Monitor }>();
const { data, t } = model;
</script>
<template>
  <section v-if="data" class="stack">
    <section class="details">
      <h3 class="line between">
        {{ t("cores") }}<b>{{ percent(data.cpu.value) }}</b>
      </h3>
      <div class="cores">
        <div v-for="(value, i) in data.cpu.cores" :key="i">
          <span class="line between muted"
            ><span>#{{ i }}</span
            ><b>{{ percent(value, true) }}</b></span
          >
          <Meter :value="value" class="tone-cpu" />
        </div>
      </div>
      <p v-if="data.cpu.issue" class="muted">{{ t(data.cpu.issue) }}</p>
    </section>
    <section class="details">
      <h3>{{ t("ram") }} · {{ capacity(data.ram.used, data.ram.total) }}</h3>
      <p class="muted">{{ bytes(data.ram.available) }} {{ t("available") }}</p>
    </section>
    <p v-if="data.gpu.issue" class="muted">
      {{ t("gpu") }} · {{ t(data.gpu.issue) }}
    </p>
    <section class="details" v-for="(card, i) in data.gpu.items" :key="card.id">
      <h3>{{ gpuLabel(card, i) }}</h3>
      <span
        >{{ percent(card.value) }} · {{ degrees(card.temperature) }} ·
        {{ card.source }}</span
      >
      <Meter v-if="card.value != null" :value="card.value" class="tone-gpu" />
      <p v-else class="muted">{{ t(card.issue ?? "unsupported") }}</p>
      <p>
        {{
          card.unified
            ? t("unified")
            : t("vram") + " · " + capacity(card.used, card.total)
        }}
      </p>
      <Meter v-if="card.vram != null" :value="card.vram" class="tone-ram" />
      <p class="muted" v-if="card.shared != null">
        {{ t("shared") }} · {{ bytes(card.shared) }}
      </p>
      <p class="muted" v-if="card.reserved != null">
        {{ t("reserved") }} · {{ bytes(card.reserved) }}
      </p>
    </section>
    <p v-if="data.storage.issue" class="muted">
      {{ t("disk") }} · {{ t(data.storage.issue) }}
    </p>
    <section class="details" v-for="disk in data.storage.items" :key="disk.id">
      <h3>{{ disk.id }} · {{ disk.device || t("volume") }}</h3>
      <span
        >{{ capacity(disk.used, disk.total) }} · {{ percent(disk.value) }}</span
      >
      <p class="muted">
        {{
          disk.issue ? t(disk.issue) : bytes(disk.free) + " " + t("available")
        }}
      </p>
    </section>
    <section class="details">
      <h3>{{ data.traffic.block ?? t("machine") }}</h3>
      <p>
        {{ t("read") }} {{ rate(data.traffic.read) }} · {{ t("write") }}
        {{ rate(data.traffic.write) }}
      </p>
      <p class="muted" v-if="data.traffic.issue">{{ t(data.traffic.issue) }}</p>
    </section>
    <span class="muted">{{ t("sampleCost") }} · {{ data.elapsedMs }} ms</span>
  </section>
</template>
<style scoped>
.details {
  display: grid;
  gap: var(--space-1);
  padding: var(--space-2) var(--space-3);
  background: var(--fill-card-solid);
  border-radius: var(--radius-control);
  border: 1px solid var(--stroke-card);
  overflow-wrap: anywhere;
}
.cores {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(62px, 1fr));
  gap: var(--space-2);
}
</style>
