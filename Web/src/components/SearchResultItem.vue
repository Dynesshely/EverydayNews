<script setup lang="ts">
import type { SearchEntry } from '../types'
import { formatDate, platformLabel } from '../utils/format'
import { sourceColor } from '../utils/sources'
import { useAppStore } from '../stores/app'
import PlatformIcon from './PlatformIcon.vue'

const props = defineProps<{ entry: SearchEntry; query?: string }>()

const emit = defineEmits<{
  (e: 'click', entry: SearchEntry): void
}>()

interface TextPart { text: string; hit: boolean }

const titleParts = computed<TextPart[]>(() => {
  const title = props.entry.title
  const query = (props.query ?? '').trim()
  if (!query) return [{ text: title, hit: false }]
  const lower = title.toLowerCase()
  const q = query.toLowerCase()
  const parts: TextPart[] = []
  let i = 0
  while (i < title.length) {
    const idx = lower.indexOf(q, i)
    if (idx < 0) {
      parts.push({ text: title.slice(i), hit: false })
      break
    }
    if (idx > i) parts.push({ text: title.slice(i, idx), hit: false })
    parts.push({ text: title.slice(idx, idx + query.length), hit: true })
    i = idx + query.length
  }
  return parts.length ? parts : [{ text: title, hit: false }]
})

const store = useAppStore()

function getPlatformColor(platform: string) {
  return sourceColor(platform)
}

function getPlatformTagColor(platform: string) {
  const color = getPlatformColor(platform)
  // 深色主题下部分平台色（如 GitHub 的 #111827）在深底上几乎不可读，混入白色提亮
  const textColor = store.themeMode === 'dark'
    ? `color-mix(in srgb, ${color} 55%, #ffffff)`
    : color
  return { color: color + '1a', textColor }
}

function minutesToTime(m: number): string {
  const h = Math.floor(m / 60)
  const min = m % 60
  return `${String(h).padStart(2, '0')}:${String(min).padStart(2, '0')}`
}
</script>

<template>
  <button
    type="button"
    class="w-full flex items-center gap-3 px-4 py-3 text-left cursor-pointer
           transition-colors hover:bg-gray-50 dark:hover:bg-white/5
           focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset
           focus-visible:ring-blue-500/70"
    @click="emit('click', entry)"
  >
    <n-tag
      size="small"
      round
      :bordered="false"
      :color="getPlatformTagColor(entry.platform)"
      class="shrink-0"
    >
      <span class="inline-flex items-center gap-1">
        <PlatformIcon :platform="entry.platform" size="sm" />
        {{ platformLabel(entry.platform) }}
      </span>
    </n-tag>
    <span
      class="shrink-0 w-8 text-right text-xs tabular-nums text-gray-400 dark:text-gray-500"
    >
      #{{ entry.rank }}
    </span>
    <span
      class="min-w-0 flex-1 truncate text-sm font-medium text-gray-900 dark:text-gray-100"
    >
      <template v-for="(part, i) in titleParts" :key="i">
        <mark
          v-if="part.hit"
          class="rounded bg-yellow-200 px-0.5 text-inherit dark:bg-yellow-500/30"
        >{{ part.text }}</mark>
        <template v-else>{{ part.text }}</template>
      </template>
    </span>
    <span class="shrink-0 text-xs text-gray-400 dark:text-gray-500 whitespace-nowrap">
      {{ formatDate(entry.date) }}<span class="hidden sm:inline">&nbsp;{{ minutesToTime(entry.minutes) }}</span>
    </span>
  </button>
</template>