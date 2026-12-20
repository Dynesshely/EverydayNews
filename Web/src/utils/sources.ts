// 数据源注册表的前端副本。与仓库根 sources.json 保持一致（id / label / color / heatLabel）。
// 新增数据源时两边都要改。

export interface SourceMeta {
  id: string
  label: string
  group: 'cn' | 'intl'
  color: string
  heatLabel: string
}

export const SOURCES: SourceMeta[] = [
  { id: "baidu", label: "百度热搜", group: "cn", color: "#ef4444", heatLabel: "热度" },
  { id: "weibo", label: "微博热搜", group: "cn", color: "#f97316", heatLabel: "热度" },
  { id: "bilibili", label: "B站热门", group: "cn", color: "#3b82f6", heatLabel: "播放" },
  { id: "zhihu", label: "知乎热榜", group: "cn", color: "#0066ff", heatLabel: "热度" },
  { id: "toutiao", label: "今日头条热榜", group: "cn", color: "#f43f5e", heatLabel: "热度" },
  { id: "bilibili-hotword", label: "B站热搜词", group: "cn", color: "#22d3ee", heatLabel: "热度" },
  { id: "36kr", label: "36Kr 热榜", group: "cn", color: "#0d9488", heatLabel: "阅读" },
  { id: "hackernews", label: "Hacker News", group: "intl", color: "#ff6600", heatLabel: "score" },
  { id: "google-trends", label: "Google Trends", group: "intl", color: "#4285f4", heatLabel: "搜索量" },
  { id: "wikipedia", label: "Wikipedia 热门", group: "intl", color: "#64748b", heatLabel: "浏览" },
  { id: "github-trending", label: "GitHub Trending", group: "intl", color: "#111827", heatLabel: "今日 Star" },
  { id: "bluesky", label: "Bluesky 趋势", group: "intl", color: "#0284c7", heatLabel: "" },
  { id: "mastodon", label: "Mastodon 趋势", group: "intl", color: "#6364ff", heatLabel: "uses" },
  { id: "lobsters", label: "Lobsters", group: "intl", color: "#dc2626", heatLabel: "score" },
  { id: "stackoverflow", label: "Stack Overflow 热门", group: "intl", color: "#f48024", heatLabel: "score" },
  { id: "devto", label: "DEV Community", group: "intl", color: "#0a0a0a", heatLabel: "reactions" },
  { id: "huggingface", label: "HF Daily Papers", group: "intl", color: "#f59e0b", heatLabel: "upvotes" },
  { id: "apple-charts", label: "Apple 榜单", group: "intl", color: "#a1a1aa", heatLabel: "" },
  { id: "steam", label: "Steam 热销", group: "intl", color: "#1b2838", heatLabel: "" },
  { id: "netflix", label: "Netflix Top 10", group: "intl", color: "#e50914", heatLabel: "播放小时" },
  { id: "yahoo-japan", label: "Yahoo! Japan 话题", group: "intl", color: "#ff0033", heatLabel: "" },
  { id: "google-news", label: "Google News", group: "intl", color: "#34a853", heatLabel: "" },
  { id: "ptt", label: "PTT 热门看板", group: "intl", color: "#1e3a8a", heatLabel: "" },
  { id: "yahoo-taiwan", label: "Yahoo 奇摩新闻", group: "intl", color: "#7c3aed", heatLabel: "" },
]

const SOURCE_MAP = new Map(SOURCES.map(s => [s.id, s]))

export function sourceMeta(id: string): SourceMeta | undefined {
  return SOURCE_MAP.get(id)
}

export function sourceLabel(id: string): string {
  return SOURCE_MAP.get(id)?.label ?? id
}

export function sourceColor(id: string): string {
  return SOURCE_MAP.get(id)?.color ?? '#6b7280'
}

export function sourceHeatLabel(id: string): string {
  return SOURCE_MAP.get(id)?.heatLabel ?? ''
}

export function allPlatformIds(): string[] {
  return SOURCES.map(s => s.id)
}

/** 平台图标（Web/public/icons/<id>.png，由构建时随 public 一起发布） */
export function sourceIcon(id: string): string {
  return `${import.meta.env.BASE_URL}icons/${id}.png`
}

/** 搜索索引分块：百度/微博按年，其它（含 bilibili 与新源）按月。与 build-index.py 对齐。 */
export function searchChunkKey(platform: string, date: string): string {
  if (platform === 'baidu' || platform === 'weibo') return `${platform}/${date.slice(0, 4)}`
  return `${platform}/${date.slice(0, 6)}`
}