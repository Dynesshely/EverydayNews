import type { IndexData, DayData, SearchEntry, MetaInfo, DaySummary } from '../types'

const cache = new Map<string, unknown>()

export async function fetchJSON<T>(path: string): Promise<T> {
  if (cache.has(path)) return cache.get(path) as T
  const resp = await fetch(path)
  if (!resp.ok) throw new Error(`Failed to load ${path}: ${resp.status}`)
  const data: T = await resp.json()
  cache.set(path, data)
  return data
}

const DATA_BASE = import.meta.env.BASE_URL + 'data/'

function sessionGet<T>(key: string): T | null {
  try {
    const raw = sessionStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : null
  } catch {
    return null
  }
}

function sessionSet(key: string, value: unknown) {
  try {
    sessionStorage.setItem(key, JSON.stringify(value))
  } catch { /* ignore quota errors */ }
}

export function loadIndex(): Promise<IndexData> {
  const key = 'everydaynews:index:v3'
  const cached = sessionGet<IndexData>(key)
  if (cached) return Promise.resolve(cached)
  return fetchJSON<IndexData>(DATA_BASE + 'index.json').then(d => { sessionSet(key, d); return d })
}

export function loadMeta(): Promise<MetaInfo> {
  const key = 'everydaynews:meta:v3'
  const cached = sessionGet<MetaInfo>(key)
  if (cached) return Promise.resolve(cached)
  return fetchJSON<MetaInfo>(DATA_BASE + 'meta.json').then(d => { sessionSet(key, d); return d })
}

const SUMMARY_TTL = 30 * 60 * 1000
const SUMMARY_PREFIX = 'everydaynews:summary:v3:'

function readSummaryCache(key: string): DaySummary | null {
  try {
    const raw = localStorage.getItem(key)
    if (!raw) return null
    const parsed = JSON.parse(raw) as { t: number; v: DaySummary }
    if (!parsed || Date.now() - parsed.t > SUMMARY_TTL) {
      localStorage.removeItem(key)
      return null
    }
    return parsed.v
  } catch {
    return null
  }
}

function pruneSummaryCache(keepKey: string) {
  try {
    const entries: { key: string; t: number }[] = []
    for (let i = 0; i < localStorage.length; i += 1) {
      const key = localStorage.key(i)
      if (!key || !key.startsWith(SUMMARY_PREFIX)) continue
      try {
        const parsed = JSON.parse(localStorage.getItem(key) || '') as { t: number }
        entries.push({ key, t: parsed.t || 0 })
      } catch {
        entries.push({ key, t: 0 })
      }
    }
    entries.sort((a, b) => a.t - b.t)
    while (entries.length > 5) {
      const oldest = entries.shift()
      if (!oldest || oldest.key === keepKey) continue
      localStorage.removeItem(oldest.key)
    }
  } catch {
    /* ignore */
  }
}

export function loadDaySummary(date: string): Promise<DaySummary> {
  const key = SUMMARY_PREFIX + date
  const cached = readSummaryCache(key)
  if (cached) return Promise.resolve(cached)
  return fetchJSON<DaySummary>(`${DATA_BASE}day/${date}-summary.json`).then((data) => {
    try {
      localStorage.setItem(key, JSON.stringify({ t: Date.now(), v: data }))
      pruneSummaryCache(key)
    } catch {
      /* quota */
    }
    return data
  })
}

export function loadDay(date: string, platform: string): Promise<DayData> {
  return fetchJSON<DayData>(`${DATA_BASE}day/${date}-${platform}.json`)
}

export function loadSearchChunk(chunkKey: string): Promise<SearchEntry[]> {
  return fetchJSON<SearchEntry[]>(`${DATA_BASE}search/${chunkKey}.json`)
}