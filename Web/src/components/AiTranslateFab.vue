<script setup lang="ts">
import { useAiStore } from '../stores/ai'
import { useMessage } from 'naive-ui'
import { Settings, Translate } from '@vicons/carbon'

const ai = useAiStore()
ai.load()
const message = useMessage()
const open = ref(false)

const languages = [
  { label: '简体中文', value: 'zh' },
  { label: 'English', value: 'en' },
  { label: '日本語', value: 'ja' },
  { label: '한국어', value: 'ko' },
]

const lang = computed({
  get: () => ai.settings.targetLang,
  set: (value: string) => ai.setTargetLang(value),
})

const pendingCount = computed(
  () =>
    ai.pageCards.filter(
      (card) =>
        card.lang !== ai.settings.targetLang &&
        !ai.activeCards[card.id] &&
        card.titles.length > 0,
    ).length,
)

const paused = computed(
  () => ai.pauseRequested && !ai.translatingAll && ai.allProgress.done < ai.allProgress.total,
)

async function start() {
  await ai.translateAll()
  if (ai.lastError) message.error(ai.lastError, { duration: 6000 })
}
</script>

<template>
  <div class="fixed bottom-4 left-4 z-30 flex flex-col items-start gap-2">
    <div
      v-if="open"
      class="w-64 rounded-2xl border border-en-border bg-en-surface p-3 shadow-xl"
      role="dialog"
      aria-label="AI 翻译"
    >
      <div class="flex items-center justify-between">
        <span class="text-sm font-semibold text-en-text">AI 翻译</span>
        <div class="flex items-center gap-0.5">
          <button
            type="button"
            class="inline-flex size-6 items-center justify-center rounded-md text-gray-400 transition-colors hover:bg-black/5 hover:text-gray-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 dark:text-gray-500 dark:hover:bg-white/10 dark:hover:text-gray-200"
            aria-label="配置 API"
            title="配置 API"
            @click="ai.openSettings()"
          >
            <n-icon :size="15"><Settings /></n-icon>
          </button>
          <button
            type="button"
            class="inline-flex size-6 items-center justify-center rounded-md text-gray-400 transition-colors hover:bg-black/5 hover:text-gray-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 dark:text-gray-500 dark:hover:bg-white/10 dark:hover:text-gray-200"
            aria-label="关闭翻译面板"
            title="关闭"
            @click="open = false"
          >
            <span class="text-base leading-none">×</span>
          </button>
        </div>
      </div>

      <div class="mt-3 space-y-3">
        <div>
          <div class="mb-1.5 text-xs text-en-text-secondary">目标语言</div>
          <n-select v-model:value="lang" :options="languages" size="small" aria-label="翻译目标语言" />
        </div>

        <n-button
          block
          :type="ai.translatingAll ? 'warning' : 'primary'"
          size="small"
          :disabled="!ai.translatingAll && !ai.configured && pendingCount === 0"
          @click="ai.translatingAll ? ai.pauseAll() : start()"
        >
          {{ ai.translatingAll ? '暂停翻译' : paused ? '继续翻译' : '开始翻译' }}
        </n-button>

        <p v-if="ai.translatingAll" class="text-xs text-en-text-secondary">
          已翻译 {{ ai.allProgress.done }}/{{ ai.allProgress.total }} 张卡片
        </p>
        <p v-else-if="paused" class="text-xs text-amber-600 dark:text-amber-400">
          已暂停 · 完成 {{ ai.allProgress.done }}/{{ ai.allProgress.total }}
        </p>
        <p v-if="!ai.configured" class="text-xs text-amber-600 dark:text-amber-400">
          尚未配置 API，点右上角设置
        </p>
        <p
          v-else-if="!ai.translatingAll && !paused && pendingCount === 0"
          class="text-xs text-en-text-secondary"
        >
          没有需要翻译的卡片（已是目标语言）
        </p>
      </div>
    </div>

    <button
      type="button"
      class="flex size-12 items-center justify-center rounded-full bg-blue-600 text-white shadow-lg transition-colors hover:bg-blue-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
      aria-label="AI 翻译"
      :aria-expanded="open"
      title="AI 翻译"
      @click="open = !open"
    >
      <n-icon :size="22"><Translate /></n-icon>
    </button>
  </div>
</template>