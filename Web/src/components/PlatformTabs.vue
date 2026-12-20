<script setup lang="ts">
import { useAppStore } from "../stores/app";
import type { Platform } from "../types";
import { SOURCES } from "../utils/sources";

const store = useAppStore();

const tabs = computed(() => [
  { label: "全部", value: "all" },
  ...SOURCES.map(s => ({ label: s.label, value: s.id })),
]);

function onChange(val: string) {
  store.setPlatform(val as Platform | "all");
}
</script>

<template>
  <n-tabs
    :value="store.currentPlatform"
    @update:value="(v: string) => onChange(v)"
    type="bar"
    size="medium"
    class="whitespace-nowrap"
  >
    <n-tab-pane
      v-for="tab in tabs"
      :key="tab.value"
      :name="tab.value"
      :tab="tab.label"
    />
  </n-tabs>
</template>