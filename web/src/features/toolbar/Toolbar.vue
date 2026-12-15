<script setup lang="ts">
import { computed } from "vue";
import type { Monitor } from "../../app/monitor";
import { mainMetrics, percent, selected, degrees } from "../../shared/readings";
import Icon from "../../shared/Icon.vue";
import Meter from "../../shared/Meter.vue";
import Trend from "../../shared/Trend.vue";
const { model } = defineProps<{ model: Monitor }>();
const {
  t,
  status,
  prefs,
  primary,
  secondary,
  cards,
  packet,
  data,
  clock,
  failed,
} = model;
const rows = computed(() => mainMetrics.map((key) => cards.value[key]));
const text = computed(() =>
  [
    t("open"),
    t(status.value) + "  " + clock.value,
    ...rows.value.map((row) =>
      [
        row.title,
        percent(row.value),
        row.issue ? t(row.issue) : row.detail,
        row.metric === "gpu"
          ? degrees(selected(data.value?.gpu)?.temperature)
          : "",
        row.more,
      ]
        .filter(Boolean)
        .join("  "),
    ),
  ].join("\n"),
);
</script>
<template>
  <button
    type="button"
    class="bar"
    :title="text"
    :aria-label="text"
    @click="model.open"
  >
    <span v-if="failed || status !== 'live'" class="indicator"
      ><Icon :name="status === 'paused' ? 'pause' : 'activity'" :size="12" />{{
        failed ? t("retry") : t(status)
      }}</span
    >
    <template v-else>
      <span class="normal">
        <span v-if="prefs.toolbarStyle === 'bars'" class="meters">
          <span
            v-for="row in rows"
            :key="row.metric"
            :class="'tone-' + row.metric"
            ><Icon :name="row.icon" :size="12" /><Meter
              v-if="row.value != null"
              :value="row.value"
            /><span v-else>—</span></span
          >
        </span>
        <span
          v-else-if="prefs.toolbarStyle === 'trend'"
          class="chart"
          :class="'tone-' + primary.metric"
        >
          <Trend
            :points="data?.history ?? []"
            :interval="packet?.interval ?? 1"
            :metric="primary.metric"
            small
          />
          <span class="latest"
            ><Icon :name="primary.icon" :size="12" />{{
              percent(primary.value, true)
            }}</span
          >
        </span>
        <span v-else class="digits">
          <span
            v-for="row in [primary, secondary]"
            :key="row.metric"
            :class="'tone-' + row.metric"
            ><small>{{ row.metric.toUpperCase() }}</small
            ><b>{{ percent(row.value, true) }}</b></span
          >
        </span>
      </span>
      <span class="all">
        <span
          v-for="row in rows"
          :key="row.metric"
          :class="'tone-' + row.metric"
          ><Icon :name="row.icon" :size="12" /><b>{{
            percent(row.value, true)
          }}</b></span
        >
      </span>
    </template>
  </button>
</template>
<style scoped>
.bar {
  display: grid;
  align-items: center;
  justify-items: stretch;
  width: 100%;
  height: 32px;
  box-sizing: border-box;
  padding: 0 var(--space-1);
  background: none;
  cursor: pointer;
  color: var(--text-primary);
  border: 0;
  border-radius: var(--radius-control);
  transition: background var(--motion-state);
  font: var(--type-caption);
  font-variant-numeric: tabular-nums;
  overflow: hidden;
}
.bar:hover,
.bar:focus-visible {
  background: var(--fill-subtle-hover);
}
.bar:focus-visible {
  outline-offset: -2px;
}
.bar:active {
  background: var(--fill-subtle-pressed);
}
.normal,
.all {
  grid-area: 1 / 1;
  min-width: 0;
  transition: opacity var(--motion-state);
}
.all,
.meters,
.digits {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: var(--space-1);
  height: 30px;
  align-items: center;
}
.all {
  opacity: 0;
  pointer-events: none;
  font-size: var(--font-size-caption-2);
}
.all b,
.digits b,
.latest {
  color: var(--text-primary);
  font-weight: var(--weight-semibold);
}
.bar:is(:hover, :focus-visible) .normal {
  opacity: 0;
}
.bar:is(:hover, :focus-visible) .all {
  opacity: 1;
}
.all > span,
.meters > span,
.chart,
.latest,
.indicator {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-0-5);
  line-height: 14px;
}
.meters .track {
  flex: 1;
}
.digits > span {
  display: grid;
  font: var(--type-caption);
  line-height: 14px;
}
.digits small {
  font-size: var(--font-size-caption-2);
}
.chart {
  height: 26px;
  gap: var(--space-1);
}
.chart svg {
  min-width: 0;
}
.indicator {
  min-width: 0;
  font-size: var(--font-size-caption-2);
}
</style>
