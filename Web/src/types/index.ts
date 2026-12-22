// === Index & Meta ===

export interface IndexData {
  days: Record<string, DayIndex>
  meta: MetaInfo
}

export type DayIndex = Record<string, number[]>

export interface MetaInfo {
  dateRange: [string, string]
  totalDays: number
  platforms: string[]
  totalSnapshots?: number
  totalItems?: number
}

// === Per-day snapshots ===

export interface DayData {
  date: string
  platform: Platform
  snapshots: Snapshot[]
}

export interface Snapshot {
  minutes: number
  captureTime: string
  items: NewsItem[]
}

export type Platform = string

// === Unified News Items (discriminated union) ===

export interface BaiduNewsItem {
  platform: 'baidu'
  version: 'v1' | 'v2'
  rank: number
  title: string
  url: string
  // v1 fields
  desc?: string
  heatScore?: number
  image?: string
  // v2 fields
  tag?: string
  isTop?: boolean
  heatType?: string
}

export interface WeiboNewsItem {
  platform: 'weibo'
  version: 'v1'
  rank: number
  title: string
  url: string
  hotness: number
}

export interface BilibiliNewsItem {
  platform: 'bilibili'
  version: 'v1'
  rank: number
  title: string
  url: string
  videoId: string
  nickname: string
  category: string
  image: string
  publishTime: string
  views: number
  danmaku: number
  likes: number
  coins: number
  favorites: number
  shares: number
  comments: number
}

export interface GenericNewsItem {
  platform: string
  rank: number
  title: string
  url: string
  heat?: number
  [key: string]: unknown
}

export type NewsItem = BaiduNewsItem | WeiboNewsItem | BilibiliNewsItem | GenericNewsItem

// === Overview summary (day/{date}-summary.json) ===

export interface SummaryTopItem {
  rank: number
  title: string
  url: string
  heat?: number
  /** 行情/指标卡：格式化后的数值、涨跌幅、时间、单位 */
  value?: string
  change?: string
  unit?: string
  time?: string
  organ?: string
  docNo?: string
  league?: string
  home?: string
  away?: string
  homeScore?: number | null
  awayScore?: number | null
  status?: string
  cve?: string
  vendor?: string
  product?: string
  dateAdded?: string
  dueDate?: string
  ransomware?: string
  severity?: string
  cvss?: string
  // 按源不同的可选字段（B 站封面、GitHub 描述、HN 评论数等）
  image?: string
  nickname?: string
  views?: number
  comments?: number
  answers?: number
  followers?: number
  description?: string
  language?: string
  tags?: string[]
  artist?: string
  traffic?: string
  price?: number | null
  author?: string
  praise?: number
  source?: string
  abstract?: string
  likes?: number
  node?: string
  artists?: string
  album?: string
  rating?: string
  hint?: string
  replies?: number
  interactions?: string
  brief?: string
  singer?: string
  hotRank?: number
  code?: string
  authors?: string
  journal?: string
  date?: string
  category?: string
}

export interface PlatformSummary {
  snapshots: number
  count: number
  minutes: number | null
  top: SummaryTopItem[]
}

export interface DaySummary {
  date: string
  platforms: Record<string, PlatformSummary>
}

// === Search ===

export interface SearchEntry {
  title: string
  date: string
  minutes: number
  platform: Platform
  rank: number
}

// === Theme ===

export type ThemeMode = 'light' | 'dark'