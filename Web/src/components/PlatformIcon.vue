<script setup lang="ts">
import { sourceColor, sourceIcon, sourceIconMask, sourceIconPath, sourceMeta } from '../utils/sources'
import { BILIBILI_ICONS, MASKED_ICONS, PLATFORM_MARKS, THEME_ICONS } from '../utils/platformMarks'

const props = withDefaults(defineProps<{ platform: string; size?: 'sm' | 'md' }>(), {
  size: 'md',
})

const failed = ref(false)
const isMedia = computed(() =>
  ['media', 'finance', 'policy', 'sports', 'weather', 'security'].includes(sourceMeta(props.platform)?.group ?? ''),
)

const baseClass = computed(() => (props.size === 'sm' ? 'size-4' : 'size-5'))
const biliTileClass = computed(() => (props.size === 'sm' ? 'size-4 rounded-[4px]' : 'size-5 rounded-md'))
const biliImgClass = computed(() => (props.size === 'sm' ? 'size-3' : 'size-4'))

function maskStyle(id: string) {
  const url = `url(${sourceIconMask(id)})`
  return { maskImage: url, WebkitMaskImage: url }
}
</script>

<template>
  <!-- B 站：站点 favicon + 圆角底 -->
  <span
    v-if="BILIBILI_ICONS.has(platform)"
    class="flex shrink-0 items-center justify-center bg-[#00a1d6]/10 ring-1 ring-black/5 dark:bg-white/10 dark:ring-white/10"
    :class="biliTileClass"
  >
    <img
      :src="sourceIcon(platform)"
      alt=""
      loading="lazy"
      class="object-contain"
      :class="biliImgClass"
    />
  </span>

  <!-- 单色 SVG 主体 -->
  <svg
    v-else-if="PLATFORM_MARKS[platform]"
    :viewBox="PLATFORM_MARKS[platform].viewBox"
    fill="currentColor"
    aria-hidden="true"
    class="shrink-0 text-gray-800 dark:text-gray-100"
    :class="baseClass"
  >
    <path :d="PLATFORM_MARKS[platform].path" />
  </svg>

  <!-- 深浅两套图 -->
  <span
    v-else-if="THEME_ICONS[platform]"
    class="shrink-0"
    :class="size === 'sm' ? 'size-4' : THEME_ICONS[platform].size"
  >
    <img
      :src="sourceIconPath(THEME_ICONS[platform].light)"
      alt=""
      loading="lazy"
      class="size-full rounded-[4px] object-contain dark:hidden"
    />
    <img
      :src="sourceIconPath(THEME_ICONS[platform].dark)"
      alt=""
      loading="lazy"
      class="hidden size-full rounded-[4px] object-contain dark:block"
    />
  </span>

  <!-- PNG alpha 遮罩主体 -->
  <span
    v-else-if="MASKED_ICONS.has(platform)"
    class="inline-block shrink-0 bg-gray-800 [mask-size:contain] [mask-repeat:no-repeat] [mask-position:center] [-webkit-mask-size:contain] [-webkit-mask-repeat:no-repeat] [-webkit-mask-position:center] dark:bg-gray-100"
    :class="baseClass"
    :style="maskStyle(platform)"
    aria-hidden="true"
  ></span>

  <!-- 普通平台 favicon（媒体源加白色圆角底，避免深色主题下黑色 logo 不可见） -->
  <span
    v-else-if="!failed && isMedia"
    class="flex shrink-0 items-center justify-center rounded-[4px] bg-white p-[2px] ring-1 ring-black/5 dark:ring-white/20"
    :class="baseClass"
  >
    <img
      :src="sourceIcon(platform)"
      alt=""
      loading="lazy"
      class="size-full rounded-[3px] object-contain"
      @error="failed = true"
    />
  </span>
  <img
    v-else-if="!failed"
    :src="sourceIcon(platform)"
    alt=""
    loading="lazy"
    class="shrink-0 rounded-[4px] object-contain"
    :class="baseClass"
    @error="failed = true"
  />
  <span
    v-else
    class="shrink-0 rounded-full"
    :class="baseClass"
    :style="{ backgroundColor: sourceColor(platform) }"
  ></span>
</template>