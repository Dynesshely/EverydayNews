<script setup lang="ts">
import { useAppStore } from './stores/app'
import { zhCN, dateZhCN } from 'naive-ui'
import type { GlobalThemeOverrides } from 'naive-ui'
import AppHeader from './components/AppHeader.vue'
import PlatformTabs from './components/PlatformTabs.vue'
import DateNavigator from './components/DateNavigator.vue'
import SearchPanel from './components/SearchPanel.vue'
import HeaderToolbar from './components/HeaderToolbar.vue'
import DayView from './components/DayView.vue'
import AppFooter from './components/AppFooter.vue'
import { defineAsyncComponent } from 'vue'

const TrendChart = defineAsyncComponent(() => import('./components/TrendChart.vue'))
const ShareFab = defineAsyncComponent(() => import('./components/ShareFab.vue'))
const ShareDialog = defineAsyncComponent(() => import('./components/ShareDialog.vue'))
const AiSettingsDialog = defineAsyncComponent(() => import('./components/AiSettingsDialog.vue'))
const AiTranslateFab = defineAsyncComponent(() => import('./components/AiTranslateFab.vue'))

const store = useAppStore()
store.hydrateFromQuery(location.search)
store.loadIndex().then(() => store.loadCurrentView())

// 顶栏：滚动后展开为全宽并滑入工具条
const docked = ref(false)
const headerPad = computed(() =>
  docked.value ? '1rem' : 'max(1rem, calc((100vw - 69rem) / 2))',
)
function onScroll() {
  docked.value = window.scrollY > 140
}

const trendRef = ref<{ showTrend: (title: string, platform?: string) => void } | null>(null)
const trendVisible = ref(false)

async function handleShowTrend(title: string, platform?: string) {
  trendVisible.value = true
  // 异步组件首次点击时 chunk 还没下来：等它挂载完再调用 showTrend
  await import('./components/TrendChart.vue')
  await nextTick()
  let guard = 0
  while (!trendRef.value && guard++ < 20) await nextTick()
  trendRef.value?.showTrend(title, platform)
}

// --- URL 状态：?date=YYYYMMDD&group=cn|intl&platform=<source id> ---
function writeUrlState() {
  const params = new URLSearchParams(location.search)
  // 只有用户主动选择了非最新日期时才把 date 写进 URL；停在最新日期时保持干净的根地址，
  // 避免把「当时的默认日期」永久钉在 URL 里（第二天再打开就停在旧日期）。
  if (store.currentDate && store.currentDate !== store.latestDate) params.set('date', store.currentDate)
  else params.delete('date')
  if (store.currentPlatform !== 'all') {
    params.set('platform', store.currentPlatform)
    params.delete('group')
  } else {
    params.delete('platform')
    if (store.currentGroup !== 'all') params.set('group', store.currentGroup)
    else params.delete('group')
  }
  const qs = params.toString()
  history.replaceState(null, '', qs ? `${location.pathname}?${qs}${location.hash}` : location.pathname + location.hash)
}

watch(
  () => [store.currentDate, store.latestDate, store.currentGroup, store.currentPlatform],
  () => writeUrlState(),
)

// --- 键盘快捷键与 popstate ---
function onKeydown(event: KeyboardEvent) {
  const el = event.target as HTMLElement | null
  if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable)) return
  if (event.key === 'ArrowLeft') store.stepDate(-1)
  else if (event.key === 'ArrowRight') store.stepDate(1)
}

// 切换日期后回到页面顶部（避免停留在旧的滚动位置）
watch(
  () => store.currentDate,
  () => {
    if (typeof window !== 'undefined') window.scrollTo({ top: 0 })
  },
)

function onPopState() {
  store.hydrateFromQuery(location.search)
  void store.reloadView()
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('popstate', onPopState)
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('popstate', onPopState)
  window.removeEventListener('scroll', onScroll)
})

