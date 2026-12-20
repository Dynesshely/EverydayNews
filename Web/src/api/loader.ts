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
  const key = 'everydaynews:index'
  const cached = sessionGet<IndexData>(key)
  if (cached) return Promise.resolve(cached)
  return fetchJSON<IndexData>(DATA_BASE + 'index.json').then(d => { sessionSet(key, d); return d })
}

export function loadMeta(): Promise<MetaInfo> {
  const key = 'everydaynews:meta'
  const cached = sessionGet<MetaInfo>(key)
  if (cached) return Promise.resolve(cached)
  return fetchJSON<MetaInfo>(DATA_BASE + 'meta.json').then(d => { sessionSet(key, d); return d })
}

export function loadDaySummary(date: string): Promise<DaySummary> {
  return fetchJSON<DaySummary>(`${DATA_BASE}day/${date}-summary.json`)
}

export function loadDay(date: string, platform: string): Promise<DayData> {
  return fetchJSON<DayData>(`${DATA_BASE}day/${date}-${platform}.json`)
}

export function loadSearchChunk(chunkKey: string): Promise<SearchEntry[]> {
  return fetchJSON<SearchEntry[]>(`${DATA_BASE}search/${chunkKey}.json`)
}