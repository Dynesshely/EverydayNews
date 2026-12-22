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
const searchAllHistory = ref(false)
const searchResults = ref<SearchEntry[]>([])
const searching = ref(false)
const searchProgress = ref({ loaded: 0, total: 0 })

interface WorkerMessage {
  id: number
  results: SearchEntry[]
  done?: boolean
  partial?: boolean
  loaded?: number
  total?: number
}

let requestId = 0
let worker: Worker | null = null

function ensureWorker(): Worker {
  if (worker) return worker
  worker = new Worker(new URL('../workers/search.worker.ts', import.meta.url), {
    type: 'module',
  })
  worker.onmessage = (event: MessageEvent<WorkerMessage>) => {
    const data = event.data
    if (data.id !== requestId) return
    searchResults.value = data.results
    store.searchResults = data.results
    if (typeof data.loaded === 'number') {
      searchProgress.value = { loaded: data.loaded, total: data.total ?? 0 }
    }
    if (data.done) searching.value = false
  }
  worker.onerror = () => {
    searching.value = false
  }
  return worker
}

/** 把 YYYYMMDD 往前推 N 个月 */
function monthsAgo(dateKey: string, months: number): string {
  if (!/^\d{8}$/.test(dateKey)) return ''
  const date = new Date(
    Number(dateKey.slice(0, 4)),
    Number(dateKey.slice(4, 6)) - 1,
    Number(dateKey.slice(6, 8)),
  )
  date.setMonth(date.getMonth() - months)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}${month}${day}`
}

const scopePlatforms = computed<string[]>(() =>
  store.currentPlatform === 'all' ? store.visiblePlatformIds : [store.currentPlatform],
)

const scopeLabel = computed(() => {
  if (store.currentPlatform !== 'all') return platformLabel(store.currentPlatform)
  if (store.currentGroup === 'cn') return `国内平台（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'intl') return `国际平台（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'media') return `主流媒体（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'finance') return `财经（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'policy') return `政策（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'sports') return `体育（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'weather') return `天气（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'security') return `网络安全（${store.visiblePlatformIds.length} 个）`
  if (store.currentGroup === 'academic') return `学术平台（${store.visiblePlatformIds.length} 个）`
  return `全部平台（${store.visiblePlatformIds.length} 个）`
})

function getChunkKeys(): string[] {
  if (!store.index) return []
  const allowed = new Set(scopePlatforms.value)
  const cutoff = searchAllHistory.value ? '' : monthsAgo(store.latestDate, 12)
  const keys = new Set<string>()
  for (const [date, dayPlatforms] of Object.entries(store.index.days)) {
    if (cutoff && date < cutoff) continue
    for (const plat of Object.keys(dayPlatforms)) {
      if (!allowed.has(plat)) continue
      keys.add(searchChunkKey(plat, date))
    }
  }
  return [...keys]
}

function resetResults() {
  searchResults.value = []
  store.searchResults = []
  searching.value = false
  searchProgress.value = { loaded: 0, total: 0 }
  // 让 worker 停掉还在加载的旧请求
  requestId += 1
  worker?.postMessage({
    id: requestId,
    cancel: true,
    query: '',
    fuzzy: false,
    chunkKeys: [],
    version: '',
  })
}

function doSearch() {
  const q = searchQuery.value.trim()
  // 单字中文仍然允许；其余情况至少两个字，避免用 1 个字母扫全部历史
  const tooShort = q.length < 2 && !/^[\u3400-\u9fff]$/.test(q)
  if (!q || tooShort) {
    resetResults()
    return
  }
  const chunkKeys = getChunkKeys()
  if (!chunkKeys.length) {
    resetResults()
    return
  }
  searching.value = true
  searchProgress.value = { loaded: 0, total: chunkKeys.length }
  requestId += 1
  ensureWorker().postMessage({
    id: requestId,
    query: q,
    fuzzy: searchFuzzy.value,
    chunkKeys,
    version: store.meta?.dateRange?.[1] ?? '',
  })
}

const debouncedSearch = useDebounceFn(doSearch, 300)

watch(searchQuery, () => debouncedSearch())
watch(searchFuzzy, () => debouncedSearch())
watch(searchAllHistory, () => debouncedSearch())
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
        搜索范围：{{ scopeLabel }} · {{ searchAllHistory ? '全部历史' : '近 12 个月' }}。
      </p>
      <p class="sr-only" role="status" aria-live="polite">
        {{ searching ? `搜索中…已加载 ${searchProgress.loaded}/${searchProgress.total} 个分块` : searchQuery.trim() ? `找到 ${searchResults.length} 条结果` : '' }}
      </p>
      <p
        v-if="store.currentPlatform === 'all' && store.visiblePlatformIds.length > 5"
        class="mt-1 text-xs text-amber-600 dark:text-amber-400"
      >
        范围较大时会加载较多索引分块；想更快可以先用上面的平台选择器选一个平台，或把范围切到「近 12 个月」。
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
        <div class="flex flex-wrap items-center gap-3 shrink-0 self-end sm:self-auto">
          <div class="flex items-center gap-2">
            <span class="text-xs text-gray-400 dark:text-gray-500 whitespace-nowrap">
              匹配方式
            </span>
            <n-switch v-model:value="searchFuzzy" size="medium">
              <template #checked><span class="text-xs font-medium text-white">模糊匹配</span></template>
              <template #unchecked><span class="text-xs font-medium text-gray-700 dark:text-gray-100">精确匹配</span></template>
            </n-switch>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs text-gray-400 dark:text-gray-500 whitespace-nowrap">
              范围
            </span>
            <n-switch v-model:value="searchAllHistory" size="medium">
              <template #checked><span class="text-xs font-medium text-white">全部历史</span></template>
              <template #unchecked><span class="text-xs font-medium text-gray-700 dark:text-gray-100">近 12 个月</span></template>
            </n-switch>
          </div>
        </div>
      </div>
      <p v-if="searching" class="mt-2 text-xs text-gray-400 dark:text-gray-500">
        已加载 {{ searchProgress.loaded }}/{{ searchProgress.total }} 个分块…
      </p>
    </div>

    <div
      v-if="searchResults.length > 0 || (searchQuery.trim().length >= 1 || searching)"
      class="px-3 pb-3 sm:px-4 sm:pb-4"
    >
      <n-spin :show="searching && searchResults.length === 0" size="small">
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