<script setup lang="ts">
import { computed } from "vue";
import type { Monitor } from "../../app/monitor";
import { mainMetrics, percent, selected, degrees } from "../../shared/readings";
import Meter from "../../shared/Meter.vue";
import Icon from "../../shared/Icon.vue";
import Trend from "../../shared/Trend.vue";
const { model } = defineProps<{ model: Monitor }>();
const { prefs, packet, data, cards, t } = model;
const style = computed(() => prefs.value.floatingStyle);
const rows = computed(() => mainMetrics.map((key) => cards.value[key]));
const gpu = computed(() => selected(data.value?.gpu));
</script>
<template>
  <section :class="['dashboard', style]" :aria-label="t('title')">
    <article
      v-for="row of rows"
      :key="row.metric"
      class="usage"
      :title="[row.title, row.detail, row.more].filter(Boolean).join(' · ')"
    >
      <div class="line headline">
        <span :class="'tone-' + row.metric"><Icon :name="row.icon" /></span>
        <b>{{ row.title }}</b>
        <span class="muted clip grow">{{
          row.metric === "gpu" && gpu?.temperature != null
            ? degrees(gpu.temperature)
            : ""
        }}</span>
        <strong>{{ percent(row.value) }}</strong>
      </div>
      <p class="muted clip description">
        {{
          row.issue
            ? t(row.issue)
            : style === "numbers" && row.metric === "gpu"
              ? row.detail.replace(/^(NVIDIA|AMD) /, "")
              : row.detail
        }}
      </p>
      <p v-if="row.more" class="muted clip extra">{{ row.more }}</p>
      <Meter
        v-if="style === 'bars'"
        :class="'tone-' + row.metric"
        :value="row.value"
      />
      <div
        v-else-if="style === 'trend'"
        :class="['graph', 'tone-' + row.metric]"
      >
        <Trend
          :points="data?.history ?? []"
          :interval="packet?.interval ?? 1"
          :metric="row.metric"
        />
      </div>
    </article>
  </section>
</template>
<style scoped>
.dashboard {
  display: grid;
  grid-template-rows: repeat(4, minmax(0, 1fr));
  gap: var(--space-1);
  height: 100%;
}
.usage {
  min-width: 0;
  background: var(--fill-card-solid);
  border: 1px solid var(--stroke-card);
  border-radius: var(--radius-control);
  padding: var(--space-1) var(--space-3);
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: center;
  position: relative;
}
.headline {
  gap: var(--space-1-5);
}
.headline > span:first-child {
  display: flex;
  align-items: center;
}
.headline strong {
  font-size: var(--font-size-body);
}
.trend .usage {
  grid-template-columns: minmax(0, 1fr) minmax(66px, 27%);
  column-gap: var(--space-3);
}
.trend .usage:nth-child(2) .extra {
  display: none;
}
.trend .headline,
.trend p {
  grid-column: 1;
}
.trend .graph {
  position: absolute;
  inset-block: var(--space-2);
  right: var(--space-3);
  width: 24%;
  background: var(--fill-control);
  border-radius: var(--radius-control);
}
.bars .usage {
  padding-bottom: var(--space-2);
}
.bars .track {
  position: absolute;
  bottom: 0;
  inset-inline: 0;
  border-radius: 0 0 var(--radius-control) var(--radius-control);
}
.numbers {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: var(--space-2);
}
.numbers .headline {
  flex-wrap: wrap;
}
.numbers .headline strong {
  width: 100%;
  font: var(--type-title);
}
.numbers .usage {
  padding: var(--space-2);
  align-content: center;
  gap: var(--space-1);
}
.numbers .extra {
  white-space: normal;
  overflow-wrap: anywhere;
  text-wrap: balance;
}
.numbers .usage {
  align-content: start;
  padding-top: var(--space-3);
}
.numbers .usage:last-child .extra {
  font-size: var(--font-size-caption-2);
}

@container monitor (max-width: 310px) {
  .usage {
    padding-inline: var(--space-1);
  }
  .trend .graph {
    width: 20%;
  }
  .numbers .headline strong {
    font: var(--type-subtitle);
  }
}
</style>
