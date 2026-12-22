<script setup lang="ts">
import { useAiStore } from '../stores/ai'

const props = defineProps<{ cardId: string; text: string }>()
const ai = useAiStore()
ai.load()

const translation = computed(() => ai.translationFor(props.cardId, props.text))
</script>

<template>
  <div
    v-if="translation"
    class="mt-0.5 text-xs leading-snug text-gray-500 dark:text-gray-400"
  >
    {{ translation }}
  </div>
</template>
