<script setup lang="ts">
import { useAppStore } from '../stores/app'
import type { SourceGroup } from '../stores/app'
import { SOURCES } from '../utils/sources'
import { Language, Sun, Moon, Filter } from '@vicons/carbon'
import { useAiStore } from '../stores/ai'
import HeaderSearch from './HeaderSearch.vue'

const store = useAppStore()
const ai = useAiStore()
const logoUrl = import.meta.env.BASE_URL + 'favicon.svg'
const filterOpen = ref(false)

const groups: { label: string; value: SourceGroup }[] = [
  { label: '全部', value: 'all' },
  { label: '国内', value: 'cn' },
  { label: '国际', value: 'intl' },
  { label: '媒体', value: 'media' },
  { label: '财经', value: 'finance' },
  { label: '政策', value: 'policy' },
  { label: '体育', value: 'sports' },
  { label: '天气', value: 'weather' },
  { label: '学术', value: 'academic' },
]

const platformOptions = computed(() => {
  const shown = store.currentGroup === 'all' ? ['cn', 'intl', 'media', 'finance', 'policy', 'sports', 'weather', 'academic'] : [store.currentGroup]
  return shown.map((g) => ({
    type: 'group' as const,
    label: groupLabel(g),
    key: g,
    children: SOURCES.filter((s) => s.group === g).map((s) => ({
      label: s.label,
      value: s.id,
    })),
  }))
})

function groupLabel(g: string) {
  if (g === 'cn') return '国内'
  if (g === 'intl') return '国际'
  if (g === 'media') return '媒体'
  if (g === 'finance') return '财经'
  if (g === 'policy') return '政策'
  if (g === 'sports') return '体育'
  if (g === 'weather') return '天气'
  return '学术'
}

const selectValue = computed(() => (store.currentPlatform === 'all' ? null : store.currentPlatform))
const dateValue = computed(() =>
  store.currentDate
    ? new Date(
        parseInt(store.currentDate.slice(0, 4)),
        parseInt(store.currentDate.slice(4, 6)) - 1,
        parseInt(store.currentDate.slice(6, 8)),
      ).getTime()
    : null,
)

function onPlatform(value: string | null) {
  void store.setPlatform(value ?? 'all')
}

function onDate(value: number | null) {
  if (!value) return
  const d = new Date(value)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  store.setDate(`${y}${m}${day}`)
}

function isDisabled(ts: number) {
  const d = new Date(ts)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return !store.availableDates.includes(`${y}${m}${day}`)
}
</script>

