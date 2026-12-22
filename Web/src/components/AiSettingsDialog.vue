<script setup lang="ts">
import { useAiStore } from '../stores/ai'

const ai = useAiStore()
const draft = ref({ ...ai.settings })
const error = ref('')

const show = computed({
  get: () => ai.showSettings,
  set: (value: boolean) => { ai.showSettings = value },
})

const languages = [
  { label: '简体中文', value: 'zh' },
  { label: 'English', value: 'en' },
  { label: '日本語', value: 'ja' },
  { label: '한국어', value: 'ko' },
]

watch(
  () => ai.showSettings,
  (open) => {
    if (!open) return
    ai.load()
    draft.value = { ...ai.settings }
    error.value = ''
  },
)

function save() {
  if (!draft.value.baseUrl.trim() || !draft.value.apiKey.trim() || !draft.value.model.trim()) {
    error.value = 'Base URL、API Key、模型都要填写'
    return
  }
  ai.saveSettings({
    baseUrl: draft.value.baseUrl.trim(),
    apiKey: draft.value.apiKey.trim(),
    model: draft.value.model.trim(),
    targetLang: draft.value.targetLang,
  })
  ai.showSettings = false
}

function clear() {
  ai.clearSettings()
  draft.value = { ...ai.settings }
  error.value = ''
}
</script>

<template>
  <n-modal
    v-model:show="show"
    preset="card"
    title="AI 翻译设置"
    :style="{ width: '560px', maxWidth: 'calc(100vw - 32px)' }"
    :bordered="false"
  >
    <div class="space-y-4">
      <n-alert type="warning" :bordered="false">
        密钥以<strong>明文</strong>保存在本机 localStorage，任何能在此站点执行脚本的人都可以读取。请使用专用、限额、可随时吊销的 Key。
      </n-alert>

      <n-form-item label="API Base URL" :show-feedback="false">
        <n-input v-model:value="draft.baseUrl" placeholder="https://api.openai.com/v1" />
      </n-form-item>

      <n-form-item label="API Key" :show-feedback="false">
        <n-input
          v-model:value="draft.apiKey"
          type="password"
          show-password-on="click"
          placeholder="sk-..."
        />
      </n-form-item>

      <n-form-item label="模型" :show-feedback="false">
        <n-input v-model:value="draft.model" placeholder="gpt-4o-mini" />
      </n-form-item>

      <n-form-item label="目标语言" :show-feedback="false">
        <n-select v-model:value="draft.targetLang" :options="languages" />
      </n-form-item>

      <p class="text-xs text-en-text-secondary">
        接口按 OpenAI 兼容的 <code>/chat/completions</code> 调用；Base URL 可以以 <code>/v1</code> 结尾，也可以直接填完整的 <code>/chat/completions</code> 地址。
      </p>

      <n-alert v-if="error || ai.lastError" type="error" :bordered="false">
        {{ error || ai.lastError }}
      </n-alert>
    </div>

    <template #footer>
      <div class="flex items-center justify-between gap-3">
        <n-button quaternary type="error" @click="clear">清除密钥</n-button>
        <div class="flex items-center gap-2">
          <n-button quaternary @click="ai.showSettings = false">取消</n-button>
          <n-button type="primary" @click="save">保存</n-button>
        </div>
      </div>
    </template>
  </n-modal>
</template>
