import Fuse from 'fuse.js'
import type { SearchEntry } from '../types'

interface SearchRequest {
  id: number
  query: string
  fuzzy: boolean
  chunkKeys: string[]
  version: string
  cancel?: boolean
}

interface SearchHit {
  entry: SearchEntry
  score: number
}

type RawChunkV2 = {
  v: number
  platforms: string[]
  dates: string[]
  titles: string[]
  rows: [number, number, number, number, number][]
}

type RawChunk = SearchEntry[] | RawChunkV2

const dataCache = new Map<string, SearchEntry[]>()
const fuseCache = new Map<string, Fuse<SearchEntry>>()

let latestId = 0
let controller: AbortController | null = null

const DB_NAME = 'everydaynews-search-v2'
const DB_STORE = 'chunks'
const CONCURRENCY = 6

// worker 里没有 window 的类型，这里用最小结构避免 DOM/webworker lib 冲突
const ctx = self as unknown as {
  onmessage: ((event: MessageEvent<SearchRequest>) => void) | null
  postMessage: (message: unknown) => void
}

// --- IndexedDB（跨会话缓存原始 chunk）---

let dbPromise: Promise<IDBDatabase | null> | null = null
let dbVersion = ''

function openDb(): Promise<IDBDatabase | null> {
  if (dbPromise) return dbPromise
  dbPromise = new Promise((resolve) => {
    try {
      const request = indexedDB.open(DB_NAME, 1)
      request.onupgradeneeded = () => {
        const db = request.result
        if (!db.objectStoreNames.contains(DB_STORE)) db.createObjectStore(DB_STORE)
      }
      request.onsuccess = () => resolve(request.result)
      request.onerror = () => resolve(null)
    } catch {
      resolve(null)
    }
  })
  return dbPromise
}

function idbGet(key: string): Promise<RawChunk | undefined> {
  return openDb().then((db) => {
    if (!db) return undefined
    return new Promise<RawChunk | undefined>((resolve) => {
      try {
        const request = db.transaction(DB_STORE, 'readonly').objectStore(DB_STORE).get(key)
        request.onsuccess = () => resolve(request.result as RawChunk | undefined)
        request.onerror = () => resolve(undefined)
      } catch {
        resolve(undefined)
      }
    })
  })
}

function idbPut(key: string, value: RawChunk): void {
  void openDb().then((db) => {
    if (!db) return
    try {
      db.transaction(DB_STORE, 'readwrite').objectStore(DB_STORE).put(value, key)
    } catch {
      /* quota */
    }
  })
}

/** 数据版本（最新日期）变化时清掉旧缓存，避免搜索结果过期。 */
async function ensureVersion(version: string): Promise<void> {
  if (!version || version === dbVersion) return
  dbVersion = version
  const db = await openDb()
  if (!db) return
  try {
    const stored = await new Promise<string | undefined>((resolve) => {
      const request = db.transaction(DB_STORE, 'readonly').objectStore(DB_STORE).get('__version')
      request.onsuccess = () => resolve(request.result as string | undefined)
      request.onerror = () => resolve(undefined)
    })
    if (stored !== version) {
      const tx = db.transaction(DB_STORE, 'readwrite')
      tx.objectStore(DB_STORE).clear()
      tx.objectStore(DB_STORE).put(version, '__version')
    }
  } catch {
    /* ignore */
  }
}

// --- 分块读取 / 解码 ---

function decodeChunk(raw: RawChunk): SearchEntry[] {
  if (Array.isArray(raw)) return raw
  const { platforms, dates, titles, rows } = raw
  return rows.map(([titleIdx, dateIdx, platformIdx, minutes, rank]) => ({
    title: titles[titleIdx],
    date: dates[dateIdx],
    platform: platforms[platformIdx],
    minutes,
    rank,
  }))
}

