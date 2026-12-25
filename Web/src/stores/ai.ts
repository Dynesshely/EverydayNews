import { defineStore } from 'pinia'

export interface AiSettings {
  baseUrl: string
  apiKey: string
  model: string
  targetLang: string
}

const SETTINGS_KEY = 'everydaynews:ai-settings-v1'
const CACHE_KEY = 'everydaynews:ai-cache-v1'
const MAX_CACHE = 4000

const DEFAULT_SETTINGS: AiSettings = {
  baseUrl: 'https://api.openai.com/v1',
  apiKey: '',
  model: 'gpt-4o-mini',
  targetLang: 'zh',
}

const LANG_NAMES: Record<string, string> = {
  zh: '简体中文',
  en: 'English',
  ja: '日本語',
  ko: '한국어',
}

function hashText(text: string): string {
  let hash = 2166136261
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i)
    hash = Math.imul(hash, 16777619)
  }
  return (hash >>> 0).toString(36)
}

function loadSettings(): AiSettings {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY)
    if (!raw) return { ...DEFAULT_SETTINGS }
    const parsed = JSON.parse(raw) as Partial<AiSettings>
    return { ...DEFAULT_SETTINGS, ...parsed }
  } catch {
    return { ...DEFAULT_SETTINGS }
  }
}

function loadCache(): Record<string, string> {
  try {
    const raw = localStorage.getItem(CACHE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, string>) : {}
  } catch {
    return {}
  }
}

function chatEndpoint(baseUrl: string): string {
  const base = baseUrl.trim().replace(/\/+$/, '')
  if (!base) throw new Error('请填写 API Base URL')
  if (base.endsWith('/chat/completions')) return base
  return base + '/chat/completions'
}

let activeAbort: AbortController | null = null

