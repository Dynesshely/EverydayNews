<script setup lang="ts">
import { useAppStore } from '../stores/app'

const store = useAppStore()
</script>

<template>
  <div class="flex items-center gap-2">
  <n-date-picker
    :value="store.currentDate ? new Date(
      parseInt(store.currentDate.slice(0, 4)),
      parseInt(store.currentDate.slice(4, 6)) - 1,
      parseInt(store.currentDate.slice(6, 8)),
    ).getTime() : null"
    @update:value="(v: number | null) => {
      if (v) {
        const d = new Date(v)
        const y = d.getFullYear()
        const m = String(d.getMonth() + 1).padStart(2, '0')
        const day = String(d.getDate()).padStart(2, '0')
        store.setDate(`${y}${m}${day}`)
      }
    }"
    type="date"
    :input-props="{ 'aria-label': '选择日期' }"
    :is-date-disabled="(ts: number) => {
      const d = new Date(ts)
      const y = d.getFullYear()
      const m = String(d.getMonth() + 1).padStart(2, '0')
      const day = String(d.getDate()).padStart(2, '0')
      return !store.availableDates.includes(`${y}${m}${day}`)
    }"
    clearable
    size="medium"
    class="w-44"
  />
  <n-button
    size="medium"
    secondary
    :disabled="store.currentDate === store.latestDate"
    aria-label="回到最新日期"
    @click="store.setDate(store.latestDate)"
  >最新</n-button>
  </div>
</template>