import { defineStore } from 'pinia'
import type {
  IndexData, DayData, Platform, SearchEntry, ThemeMode, MetaInfo, DaySummary,
} from '../types'
import { loadIndex, loadDay, loadMeta, loadDaySummary } from '../api/loader'
import { darkTheme } from 'naive-ui'
import type { GlobalTheme } from 'naive-ui'
import { SOURCES, allPlatformIds, sourceMeta } from '../utils/sources'

const THEME_KEY = 'everydaynews-theme'

export type SourceGroup = 'all' | 'cn' | 'intl' | 'media' | 'finance' | 'policy' | 'sports' | 'weather' | 'security' | 'academic'

function getSavedTheme(): ThemeMode {
  try {
    const saved = localStorage.getItem(THEME_KEY)
    if (saved === 'dark' || saved === 'light') return saved
  } catch { /* ignore */ }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export const useAppStore = defineStore('app', {
  state: () => ({
    index: null as IndexData | null,
    meta: null as MetaInfo | null,
    currentDate: '' as string,
    /** 当前一级分组：全部 / 国内 / 国际 / 学术 */
    currentGroup: 'all' as SourceGroup,
    /** 'all' = 显示该分组的概览网格；否则 = 单平台 */
    currentPlatform: 'all' as Platform | 'all',
    dayDataList: [] as DayData[],
    /** 「全部/分组」概览用的 day summary（一次请求） */
    daySummary: null as DaySummary | null,
    indexLoading: false,
    dataLoading: false,
    /** 请求序号：防止快速切换日期/平台时旧响应覆盖新状态 */
    requestSeq: 0,
    searchQuery: '',
    searchResults: [] as SearchEntry[],
    themeMode: getSavedTheme(),
  }),

  getters: {
    naiveTheme(): GlobalTheme | null {
      return this.themeMode === 'dark' ? darkTheme : null
    },
    availableDates(): string[] {
      if (!this.index) return []
      return Object.keys(this.index.days).sort()
    },
    latestDate(): string {
      const dates = this.availableDates
      return dates.length > 0 ? dates[dates.length - 1] : ''
    },
    /** 当前分组下可见的平台 id */
    visiblePlatformIds(): string[] {
      if (this.currentGroup === 'all') return allPlatformIds()
      return SOURCES.filter(s => s.group === this.currentGroup).map(s => s.id)
    },
  },

  actions: {
    async loadIndex() {
      this.indexLoading = true
      const [index, meta] = await Promise.all([loadIndex(), loadMeta()])
      this.index = index
      this.meta = meta
      if (!this.currentDate || !Object.prototype.hasOwnProperty.call(this.index.days, this.currentDate)) {
        this.currentDate = this.latestDate
      }
      this.indexLoading = false
    },

    /** 从 URL query 恢复状态（?date=&group=&platform=） */
    hydrateFromQuery(search: string) {
      const params = new URLSearchParams(search)
      const date = params.get('date')
      const platform = params.get('platform')
      const group = params.get('group')
      if (date && /^\d{8}$/.test(date)) this.currentDate = date
      if (platform && platform !== 'all') {
        this.currentPlatform = platform
        const meta = sourceMeta(platform)
        if (meta) this.currentGroup = meta.group
      } else if (group === 'cn' || group === 'intl' || group === 'media' || group === 'finance' || group === 'policy' || group === 'sports' || group === 'weather' || group === 'security' || group === 'academic') {
        this.currentGroup = group
        this.currentPlatform = 'all'
      }
    },

    async loadCurrentView() {
      await this.reloadView()
    },

    async reloadView() {
      if (!this.currentDate) return
      const token = ++this.requestSeq
      this.dataLoading = true
      try {
        if (this.currentPlatform === 'all') {
          const summary = await loadDaySummary(this.currentDate).catch(() => null)
          if (token !== this.requestSeq) return
          this.daySummary = summary
          this.dayDataList = []
        } else {
          const data = await loadDay(this.currentDate, this.currentPlatform)
          if (token !== this.requestSeq) return
          this.dayDataList = [data]
          this.daySummary = null
        }
      } finally {
        if (token === this.requestSeq) this.dataLoading = false
      }
    },

    setDate(date: string) {
      if (!date) return
      this.currentDate = date
      void this.reloadView()
    },

    setGroup(group: SourceGroup) {
      this.currentGroup = group
      this.currentPlatform = 'all'
      void this.reloadView()
    },

    async setPlatform(platform: Platform | 'all') {
      this.currentPlatform = platform
      if (platform !== 'all') {
        const meta = sourceMeta(platform)
        if (meta) this.currentGroup = meta.group
      }
      await this.reloadView()
    },

    stepDate(delta: number) {
      const dates = this.availableDates
      if (!dates.length) return
      let idx = dates.indexOf(this.currentDate)
      if (idx < 0) idx = dates.length - 1
      const next = Math.max(0, Math.min(dates.length - 1, idx + delta))
      if (next !== idx) this.setDate(dates[next])
    },

    toggleTheme() {
      this.themeMode = this.themeMode === 'light' ? 'dark' : 'light'
      try { localStorage.setItem(THEME_KEY, this.themeMode) } catch { /* ignore */ }
    },
  },
})