export const useAiStore = defineStore('ai', {
  state: () => ({
    settings: { ...DEFAULT_SETTINGS } as AiSettings,
    cache: {} as Record<string, string>,
    activeCards: {} as Record<string, boolean>,
    translating: {} as Record<string, boolean>,
    loaded: false,
    showSettings: false,
    lastError: '',
    pageCards: [] as { id: string; titles: string[]; lang: string }[],
    translatingAll: false,
    pauseRequested: false,
    allProgress: { done: 0, total: 0 },
  }),

  getters: {
    configured: (state) => Boolean(state.settings.baseUrl && state.settings.apiKey && state.settings.model),
  },

  actions: {
    load() {
      if (this.loaded) return
      this.settings = loadSettings()
      this.cache = loadCache()
      this.loaded = true
    },

    openSettings() {
      this.load()
      this.showSettings = true
    },

    setPageCards(cards: { id: string; titles: string[]; lang: string }[]) {
      this.pageCards = cards
    },

    setTargetLang(lang: string) {
      this.load()
      if (this.translatingAll) this.pauseAll()
      this.settings = { ...this.settings, targetLang: lang }
      this.activeCards = {}
      try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(this.settings))
      } catch {
        /* ignore */
      }
    },

    async translateAll() {
      this.load()
      this.lastError = ''
      if (!this.configured) {
        this.showSettings = true
        return
      }
      if (this.translatingAll) return
      this.pauseRequested = false
      const pending = this.pageCards.filter(
        (card) => card.lang !== this.settings.targetLang && !this.activeCards[card.id] && card.titles.length > 0,
      )
      this.allProgress = { done: 0, total: pending.length }
      if (pending.length === 0) return
      this.translatingAll = true
      try {
        for (const card of pending) {
          if (this.pauseRequested) break
          const ok = await this.toggleCard(card.id, card.titles, card.lang)
          if (ok) this.allProgress.done += 1
          if (this.lastError || this.pauseRequested) break
        }
      } finally {
        this.translatingAll = false
        activeAbort = null
      }
    },

    pauseAll() {
      if (!this.translatingAll) return
      this.pauseRequested = true
      activeAbort?.abort()
    },

    saveSettings(next: AiSettings) {
      this.settings = { ...next }
      this.loaded = true
      try {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify(this.settings))
      } catch {
        /* ignore quota */
      }
    },

    clearSettings() {
      try {
        localStorage.removeItem(SETTINGS_KEY)
        localStorage.removeItem(CACHE_KEY)
      } catch {
        /* ignore */
      }
      if (this.translatingAll) this.pauseAll()
      this.settings = { ...DEFAULT_SETTINGS }
      this.cache = {}
      this.activeCards = {}
      this.lastError = ''
    },

    keyFor(text: string): string {
      return this.settings.targetLang + '|' + this.settings.model + '|' + hashText(text)
    },

    translationFor(cardId: string, text: string): string {
      if (!this.activeCards[cardId]) return ''
      const card = this.pageCards.find((item) => item.id === cardId)
      if (card && card.lang === this.settings.targetLang) return ''
      return this.cache[this.keyFor(text)] || ''
    },

    persistCache() {
      try {
        const keys = Object.keys(this.cache)
        if (keys.length > MAX_CACHE) {
          for (const key of keys.slice(0, keys.length - MAX_CACHE)) delete this.cache[key]
        }
        localStorage.setItem(CACHE_KEY, JSON.stringify(this.cache))
      } catch {
        /* ignore quota */
      }
    },

    async requestTranslations(texts: string[], signal?: AbortSignal): Promise<string[]> {
      const { baseUrl, apiKey, model, targetLang } = this.settings
      const endpoint = chatEndpoint(baseUrl)
      const langName = LANG_NAMES[targetLang] ?? targetLang
      const response = await fetch(endpoint, {
        method: 'POST',
        signal,
        headers: {
          'Content-Type': 'application/json',
          Authorization: 'Bearer ' + apiKey,
        },
        body: JSON.stringify({
          model,
          temperature: 0,
          messages: [
            {
              role: 'system',
              content:
                '你是一名翻译引擎。把用户给出的 JSON 字符串数组逐条翻译成' + langName +
                '。保持人名、机构名、数字、URL 不变；不要添加解释；只输出 JSON 数组，元素数量与输入一致。',
            },
            { role: 'user', content: JSON.stringify(texts) },
          ],
        }),
      })

      const raw = await response.text()
      if (!response.ok) {
        throw new Error('接口返回 ' + response.status + '：' + raw.slice(0, 180))
      }

      let data: any
      try {
        data = JSON.parse(raw)
      } catch {
        throw new Error('接口返回的不是 JSON')
      }

      let content = data?.choices?.[0]?.message?.content
      if (Array.isArray(content)) {
        content = content.map((part: any) => part?.text ?? '').join('')
      }
      if (typeof content !== 'string' || !content.trim()) {
        throw new Error('响应里没有翻译结果')
      }

      const cleaned = content.trim().replace(/^```(?:json)?/i, '').replace(/```$/, '').trim()
      let parsed: unknown
      try {
        parsed = JSON.parse(cleaned)
      } catch {
        throw new Error('模型输出不是合法 JSON')
      }
      if (!Array.isArray(parsed)) throw new Error('模型输出不是数组')
      if (parsed.length !== texts.length) {
        throw new Error('翻译条数不一致（期望 ' + texts.length + '，实际 ' + parsed.length + '）')
      }
      return parsed.map((value) => String(value ?? ''))
    },

    async toggleCard(cardId: string, texts: string[], lang = ''): Promise<boolean> {
      this.load()
      this.lastError = ''
      if (lang && lang === this.settings.targetLang) return false
      if (!this.configured) {
        this.showSettings = true
        return false
      }
      if (this.activeCards[cardId]) {
        this.activeCards[cardId] = false
        return true
      }

      const unique = [...new Set(texts.map((text) => text.trim()).filter(Boolean))]
      const missing = unique.filter((text) => !this.cache[this.keyFor(text)])
      if (missing.length > 0) {
        this.translating[cardId] = true
        const controller = new AbortController()
        activeAbort = controller
        try {
          const translated = await this.requestTranslations(missing, controller.signal)
          missing.forEach((text, index) => {
            const value = translated[index]
            if (value) this.cache[this.keyFor(text)] = value
          })
          this.persistCache()
        } catch (error) {
          if (error && typeof error === 'object' && (error as { name?: string }).name === 'AbortError') {
            return false
          }
          this.lastError = error instanceof Error ? error.message : String(error)
          return false
        } finally {
          this.translating[cardId] = false
          if (activeAbort === controller) activeAbort = null
        }
      }

      this.activeCards[cardId] = true
      return true
    },
  },
})