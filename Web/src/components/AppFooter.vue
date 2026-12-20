<script setup lang="ts">
import { useAppStore } from "../stores/app";
import { formatDate } from "../utils/format";

const store = useAppStore();

const logoUrl = import.meta.env.BASE_URL + 'favicon.svg'
// 第三方访问计数徽章：每次加载页面时图片请求会让计数 +1
const counterUrl =
  'https://visitor-badge.laobi.icu/badge?page_id=Dynesshely.EverydayNews&left_text=Visits&left_color=%231f2937&right_color=%232563eb'
const counterFailed = ref(false)

const platformCount = computed(() => store.meta?.platforms?.length ?? 24)
const dayCount = computed(() => store.meta?.totalDays ?? 0)
const itemCount = computed(() => store.meta?.totalItems ?? 0)
const latestDate = computed(() => formatDate(store.meta?.dateRange?.[1] ?? ''))
const year = new Date().getFullYear()
</script>

<template>
  <footer
    class="mt-12 border-t border-en-border pt-6 pb-10 text-sm text-gray-500 dark:text-gray-400"
  >
    <div class="flex flex-col gap-6 sm:flex-row sm:items-start sm:justify-between">
      <div class="max-w-xl space-y-2">
        <div class="flex items-center gap-2">
          <img :src="logoUrl" alt="" width="20" height="20" class="size-5 rounded" />
          <span class="font-semibold text-gray-700 dark:text-gray-200">EverydayNews</span>
          <span class="text-xs text-gray-400 dark:text-gray-500">中文互联网热搜档案</span>
        </div>
        <p class="leading-relaxed">
          已归档 <b class="text-gray-700 dark:text-gray-200">{{ platformCount }}</b> 个平台、
          <b class="text-gray-700 dark:text-gray-200">{{ dayCount }}</b> 天、
          <b class="text-gray-700 dark:text-gray-200">{{ itemCount.toLocaleString('zh-CN') }}</b> 条快照。
          数据来自各平台公开榜单，版权归原平台及原作者所有；本项目仅用于归档与研究。
        </p>
        <p class="text-xs text-gray-400 dark:text-gray-500">
          约每 8 小时采集一次 · 最新快照 {{ latestDate }} · 原始数据见仓库 <code class="font-mono">News/</code>
        </p>
      </div>

      <div class="flex flex-col gap-2 sm:items-end">
        <a
          href="https://github.com/Dynesshely/EverydayNews"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-1.5 text-gray-600 dark:text-gray-300 hover:text-blue-600 dark:hover:text-blue-400 hover:underline underline-offset-2"
        >
          <svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true">
            <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
          </svg>
          GitHub 仓库
        </a>

        <a
          href="https://github.com/Dynesshely/EverydayNews/blob/main/LICENSE"
          target="_blank"
          rel="noopener noreferrer"
          class="text-xs text-gray-400 dark:text-gray-500 hover:text-blue-600 dark:hover:text-blue-400 hover:underline underline-offset-2"
        >
          MIT License
        </a>

        <div class="pt-1">
          <img
            v-if="!counterFailed"
            :src="counterUrl"
            alt="访问次数"
            loading="lazy"
            referrerpolicy="no-referrer"
            class="h-5"
            @error="counterFailed = true"
          />
        </div>

        <p class="text-xs text-gray-400 dark:text-gray-500">
          © 2023–{{ year }} Dynesshely
        </p>
      </div>
    </div>
  </footer>
</template>
