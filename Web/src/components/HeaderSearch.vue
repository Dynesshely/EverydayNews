<script setup lang="ts">
import { useAppStore } from '../stores/app'
import type { SearchEntry } from '../types'
import SearchResultItem from './SearchResultItem.vue'
import { Search } from '@vicons/carbon'

const store = useAppStore()
const open = ref(false)
const anchor = ref<HTMLElement | null>(null)
const box = ref({ left: 0, top: 0, width: 320 })
const results = computed(() => store.searchResults.slice(0, 8))

function updateBox() {
  if (!anchor.value) return
  const rect = anchor.value.getBoundingClientRect()
  const width = Math.min(Math.max(rect.width, 320), window.innerWidth - 16)
  const left = Math.max(8, Math.min(rect.left, window.innerWidth - width - 8))
  box.value = { left, top: rect.bottom + 6, width }
}

function onFocus() {
  updateBox()
  open.value = true
}

function onBlur() {
  window.setTimeout(() => { open.value = false }, 150)
}

function pick(entry: SearchEntry) {
  store.setDate(entry.date)
  void store.setPlatform(entry.platform)
  open.value = false
}
</script>

<template>
  <div ref="anchor" class="relative min-w-0">
    <n-input
      v-model:value="store.searchQuery"
      size="small"
      round
      clearable
      placeholder="搜索热搜关键词…"
      aria-label="搜索热搜关键词"
      @focus="onFocus"
      @blur="onBlur"
    >
      <template #prefix>
        <n-icon :size="14"><Search /></n-icon>
      </template>
    </n-input>

    <Teleport to="body">
      <div
        v-if="open && store.searchQuery.trim() && results.length"
        class="fixed z-[100] max-h-96 overflow-y-auto rounded-xl border border-en-border bg-white shadow-xl dark:bg-[#141519]"
        :style="{ left: box.left + 'px', top: box.top + 'px', width: box.width + 'px' }"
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
    </Teleport>
  </div>
</template>
