<script setup lang="ts">
import { useAppStore } from "../stores/app";
import type { SourceGroup } from "../stores/app";
import { SOURCES } from "../utils/sources";

const store = useAppStore();

const groups: { label: string; value: SourceGroup }[] = [
  { label: "全部", value: "all" },
  { label: "国内", value: "cn" },
  { label: "国际", value: "intl" },
  { label: "媒体", value: "media" },
  { label: "财经", value: "finance" },
  { label: "政策", value: "policy" },
  { label: "体育", value: "sports" },
  { label: "天气", value: "weather" },
  { label: "网络安全", value: "security" },
  { label: "学术", value: "academic" },
];

const platformOptions = computed(() => {
  const shown = store.currentGroup === "all" ? ["cn", "intl", "media", "finance", "policy", "sports", "weather", "security", "academic"] : [store.currentGroup];
  return shown.map((g) => ({
    type: "group" as const,
    label: groupLabel(g),
    key: g,
    children: SOURCES.filter((s) => s.group === g).map((s) => ({
      label: s.label,
      value: s.id,
    })),
  }));
});

function groupLabel(g: string) {
  if (g === "cn") return "国内";
  if (g === "intl") return "国际";
  if (g === "media") return "媒体";
  if (g === "finance") return "财经";
  if (g === "policy") return "政策";
  if (g === "sports") return "体育";
  if (g === "weather") return "天气";
  if (g === "security") return "网络安全";
  return "学术";
}

const selectValue = computed(() => (store.currentPlatform === "all" ? null : store.currentPlatform));

function onGroup(value: string) {
  store.setGroup(value as SourceGroup);
}

function onPlatform(value: string | null) {
  void store.setPlatform(value ?? "all");
}
</script>

<template>
  <div class="flex flex-wrap items-center gap-3">
    <div class="min-w-0 overflow-x-auto">
      <div
        class="inline-flex items-center gap-0.5 rounded-2xl border border-en-border bg-en-surface-2 p-[3px]"
        role="tablist"
        aria-label="数据源分组"
      >
        <button
          v-for="g in groups"
          :key="g.value"
          type="button"
          role="tab"
          :aria-selected="store.currentGroup === g.value"
          class="rounded-[10px] px-3 py-1.5 text-sm font-medium transition-colors"
          :class="store.currentGroup === g.value
            ? 'bg-blue-600 text-white shadow-sm'
            : 'text-en-text-secondary hover:bg-en-surface hover:text-en-text'"
          @click="onGroup(g.value)"
        >
          {{ g.label }}
        </button>
      </div>
    </div>
    <n-select
      :value="selectValue"
      :options="platformOptions"
      placeholder="选择平台"
      clearable
      filterable
      size="large"
      :style="{ width: '11rem' }"
      aria-label="选择平台"
      @update:value="onPlatform"
    />
  </div>
</template>