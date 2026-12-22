<script setup lang="ts">
import { useAppStore } from "../stores/app";
import { Language, Sun, Moon } from "@vicons/carbon";
import { useAiStore } from "../stores/ai";

const store = useAppStore();
const ai = useAiStore();
const logoUrl = import.meta.env.BASE_URL + 'favicon.svg';
</script>

<template>
  <div class="flex items-center justify-between gap-4 w-full">
    <div class="flex items-center gap-2.5 min-w-0">
      <img
        :src="logoUrl"
        alt=""
        width="32"
        height="32"
        class="size-8 shrink-0 rounded-lg shadow-sm"
      />
      <div class="min-w-0 leading-tight">
        <h1 class="text-base font-semibold text-en-text truncate">
          EverydayNews
        </h1>
        <p class="text-xs text-en-text-muted">每日新闻</p>
      </div>
    </div>
    <div class="flex items-center gap-3 shrink-0">
      <div v-if="store.meta" class="hidden md:flex items-center gap-2">
        <span class="inline-flex items-center gap-1 rounded-full border border-en-border bg-en-surface px-2.5 py-0.5 text-xs text-en-text-secondary">
          {{ store.meta.dateRange[0] }} ~ {{ store.meta.dateRange[1] }}
        </span>
        <span class="inline-flex items-center gap-1 rounded-full border border-en-border bg-en-surface px-2.5 py-0.5 text-xs text-en-text-secondary">{{ store.meta.totalDays }} 天</span>
      </div>
      <n-button
        quaternary
        circle
        title="AI 翻译设置"
        aria-label="AI 翻译设置"
        @click="ai.openSettings()"
      >
        <template #icon><n-icon><Language /></n-icon></template>
      </n-button>
      <n-button
        quaternary
        circle
        @click="store.toggleTheme()"
        :title="store.themeMode === 'light' ? '切换暗色模式' : '切换亮色模式'"
        :aria-label="store.themeMode === 'light' ? '切换暗色模式' : '切换亮色模式'"
      >
        <template #icon>
          <n-icon v-if="store.themeMode === 'light'"><Sun /></n-icon>
          <n-icon v-else><Moon /></n-icon>
        </template>
      </n-button>
    </div>
  </div>
</template>