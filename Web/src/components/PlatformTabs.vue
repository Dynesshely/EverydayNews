<script setup lang="ts">
import { useAppStore } from "../stores/app";
import type { SourceGroup } from "../stores/app";
import { SOURCES } from "../utils/sources";

const store = useAppStore();

const groups: { label: string; value: SourceGroup }[] = [
  { label: "全部", value: "all" },
  { label: "国内", value: "cn" },
  { label: "国际", value: "intl" },
  { label: "学术", value: "academic" },
];

const platformOptions = computed(() => {
  const shown = store.currentGroup === "all" ? ["cn", "intl", "academic"] : [store.currentGroup];
  return shown.map((g) => ({
    type: "group" as const,
    label: g === "cn" ? "国内" : g === "intl" ? "国际" : "学术",
    key: g,
    children: SOURCES.filter((s) => s.group === g).map((s) => ({
      label: s.label,
      value: s.id,
    })),
  }));
});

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
      <n-tabs
        aria-label="数据源分组"
        :value="store.currentGroup"
        @update:value="onGroup"
        type="bar"
        size="medium"
        class="whitespace-nowrap"
      >
        <n-tab-pane
          v-for="g in groups"
          :key="g.value"
          :name="g.value"
          :tab="g.label"
        />
      </n-tabs>
    </div>
    <n-select
      :value="selectValue"
      :options="platformOptions"
      placeholder="选择平台"
      clearable
      filterable
      size="medium"
      :style="{ width: '11rem' }"
      aria-label="选择平台"
      @update:value="onPlatform"
    />
  </div>
</template>