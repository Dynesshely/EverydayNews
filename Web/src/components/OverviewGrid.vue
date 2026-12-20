<script setup lang="ts">
import type { DaySummary } from "../types";
import { sourceColor, sourceHeatLabel, sourceMeta } from "../utils/sources";
import { formatNumber } from "../utils/format";

const props = defineProps<{
  summary: DaySummary | null;
  platforms: string[];
}>();

const emit = defineEmits<{
  (e: "select", platform: string): void;
}>();

const cards = computed(() => {
  if (!props.summary) return [];
  const summary = props.summary;
  return props.platforms
    .filter((p) => summary.platforms[p])
    .map((p) => ({
      id: p,
      label: sourceMeta(p)?.label ?? p,
      color: sourceColor(p),
      heatLabel: sourceHeatLabel(p),
      data: summary.platforms[p],
    }));
});
</script>

<template>
  <div
    v-if="cards.length"
    class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
  >
    <article
      v-for="card in cards"
      :key="card.id"
      class="en-card rounded-2xl border border-en-border p-4 flex flex-col gap-2"
    >
      <header class="flex items-center gap-2">
        <span
          class="w-2 h-2 rounded-full shrink-0"
          :style="{ backgroundColor: card.color }"
        ></span>
        <h3 class="text-sm font-semibold text-gray-900 dark:text-gray-100 truncate">
          {{ card.label }}
        </h3>
        <span class="ml-auto text-xs text-gray-400 dark:text-gray-500 tabular-nums shrink-0">
          {{ card.data.snapshots }} 个快照 · {{ card.data.count }} 条
        </span>
      </header>

      <ol class="flex flex-col gap-1.5 min-h-0">
        <li
          v-for="item in card.data.top"
          :key="item.rank"
          class="flex items-start gap-2 text-sm leading-snug"
        >
          <span class="w-4 shrink-0 text-right text-xs tabular-nums text-gray-400 dark:text-gray-500">
            {{ item.rank }}
          </span>
          <a
            v-if="item.url"
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
            class="min-w-0 flex-1 truncate text-gray-700 dark:text-gray-200 hover:text-blue-600 dark:hover:text-blue-400 hover:underline underline-offset-2"
            :title="item.title"
          >{{ item.title }}</a>
          <span
            v-else
            class="min-w-0 flex-1 truncate text-gray-700 dark:text-gray-200"
            :title="item.title"
          >{{ item.title }}</span>
          <span
            v-if="item.heat"
            class="shrink-0 text-xs tabular-nums text-gray-400 dark:text-gray-500"
          >{{ formatNumber(item.heat) }}</span>
        </li>
      </ol>

      <button
        type="button"
        class="mt-auto self-start inline-flex items-center gap-1 text-xs font-medium text-blue-600 dark:text-blue-400 hover:underline underline-offset-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 rounded"
        @click="emit('select', card.id)"
      >
        查看该平台全部 {{ card.data.count }} 条 →
      </button>
    </article>
  </div>

  <p v-else class="text-sm text-gray-400 dark:text-gray-500 py-8 text-center">
    该日期没有此分组的数据
  </p>
</template>
