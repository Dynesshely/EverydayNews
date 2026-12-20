<script setup lang="ts">
import { useAppStore } from '../stores/app'
import type { SearchEntry } from '../types'
import SearchResultItem from './SearchResultItem.vue'
import { Search } from '@vicons/carbon'
import { searchChunkKey } from '../utils/sources'
import { platformLabel } from '../utils/format'

const store = useAppStore()
const searchQuery = computed({
  get: () => store.searchQuery,
  set: (value: string) => { store.searchQuery = value },
})
const searchFuzzy = ref(true)
const searchResults = ref<SearchEntry[]>([])
const searching = ref(false)

let requestId = 0
const worker = new Worker(new URL('../workers/search.worker.ts', import.meta.url), {
  type: 'module',
})

worker.onmessage = (event: MessageEvent<{ id: number; results: SearchEntry[] }>) => {
  if (event.data.id !== requestId) return
  searchResults.value = event.data.results
  store.searchResults = event.data.results
  searching.value = false
}

worker.onerror = () => {
  searching.value = false
}

const scopePlatforms = computed<string[]>(() =>
  store.currentPlatform === 'all' ? store.visiblePlatformIds : [store.currentPlatform],
)

const scopeLabel = computed(() => {
  if (store.currentPlatform !== 'all') return platformLabel(store.currentPlatform)
  if (store.currentGroup === 'cn') return `国内平台（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'intl') return `国际平台（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'academic') return `学术平台（${store.visiblePlatformIds.length} 个）`
  return `全部平台（${store.visiblePlatformIds.length} 个）`
})

function getChunkKeys(): string[] {
  if (!store.index) return []
  const allowed = new Set(scopePlatforms.value)
  const keys = new Set<string>()
  for (const [date, dayPlatforms] of Object.entries(store.index.days)) {
    for (const plat of Object.keys(dayPlatforms)) {
      if (!allowed.has(plat)) continue
      keys.add(searchChunkKey(plat, date))
    }
  }
  return [...keys]
}

function doSearch() {
  const q = searchQuery.value.trim()
  if (!q) {
    searchResults.value = []
    store.searchResults = []
    searching.value = false
    return
  }
  const chunkKeys = getChunkKeys()
  if (!chunkKeys.length) {
    searchResults.value = []
    searching.value = false
    return
  }
  searching.value = true
  requestId += 1
  worker.postMessage({ id: requestId, query: q, fuzzy: searchFuzzy.value, chunkKeys })
}

const debouncedSearch = useDebounceFn(doSearch, 300)

watch(searchQuery, () => debouncedSearch())
watch(searchFuzzy, () => debouncedSearch())
watch(
  () => [store.currentPlatform, store.currentGroup],
  () => {
    if (searchQuery.value.trim()) doSearch()
  },
)

function handleResultClick(entry: SearchEntry) {
  store.setDate(entry.date)
  store.setPlatform(entry.platform)
}
</script>

<template>
  <section class="overflow-hidden rounded-xl border border-en-border bg-en-surface shadow-en-card">
    <div class="px-5 pt-5 pb-4 sm:px-6 sm:pt-6 sm:pb-5">
      <h2 class="text-base font-semibold text-gray-900 dark:text-gray-100">
        热搜档案搜索
      </h2>
      <p class="mt-1 text-sm text-gray-500 dark:text-gray-400">
        在<b>当前范围</b>内检索历史热搜标题，点击结果可跳转到对应日期与平台。
        搜索范围：{{ scopeLabel }}。
      </p>
      <p class="sr-only" role="status" aria-live="polite">
        {{ searching ? '搜索中…' : searchQuery.trim() ? `找到 ${searchResults.length} 条结果` : '' }}
      </p>
      <p
        v-if="store.currentPlatform === 'all' && store.visiblePlatformIds.length > 5"
        class="mt-1 text-xs text-amber-600 dark:text-amber-400"
      >
        范围较大时会加载较多索引分块（全部 24 个平台约 120 MB）；想更快可以先用上面的平台选择器选一个平台。
      </p>

      <div class="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
        <n-input
          v-model:value="searchQuery"
          aria-label="搜索热搜关键词"
          placeholder="输入热搜关键词，例如：科技、赛事、人物…"
          clearable
          round
          size="large"
          class="flex-1"
        >
          <template #prefix>
            <n-icon :size="18"><Search /></n-icon>
          </template>
        </n-input>
        <div class="flex items-center gap-2 shrink-0 self-end sm:self-auto">
          <span class="text-xs text-gray-400 dark:text-gray-500 whitespace-nowrap">
            匹配方式
          </span>
          <n-switch v-model:value="searchFuzzy" size="medium">
            <template #checked><span class="text-xs font-medium text-white">模糊匹配</span></template>
            <template #unchecked><span class="text-xs font-medium text-gray-700 dark:text-gray-100">精确匹配</span></template>
          </n-switch>
        </div>
      </div>
    </div>

    <div
      v-if="searchResults.length > 0 || (searchQuery.trim().length >= 1 || searching)"
      class="px-3 pb-3 sm:px-4 sm:pb-4"
    >
      <n-spin :show="searching" size="small">
        <div
          v-if="searchResults.length > 0"
          class="max-h-96 overflow-y-auto rounded-xl border border-gray-100 dark:border-white/10
                 divide-y divide-gray-100 dark:divide-white/5"
        >
          <SearchResultItem
            v-for="(entry, idx) in searchResults"
            :key="`${entry.date}-${entry.minutes}-${entry.platform}-${idx}`"
            :entry="entry"
            :query="searchQuery"
            @click="handleResultClick"
          />
        </div>
        <div
          v-else-if="searchQuery.trim().length >= 1 && !searching"
          class="py-8 text-center rounded-xl border border-dashed border-gray-200 dark:border-white/10"
        >
          <p class="text-sm text-gray-400 dark:text-gray-500">
            未找到与「{{ searchQuery.trim() }}」匹配的热搜记录
          </p>
          <p class="mt-1 text-xs text-gray-300 dark:text-gray-600">
            尝试更换关键词，或切换为模糊匹配
          </p>
        </div>
      </n-spin>
    </div>
  </section>
</template>