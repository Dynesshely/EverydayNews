<script setup lang="ts">
import { useAppStore } from '../stores/app'
import type { SearchEntry } from '../types'
import SearchResultItem from './SearchResultItem.vue'
import { Search } from '@vicons/carbon'

const store = useAppStore()
const open = ref(false)
const results = computed(() => store.searchResults.slice(0, 8))

function pick(entry: SearchEntry) {
  store.setDate(entry.date)
  void store.setPlatform(entry.platform)
  open.value = false
}

function onBlur() {
  window.setTimeout(() => { open.value = false }, 150)
}
</script>

<template>
  <div class="relative">
    <n-input
      v-model:value="store.searchQuery"
      size="small"
      round
      clearable
      placeholder="搜索热搜关键词…"
      aria-label="搜索热搜关键词"
      @focus="open = true"
      @blur="onBlur"
    >
      <template #prefix>
        <n-icon :size="14"><Search /></n-icon>
      </template>
    </n-input>
    <div
      v-if="open && store.searchQuery.trim() && results.length"
      class="absolute left-0 right-0 top-full z-50 mt-2 max-h-80 overflow-y-auto rounded-xl border border-en-border bg-white shadow-xl dark:bg-[#141519]"
      @mousedown.prevent
    >
      <SearchResultItem
        v-for="(entry, idx) in results"
        :key="`${entry.date}-${entry.minutes}-${entry.platform}-${idx}`"
        :entry="entry"
        :query="store.searchQuery"
        @click="pick"
      />
    </div>
  </div>
</template>
