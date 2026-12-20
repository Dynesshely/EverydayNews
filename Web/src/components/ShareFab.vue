<script setup lang="ts">
import { useAppStore } from '../stores/app'
import { useShareStore } from '../stores/share'
import { formatDate } from '../utils/format'
import { Share } from '@vicons/carbon'

const store = useAppStore()
const share = useShareStore()
const busy = ref(false)

async function sharePage() {
  if (busy.value || share.generating) return
  const target = document.querySelector('[data-share-region="cards"]') as HTMLElement | null
  if (!target) return
  busy.value = true
  try {
    const { shareElement } = await import('../share/poster')
    const platforms = store.daySummary ? Object.keys(store.daySummary.platforms).length : 0
    const count = store.daySummary
      ? Object.values(store.daySummary.platforms).reduce((sum, item) => sum + item.count, 0)
      : 0
    await shareElement(target, {
      title: `每日热搜档案 · ${formatDate(store.currentDate)}`,
      subtitle: `${platforms} 个平台 · ${count.toLocaleString('zh-CN')} 条快照`,
      filename: `everydaynews-${store.currentDate}.png`,
      layout: 'cards',
    })
  } catch (error) {
    console.error(error)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button
    v-if="store.currentPlatform === 'all'"
    type="button"
    class="fixed bottom-6 right-6 z-40 flex size-14 items-center justify-center rounded-full bg-en-primary text-white shadow-lg shadow-black/20 transition-all hover:bg-en-primary-hover hover:shadow-xl active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400 focus-visible:ring-offset-2 disabled:opacity-70"
    :disabled="busy || share.generating"
    aria-label="分享当日卡片"
    title="分享当日卡片"
    @click="sharePage"
  >
    <span
      v-if="busy || share.generating"
      class="size-5 animate-spin rounded-full border-2 border-white/40 border-t-white"
    ></span>
    <n-icon v-else :size="24"><Share /></n-icon>
  </button>
</template>
