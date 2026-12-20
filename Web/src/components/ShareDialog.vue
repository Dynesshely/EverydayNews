<script setup lang="ts">
import { useShareStore } from '../stores/share'

const store = useShareStore()

const canShareFiles = computed(() => {
  if (typeof navigator === 'undefined' || !store.blob || !navigator.canShare) return false
  try {
    return navigator.canShare({ files: [new File([store.blob], store.filename, { type: 'image/png' })] })
  } catch {
    return false
  }
})

async function shareFile() {
  if (!store.blob) return
  const file = new File([store.blob], store.filename, { type: 'image/png' })
  try {
    await navigator.share({ files: [file], title: 'EverydayNews', text: '每日热搜档案' })
  } catch {
    /* 用户取消 */
  }
}

const copied = ref(false)
const copyFailed = ref(false)

async function copyImage() {
  if (!store.blob) return
  try {
    if (!navigator.clipboard || !('ClipboardItem' in window)) throw new Error('clipboard image unsupported')
    const png = store.blob.type === 'image/png' ? store.blob : new Blob([store.blob], { type: 'image/png' })
    await navigator.clipboard.write([new ClipboardItem({ 'image/png': png })])
    copyFailed.value = false
    copied.value = true
    window.setTimeout(() => { copied.value = false }, 2000)
  } catch (error) {
    console.error(error)
    copyFailed.value = true
    window.setTimeout(() => { copyFailed.value = false }, 2500)
  }
}

watch(() => store.objectUrl, () => { copied.value = false; copyFailed.value = false })

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && store.visible) store.close()
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  store.revoke()
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="store.generating || store.visible"
      class="fixed inset-0 z-[80] flex items-center justify-center bg-black/55 p-4 backdrop-blur-sm"
      @click.self="store.close()"
    >
      <div
        v-if="store.generating"
        class="flex items-center gap-3 rounded-2xl bg-white px-5 py-4 text-sm font-medium text-gray-700 shadow-2xl dark:bg-[#141519] dark:text-gray-200"
      >
        <span class="size-4 animate-spin rounded-full border-2 border-gray-300 border-t-blue-500 dark:border-white/20 dark:border-t-blue-400"></span>
        正在生成分享图…
      </div>

      <div
        v-else
        class="w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-2xl dark:bg-[#141519]"
        role="dialog"
        aria-modal="true"
        aria-label="分享海报"
      >
        <div class="flex max-h-[62vh] items-start justify-center overflow-auto bg-gray-100 p-3 dark:bg-[#0c0d10]">
          <img
            :src="store.objectUrl"
            alt="分享海报预览"
            class="max-h-[58vh] w-auto max-w-full rounded-lg shadow"
          />
        </div>
        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 p-3 dark:border-white/10">
          <span class="text-xs text-gray-400 dark:text-gray-500">长按图片，或下载后分享</span>
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="rounded-lg px-3 py-1.5 text-sm font-medium text-gray-600 transition-colors hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-white/10"
              @click="store.close()"
            >关闭</button>
            <button
              type="button"
              class="rounded-lg border border-en-border px-3 py-1.5 text-sm font-medium text-gray-700 transition-colors hover:bg-gray-100 dark:text-gray-200 dark:hover:bg-white/10"
              @click="copyImage"
            >{{ copied ? '已复制 ✓' : copyFailed ? '复制失败' : '复制图片' }}</button>
            <button
              v-if="canShareFiles"
              type="button"
              class="rounded-lg bg-en-primary px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-en-primary-hover"
              @click="shareFile"
            >分享</button>
            <a
              :href="store.objectUrl"
              :download="store.filename"
              class="rounded-lg bg-en-primary px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-en-primary-hover"
            >下载图片</a>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>