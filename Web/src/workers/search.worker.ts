import Fuse from 'fuse.js'
import type { SearchEntry } from '../types'

interface SearchRequest {
  id: number
  query: string
  fuzzy: boolean
  chunkKeys: string[]
}

interface SearchHit {
  entry: SearchEntry
  score: number
}

const fuseCache = new Map<string, Fuse<SearchEntry>>()
const dataCache = new Map<string, SearchEntry[]>()

// worker 里没有 window 的类型，这里用最小结构避免 DOM/webworker lib 冲突
const ctx = self as unknown as {
  onmessage: ((event: MessageEvent<SearchRequest>) => void) | null
  postMessage: (message: unknown) => void
}

async function loadChunk(key: string): Promise<SearchEntry[]> {
  const cached = dataCache.get(key)
  if (cached) return cached
  const url = import.meta.env.BASE_URL + 'data/search/' + key + '.json'
  const resp = await fetch(url)
  if (!resp.ok) throw new Error('chunk not found: ' + key)
  const data = (await resp.json()) as SearchEntry[]
  dataCache.set(key, data)
  return data
}

async function getFuse(key: string, fuzzy: boolean): Promise<Fuse<SearchEntry>> {
  const cacheKey = key + '|' + (fuzzy ? 'fuzzy' : 'exact')
  const cached = fuseCache.get(cacheKey)
  if (cached) return cached
  const fuse = new Fuse(await loadChunk(key), {
    keys: ['title'],
    threshold: fuzzy ? 0.4 : 0.0,
    distance: 100,
    minMatchCharLength: 2,
  })
  fuseCache.set(cacheKey, fuse)
  return fuse
}

ctx.onmessage = async (event: MessageEvent<SearchRequest>) => {
  const { id, query, fuzzy, chunkKeys } = event.data
  const hits: SearchHit[] = []

  for (const key of chunkKeys) {
    try {
      const fuse = await getFuse(key, fuzzy)
      for (const hit of fuse.search(query, { limit: 50 })) {
        hits.push({ entry: hit.item, score: hit.score ?? 0 })
      }
    } catch {
      // 缺 chunk（例如该平台在更早日期没有数据）直接跳过
    }
  }

  hits.sort(
    (a, b) =>
      b.entry.date.localeCompare(a.entry.date) ||
      a.score - b.score ||
      a.entry.rank - b.entry.rank,
  )
  ctx.postMessage({ id, results: hits.slice(0, 200).map((h) => h.entry) })
}