// Naive UI 主题覆盖，与 main.css 中的 en-* 设计变量保持一致
const themeOverrides = computed<GlobalThemeOverrides>(() => {
  const dark = store.themeMode === 'dark'
  const primary = dark ? '#4f8ff7' : '#2563eb'
  const primaryHover = dark ? '#6ea3f8' : '#3b76f0'
  const primaryPressed = dark ? '#3f7de0' : '#1d4ed8'
  const surface = dark ? '#141519' : '#ffffff'
  const surfaceAlt = dark ? '#1c1e24' : '#f0f1f4'
  const border = dark ? '#26282f' : '#e3e5e9'
  const textPrimary = dark ? '#e8eaee' : '#1f2329'
  const textSecondary = dark ? '#a7adb8' : '#5b6470'
  const textMuted = dark ? '#6b7280' : '#8b93a1'
  return {
    common: {
      primaryColor: primary,
      primaryColorHover: primaryHover,
      primaryColorPressed: primaryPressed,
      primaryColorSuppl: primary,
      fontSize: '14px',
      borderRadius: '8px',
      borderRadiusSmall: '6px',
      bodyColor: dark ? '#0c0d10' : '#f6f7f9',
      cardColor: surface,
      modalColor: surface,
      popoverColor: surface,
      tableColor: surface,
      inputColor: surface,
      inputColorDisabled: surfaceAlt,
      actionColor: surfaceAlt,
      hoverColor: dark ? 'rgba(255, 255, 255, 0.06)' : 'rgba(15, 23, 42, 0.04)',
      borderColor: border,
      dividerColor: border,
      textColorBase: textPrimary,
      textColor1: textPrimary,
      textColor2: textSecondary,
      textColor3: textMuted,
      placeholderColor: textMuted,
      iconColor: textMuted,
    },
    Button: {
      fontWeight: '500',
    },
    Card: {
      borderRadius: '12px',
      borderColor: border,
      boxShadow: dark ? 'none' : '0 1px 2px rgba(15, 23, 42, 0.05)',
    },
    Input: {
      border: `1px solid ${border}`,
      borderHover: `1px solid ${primaryHover}`,
      borderFocus: `1px solid ${primary}`,
      boxShadowFocus: `0 0 0 2px ${dark ? 'rgba(79, 143, 247, 0.25)' : 'rgba(37, 99, 235, 0.15)'}`,
    },
    Tabs: {
      tabFontWeightActive: '600',
      tabTextColorBar: textSecondary,
      tabTextColorBarHover: textPrimary,
      tabTextColorBarActive: primary,
      barColor: primary,
      tabBorderColor: border,
    },
    DataTable: {
      thColor: surfaceAlt,
      thColorHover: surfaceAlt,
      tdColor: surface,
      tdColorHover: surfaceAlt,
      borderColor: border,
      thTextColor: textSecondary,
      tdTextColor: textPrimary,
      thFontWeight: '600',
    },
    Switch: {
      railColorActive: primary,
    },
    DatePicker: {
      panelColor: surface,
      panelBoxShadow: dark
        ? '0 4px 16px rgba(0, 0, 0, 0.4)'
        : '0 4px 16px rgba(15, 23, 42, 0.08)',
      itemColorHover: surfaceAlt,
    },
  }
})

// Sync theme with <html> class for Tailwind dark mode
watch(() => store.themeMode, (mode) => {
  const html = document.documentElement
  if (mode === 'dark') {
    html.classList.add('dark')
  } else {
    html.classList.remove('dark')
  }
}, { immediate: true })
</script>

<template>
  <n-config-provider
    :theme="store.naiveTheme"
    :theme-overrides="themeOverrides"
    :locale="zhCN"
    :date-locale="dateZhCN"
  >
    <n-message-provider>
      <a
        href="#main-content"
        class="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:text-sm focus:text-gray-900 focus:shadow"
      >跳到主要内容</a>
      <div class="min-h-screen">
        <header
          class="sticky top-0 z-20 border-b border-en-border backdrop-saturate-150 transition-colors duration-300"
          :class="docked
            ? 'bg-en-surface/86 shadow-sm backdrop-blur-2xl'
            : 'bg-en-surface/72 backdrop-blur-md'"
        >
          <div
            class="transition-[padding] duration-300 ease-out"
            :style="{ paddingLeft: headerPad, paddingRight: headerPad }"
          >
            <!-- 顶栏固定 64px 高：常态显示品牌，滚动后同一行交叉滑入紧凑工具条（高度不变） -->
            <div class="relative h-16">
              <div
                class="absolute inset-0 flex items-center transition-all duration-300 ease-out"
                :class="docked ? 'pointer-events-none -translate-y-2 opacity-0' : 'translate-y-0 opacity-100'"
                :inert="docked"
                :aria-hidden="docked"
              >
                <AppHeader />
              </div>
              <div
                class="absolute inset-0 flex items-center transition-all duration-300 ease-out"
                :class="docked ? 'translate-y-0 opacity-100' : 'pointer-events-none translate-y-2 opacity-0'"
                :inert="!docked"
                :aria-hidden="!docked"
              >
                <HeaderToolbar />
              </div>
            </div>
          </div>
        </header>
        <div>
          <div id="main-content" class="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
            <section class="space-y-1.5">
              <h2 class="text-2xl font-semibold tracking-tight text-en-text">
                每日热搜档案
              </h2>
              <p class="text-sm text-en-text-secondary">
                收录 {{ store.meta?.platforms?.length ?? 24 }} 个平台 · {{ store.meta?.totalDays ?? '…' }} 天 · {{ (store.meta?.totalItems ?? 0).toLocaleString('zh-CN') }} 条快照，可按日期与平台浏览，支持标题检索与趋势回看。
              </p>
            </section>

            <section class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div class="min-w-0 overflow-x-auto">
                <PlatformTabs />
              </div>
              <div class="shrink-0 self-start sm:self-auto">
                <DateNavigator />
              </div>
            </section>

            <SearchPanel />

            <DayView @show-trend="handleShowTrend" />
            <AppFooter />
            <ShareFab />
            <ShareDialog />
            <AiSettingsDialog />
            <AiTranslateFab />
            <TrendChart v-if="trendVisible" ref="trendRef" />
          </div>
        </div>
      </div>
    </n-message-provider>
  </n-config-provider>
</template>