<script setup lang="ts">
import { useAiStore } from '../stores/ai'
import { useMessage } from 'naive-ui'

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
        <button
          type="button"
          class="inline-flex size-5 items-center justify-center rounded text-gray-400 hover:text-gray-700 dark:hover:text-gray-200"
          aria-label="关闭翻译面板"
          @click="open = false"
        >
          ×
        </button>
      </div>

      <n-button block secondary size="small" class="mt-2" @click="ai.openSettings()">
        配置 API
      </n-button>

      <div class="mt-2">
        <div class="mb-1 text-xs text-en-text-secondary">目标语言</div>
        <n-select v-model:value="lang" :options="languages" size="small" aria-label="翻译目标语言" />
      </div>

      <n-button
        block
        type="primary"
        size="small"
        class="mt-3"
        :loading="ai.translatingAll"
        @click="start"
      >
        开始翻译
      </n-button>

      <p v-if="ai.translatingAll" class="mt-1 text-xs text-en-text-secondary">
        {{ ai.allProgress.done }}/{{ ai.allProgress.total }}
      </p>
      <p v-if="!ai.configured" class="mt-1 text-xs text-amber-600 dark:text-amber-400">
        尚未配置 API
      </p>
    </div>

    <button
      type="button"
      class="flex size-12 items-center justify-center rounded-full bg-blue-600 text-lg font-semibold text-white shadow-lg transition-colors hover:bg-blue-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
      aria-label="AI 翻译"
      :aria-expanded="open"
      :title="'AI 翻译'"
      @click="open = !open"
    >
      译
    </button>
  </div>
</template>