async function loadChunk(key: string, version: string, signal: AbortSignal): Promise<SearchEntry[]> {
  const cached = dataCache.get(key)
  if (cached) return cached

  const storageKey = version ? `${version}:${key}` : key
  let raw = await idbGet(storageKey)
  if (!raw) {
    const url = import.meta.env.BASE_URL + 'data/search/' + key + '.json'
    const resp = await fetch(url, { signal })
    if (!resp.ok) throw new Error('chunk not found: ' + key)
    raw = (await resp.json()) as RawChunk
    idbPut(storageKey, raw)
  }
  const entries = decodeChunk(raw)
  dataCache.set(key, entries)
  return entries
}

function getFuse(key: string, entries: SearchEntry[], fuzzy: boolean): Fuse<SearchEntry> {
  const cacheKey = key + '|' + (fuzzy ? 'fuzzy' : 'exact')
  const cached = fuseCache.get(cacheKey)
  if (cached) return cached
  const fuse = new Fuse(entries, {
    keys: ['title'],
    threshold: fuzzy ? 0.4 : 0.0,
    distance: 100,
    minMatchCharLength: 2,
  })
  fuseCache.set(cacheKey, fuse)
  return fuse
}

/** 结果去重：同一平台下相同标题只保留离现在最近的一条（日期/时间最新）。 */
function dedupeLatest(entries: SearchEntry[]): SearchEntry[] {
  const seen = new Set<string>()
  const unique: SearchEntry[] = []
  for (const entry of entries) {
    const key = entry.platform + '\u0000' + entry.title
    if (seen.has(key)) continue
    seen.add(key)
    unique.push(entry)
  }
  return unique
}

function sortedResults(hits: SearchHit[]): SearchEntry[] {
  const sorted = hits.sort(
    (a, b) =>
      b.entry.date.localeCompare(a.entry.date) ||
      b.entry.minutes - a.entry.minutes ||
      a.score - b.score ||
      a.entry.rank - b.entry.rank,
  )
  return dedupeLatest(sorted.map((hit) => hit.entry)).slice(0, 200)
}

// --- 搜索主流程：并发 + 取消 + 渐进结果 ---

async function runSearch(request: SearchRequest, signal: AbortSignal): Promise<void> {
  const { id, query, fuzzy, chunkKeys, version } = request
  const total = chunkKeys.length
  let loaded = 0
  const hits: SearchHit[] = []
  const queue = [...chunkKeys]

  await ensureVersion(version)

  const workerLoop = async (): Promise<void> => {
    while (queue.length > 0) {
      if (id !== latestId || signal.aborted) return
      const key = queue.shift() as string
      let entries: SearchEntry[]
      try {
        entries = await loadChunk(key, version, signal)
      } catch {
        if (id !== latestId || signal.aborted) return
        loaded += 1
        continue
      }
      if (id !== latestId || signal.aborted) return

      if (fuzzy) {
        const fuse = getFuse(key, entries, fuzzy)
        for (const hit of fuse.search(query, { limit: 50 })) {
          hits.push({ entry: hit.item, score: hit.score ?? 0 })
        }
      } else {
        const needle = query.toLowerCase()
        for (const entry of entries) {
          if (entry.title.toLowerCase().includes(needle)) {
            hits.push({ entry, score: 0 })
          }
        }
      }

      loaded += 1
      ctx.postMessage({
        id,
        partial: true,
        results: sortedResults([...hits]),
        loaded,
        total,
      })
    }
  }

  const lanes = Math.max(1, Math.min(CONCURRENCY, total))
  await Promise.all(Array.from({ length: lanes }, () => workerLoop()))

  if (id !== latestId || signal.aborted) return
  ctx.postMessage({ id, done: true, results: sortedResults(hits), loaded, total })
}

ctx.onmessage = (event: MessageEvent<SearchRequest>) => {
  const request = event.data
  latestId = request.id
  controller?.abort()
  if (request.cancel) return
  controller = new AbortController()
  void runSearch(request, controller.signal)
}