<template>
  <div class="flex w-full min-w-0 items-center gap-2 lg:gap-3">
    <img :src="logoUrl" alt="" width="24" height="24" class="size-6 shrink-0 rounded-md shadow-sm" />
    <span class="hidden shrink-0 text-sm font-semibold text-en-text xl:block">EverydayNews</span>

    <!-- 统计 chips 在展开态保留 -->
    <div v-if="store.meta" class="hidden shrink-0 items-center gap-2 lg:flex">
      <span class="inline-flex items-center gap-1 rounded-full border border-en-border bg-en-surface px-2.5 py-0.5 text-xs text-en-text-secondary">
        {{ store.meta.dateRange[0] }} ~ {{ store.meta.dateRange[1] }}
      </span>
      <span class="inline-flex items-center gap-1 rounded-full border border-en-border bg-en-surface px-2.5 py-0.5 text-xs text-en-text-secondary">
        {{ store.meta.totalDays }} 天
      </span>
    </div>

    <!-- 桌面：同一行内的紧凑工具条 -->
    <div class="hidden min-w-0 shrink-0 items-center gap-2 md:flex lg:gap-3">
      <div
        class="flex shrink-0 items-center gap-0.5 rounded-lg bg-en-surface-2 p-0.5"
        role="tablist"
        aria-label="数据源分组"
      >
        <button
          v-for="g in groups"
          :key="g.value"
          type="button"
          role="tab"
          :aria-selected="store.currentGroup === g.value"
          class="whitespace-nowrap rounded-md px-2 py-1 text-xs font-medium transition-colors"
          :class="store.currentGroup === g.value
            ? 'bg-en-surface text-en-text shadow-sm'
            : 'text-en-text-secondary hover:text-en-text'"
          @click="store.setGroup(g.value)"
        >
          {{ g.label }}
        </button>
      </div>

      <n-select
        :value="selectValue"
        :options="platformOptions"
        placeholder="选择平台"
        clearable
        filterable
        size="small"
        class="shrink-0"
        :style="{ width: '8rem' }"
        aria-label="选择平台"
        @update:value="onPlatform"
      />

      <n-date-picker
        :value="dateValue"
        type="date"
        size="small"
        :is-date-disabled="isDisabled"
        :input-props="{ 'aria-label': '选择日期' }"
        clearable
        class="shrink-0"
        :style="{ width: '8.5rem' }"
        @update:value="onDate"
      />

      <n-button
        v-if="store.currentDate !== store.latestDate"
        size="tiny"
        secondary
        class="shrink-0"
        @click="store.setDate(store.latestDate)"
      >最新</n-button>
    </div>

    <!-- 窄屏（< md）：筛选收进一个 popover，不产生横向滚动 -->
    <n-popover v-model:show="filterOpen" trigger="click" placement="bottom-start" :style="{ padding: '12px' }">
      <template #trigger>
        <n-button class="shrink-0 md:hidden" size="small" secondary aria-label="筛选">
          <template #icon><n-icon><Filter /></n-icon></template>
        </n-button>
      </template>
      <div class="w-64 space-y-3">
        <div class="flex flex-wrap items-center gap-0.5 rounded-lg bg-en-surface-2 p-0.5" role="tablist" aria-label="数据源分组">
          <button
            v-for="g in groups"
            :key="g.value"
            type="button"
            role="tab"
            :aria-selected="store.currentGroup === g.value"
            class="rounded-md px-2.5 py-1 text-xs font-medium transition-colors"
            :class="store.currentGroup === g.value
              ? 'bg-en-surface text-en-text shadow-sm'
              : 'text-en-text-secondary hover:text-en-text'"
            @click="store.setGroup(g.value)"
          >
            {{ g.label }}
          </button>
        </div>
        <n-select
          :value="selectValue"
          :options="platformOptions"
          placeholder="选择平台"
          clearable
          filterable
          size="small"
          class="w-full"
          aria-label="选择平台"
          @update:value="onPlatform"
        />
        <n-date-picker
          :value="dateValue"
          type="date"
          size="small"
          :is-date-disabled="isDisabled"
          :input-props="{ 'aria-label': '选择日期' }"
          clearable
          class="w-full"
          @update:value="onDate"
        />
        <n-button
          v-if="store.currentDate !== store.latestDate"
          size="small"
          secondary
          block
          @click="store.setDate(store.latestDate)"
        >回到最新日期</n-button>
      </div>
    </n-popover>

    <HeaderSearch class="min-w-0 flex-1" />

    <n-button
      quaternary
      circle
      size="small"
      class="shrink-0"
      title="AI 翻译设置"
      aria-label="AI 翻译设置"
      @click="ai.openSettings()"
    >
      <template #icon><n-icon><Language /></n-icon></template>
    </n-button>
    <n-button
      quaternary
      circle
      size="small"
      class="shrink-0"
      :title="store.themeMode === 'light' ? '切换暗色模式' : '切换亮色模式'"
      :aria-label="store.themeMode === 'light' ? '切换暗色模式' : '切换亮色模式'"
      @click="store.toggleTheme()"
    >
      <template #icon>
        <n-icon v-if="store.themeMode === 'light'"><Sun /></n-icon>
        <n-icon v-else><Moon /></n-icon>
      </template>
    </n-button>
  </div>
</template>