// 数据源注册表的前端副本。与仓库根 sources.json 保持一致（id / label / color / heatLabel）。
// 新增数据源时两边都要改。

export interface SourceMeta {
  id: string
  label: string
  group: 'cn' | 'intl' | 'media' | 'finance' | 'policy' | 'sports' | 'weather' | 'security' | 'academic'
  kind?: 'quote' | 'policy' | 'score' | 'event' | 'vuln'
  color: string
  heatLabel: string
  lang?: string
}

export const SOURCES: SourceMeta[] = [
  { id: "baidu", label: "百度热搜", group: "cn", color: "#ef4444", heatLabel: "热度", lang: "zh" },
  { id: "weibo", label: "微博热搜", group: "cn", color: "#f97316", heatLabel: "热度", lang: "zh" },
  { id: "bilibili", label: "B站热门", group: "cn", color: "#3b82f6", heatLabel: "播放", lang: "zh" },
  { id: "zhihu", label: "知乎热榜", group: "cn", color: "#0066ff", heatLabel: "热度", lang: "zh" },
  { id: "toutiao", label: "今日头条热榜", group: "cn", color: "#f43f5e", heatLabel: "热度", lang: "zh" },
  { id: "bilibili-hotword", label: "B站热搜词", group: "cn", color: "#22d3ee", heatLabel: "热度", lang: "zh" },
  { id: "36kr", label: "36Kr 热榜", group: "cn", color: "#0d9488", heatLabel: "阅读", lang: "zh" },
  { id: "tencent-news", label: "腾讯新闻热榜", group: "cn", color: "#0052d9", heatLabel: "", lang: "zh" },
  { id: "netease-news", label: "网易新闻热榜", group: "cn", color: "#d33a31", heatLabel: "", lang: "zh" },
  { id: "tieba", label: "贴吧热议", group: "cn", color: "#3385ff", heatLabel: "讨论", lang: "zh" },
  { id: "juejin", label: "掘金热榜", group: "cn", color: "#1e80ff", heatLabel: "浏览", lang: "zh" },
  { id: "v2ex", label: "V2EX 热帖", group: "cn", color: "#778087", heatLabel: "回复", lang: "zh" },
  { id: "eastmoney", label: "东方财富人气榜", group: "cn", color: "#e60012", heatLabel: "", lang: "zh" },
  { id: "netease-music", label: "网易云音乐飙升榜", group: "cn", color: "#c20c0c", heatLabel: "热度", lang: "zh" },
  { id: "bilibili-ranking", label: "B站全站排行榜", group: "cn", color: "#fb7299", heatLabel: "播放", lang: "zh" },
  { id: "douban-movie", label: "豆瓣热门电影", group: "cn", color: "#00b51d", heatLabel: "评分", lang: "zh" },
  { id: "zhihu-daily", label: "知乎日报", group: "cn", color: "#056de8", heatLabel: "", lang: "zh" },
  { id: "qq-music", label: "QQ音乐热歌榜", group: "cn", color: "#31c27c", heatLabel: "", lang: "zh" },
  { id: "hupu", label: "虎扑热帖", group: "cn", color: "#c60100", heatLabel: "亮", lang: "zh" },
  { id: "smzdm", label: "什么值得买", group: "cn", color: "#f24848", heatLabel: "", lang: "zh" },
  { id: "ithome", label: "IT之家", group: "cn", color: "#ff6600", heatLabel: "", lang: "zh" },
  { id: "thepaper", label: "澎湃新闻", group: "cn", color: "#1e4b8c", heatLabel: "点赞", lang: "zh" },
  { id: "cls", label: "财联社", group: "cn", color: "#d22c2c", heatLabel: "阅读", lang: "zh" },
  { id: "hackernews", label: "Hacker News", group: "intl", color: "#ff6600", heatLabel: "score", lang: "en" },
  { id: "google-trends", label: "Google Trends", group: "intl", color: "#4285f4", heatLabel: "搜索量", lang: "en" },
  { id: "wikipedia", label: "Wikipedia 热门", group: "intl", color: "#64748b", heatLabel: "浏览", lang: "en" },
  { id: "github-trending", label: "GitHub Trending", group: "intl", color: "#111827", heatLabel: "今日 Star", lang: "en" },
  { id: "bluesky", label: "Bluesky 趋势", group: "intl", color: "#0284c7", heatLabel: "", lang: "en" },
  { id: "mastodon", label: "Mastodon 趋势", group: "intl", color: "#6364ff", heatLabel: "uses", lang: "en" },
  { id: "lobsters", label: "Lobsters", group: "intl", color: "#dc2626", heatLabel: "score", lang: "en" },
  { id: "stackoverflow", label: "Stack Overflow 热门", group: "intl", color: "#f48024", heatLabel: "score", lang: "en" },
  { id: "devto", label: "DEV Community", group: "intl", color: "#0a0a0a", heatLabel: "reactions", lang: "en" },
  { id: "huggingface", label: "HF Daily Papers", group: "intl", color: "#f59e0b", heatLabel: "upvotes", lang: "en" },
  { id: "apple-charts", label: "Apple 榜单", group: "intl", color: "#a1a1aa", heatLabel: "", lang: "en" },
  { id: "steam", label: "Steam 热销", group: "intl", color: "#1b2838", heatLabel: "", lang: "en" },
  { id: "netflix", label: "Netflix Top 10", group: "intl", color: "#e50914", heatLabel: "播放小时", lang: "en" },
  { id: "yahoo-japan", label: "Yahoo! Japan 话题", group: "intl", color: "#ff0033", heatLabel: "", lang: "ja" },
  { id: "google-news", label: "Google News", group: "intl", color: "#34a853", heatLabel: "", lang: "en" },
  { id: "ptt", label: "PTT 热门看板", group: "intl", color: "#1e3a8a", heatLabel: "", lang: "zh" },
  { id: "yahoo-taiwan", label: "Yahoo 奇摩新闻", group: "intl", color: "#7c3aed", heatLabel: "", lang: "zh" },
  { id: "arxiv", label: "arXiv 最新", group: "academic", color: "#b31b1b", heatLabel: "", lang: "en" },
  { id: "biorxiv", label: "bioRxiv 最新", group: "academic", color: "#4c8c4a", heatLabel: "", lang: "en" },
  { id: "medrxiv", label: "medRxiv 最新", group: "academic", color: "#9b3a62", heatLabel: "", lang: "en" },
  { id: "nature", label: "Nature 最新", group: "academic", color: "#c40000", heatLabel: "", lang: "en" },
  { id: "science", label: "Science 最新", group: "academic", color: "#1b5aad", heatLabel: "", lang: "en" },
  { id: "pnas", label: "PNAS 最新", group: "academic", color: "#e0731b", heatLabel: "", lang: "en" },
  { id: "nature-comms", label: "Nature Communications", group: "academic", color: "#0284c7", heatLabel: "", lang: "en" },
  { id: "elife", label: "eLife 最新", group: "academic", color: "#1d7a4a", heatLabel: "", lang: "en" },
  { id: "pubmed-trending", label: "PubMed Trending", group: "academic", color: "#2c5f8a", heatLabel: "", lang: "en" },
  { id: "openalex", label: "OpenAlex 高被引", group: "academic", color: "#3b82f6", heatLabel: "被引", lang: "en" },
  { id: "crossref", label: "Crossref 最新", group: "academic", color: "#1f6feb", heatLabel: "", lang: "en" },
  { id: "chinaxiv", label: "ChinaXiv 最新", group: "academic", color: "#d74e21", heatLabel: "", lang: "zh" },
  { id: "ncpssd", label: "NCPSSD 最新文献", group: "academic", color: "#6d28d9", heatLabel: "", lang: "zh" },
  { id: "chinanews", label: "中国新闻网", group: "media", color: "#c62828", heatLabel: "", lang: "zh" },
  { id: "nyt", label: "纽约时报（美）", group: "media", color: "#111111", heatLabel: "", lang: "en" },
  { id: "npr", label: "NPR（美）", group: "media", color: "#2c8cc9", heatLabel: "", lang: "en" },
  { id: "bbc", label: "BBC（英）", group: "media", color: "#bb1919", heatLabel: "", lang: "en" },
  { id: "guardian", label: "卫报（英）", group: "media", color: "#052962", heatLabel: "", lang: "en" },
  { id: "lemonde", label: "世界报（法）", group: "media", color: "#1a1a1a", heatLabel: "", lang: "fr" },
  { id: "france24", label: "France 24（法）", group: "media", color: "#0055a4", heatLabel: "", lang: "en" },
  { id: "dw", label: "DW（德）", group: "media", color: "#0b5cad", heatLabel: "", lang: "en" },
  { id: "spiegel", label: "明镜（德）", group: "media", color: "#e64415", heatLabel: "", lang: "de" },
  { id: "elpais", label: "国家报（西）", group: "media", color: "#c8102e", heatLabel: "", lang: "es" },
  { id: "asahi", label: "朝日新闻（日）", group: "media", color: "#003399", heatLabel: "", lang: "ja" },
  { id: "thehindu", label: "The Hindu（印）", group: "media", color: "#005c8a", heatLabel: "", lang: "en" },
  { id: "koreaherald", label: "Korea Herald（韩）", group: "media", color: "#004098", heatLabel: "", lang: "en" },
  { id: "aljazeera", label: "Al Jazeera（卡塔尔）", group: "media", color: "#fa9000", heatLabel: "", lang: "en" },
  { id: "cnbc", label: "CNBC Markets（美）", group: "finance", color: "#005594", heatLabel: "", lang: "en" },
  { id: "wsj", label: "WSJ Markets（美）", group: "finance", color: "#0274b6", heatLabel: "", lang: "en" },
  { id: "marketwatch", label: "MarketWatch（美）", group: "finance", color: "#2f6f4e", heatLabel: "", lang: "en" },
  { id: "ft", label: "FT（英）", group: "finance", color: "#990f3d", heatLabel: "", lang: "en" },
  { id: "sina-finance", label: "新浪财经（中）", group: "finance", color: "#e60012", heatLabel: "", lang: "zh" },
  { id: "wallstreetcn", label: "华尔街见闻（中）", group: "finance", color: "#cc0000", heatLabel: "", lang: "zh" },
  { id: "ecb", label: "ECB 新闻稿（欧）", group: "finance", color: "#003399", heatLabel: "", lang: "en" },
  { id: "sina-quotes", label: "市场行情（新浪）", group: "finance", color: "#e60012", heatLabel: "", kind: "quote", lang: "zh" },
  { id: "treasury", label: "美债收益率（美）", group: "finance", color: "#2e5aac", heatLabel: "", kind: "quote", lang: "en" },
  { id: "worldbank", label: "World Bank 数据", group: "finance", color: "#0071bc", heatLabel: "", kind: "quote", lang: "en" },
  { id: "coingecko", label: "CoinGecko 行情", group: "finance", color: "#8dc63f", heatLabel: "", kind: "quote", lang: "en" },
  { id: "gov-policy", label: "国务院政策（中）", group: "policy", color: "#c62828", heatLabel: "", kind: "policy", lang: "zh" },
  { id: "bbc-sport", label: "BBC Sport（英）", group: "sports", color: "#bb1919", heatLabel: "", lang: "en" },
  { id: "guardian-sport", label: "卫报体育（英）", group: "sports", color: "#052962", heatLabel: "", lang: "en" },
  { id: "sports-scores", label: "赛果速览", group: "sports", color: "#0f766e", heatLabel: "", kind: "score", lang: "en" },
  { id: "nmc-alarm", label: "气象预警（中）", group: "weather", color: "#0284c7", heatLabel: "", kind: "event", lang: "zh" },
  { id: "thehackernews", label: "The Hacker News（英）", group: "security", color: "#e11d48", heatLabel: "", lang: "en" },
  { id: "bleepingcomputer", label: "BleepingComputer（英）", group: "security", color: "#2563eb", heatLabel: "", lang: "en" },
  { id: "krebs", label: "Krebs on Security（英）", group: "security", color: "#0f766e", heatLabel: "", lang: "en" },
  { id: "securityweek", label: "SecurityWeek（英）", group: "security", color: "#b91c1c", heatLabel: "", lang: "en" },
  { id: "4hou", label: "嘶吼（中）", group: "security", color: "#f97316", heatLabel: "", lang: "zh" },
  { id: "seebug-paper", label: "Seebug Paper（中）", group: "security", color: "#6d28d9", heatLabel: "", lang: "zh" },
  { id: "cisa-advisories", label: "CISA 安全公告（美）", group: "security", color: "#1e3a8a", heatLabel: "", lang: "en" },
  { id: "cisa-kev", label: "CISA 已知被利用漏洞（美）", group: "security", color: "#1e3a8a", heatLabel: "", kind: "vuln", lang: "en" },
  { id: "cisa-ics", label: "CISA 工控安全公告（美）", group: "security", color: "#1e3a8a", heatLabel: "", lang: "en" },
  { id: "zdi", label: "ZDI 0day 公告（美）", group: "security", color: "#7c3aed", heatLabel: "", lang: "en" },
  { id: "nvd", label: "NVD 严重漏洞（美）", group: "security", color: "#334155", heatLabel: "", kind: "vuln", lang: "en" },
  { id: "github-advisories", label: "GitHub 安全公告（美）", group: "security", color: "#24292f", heatLabel: "", kind: "vuln", lang: "en" },
  { id: "project-zero", label: "Project Zero（美）", group: "security", color: "#1a73e8", heatLabel: "", lang: "en" },
  { id: "sans-isc", label: "SANS ISC（美）", group: "security", color: "#0d9488", heatLabel: "", lang: "en" },
  { id: "talos", label: "Talos（美）", group: "security", color: "#0ea5e9", heatLabel: "", lang: "en" },
  { id: "unit42", label: "Unit 42（美）", group: "security", color: "#ea580c", heatLabel: "", lang: "en" },
  { id: "msrc", label: "MSRC 安全更新（美）", group: "security", color: "#0078d4", heatLabel: "", lang: "en" },
  { id: "chrome-releases", label: "Chrome Releases（美）", group: "security", color: "#1a73e8", heatLabel: "", lang: "en" },
  { id: "google-security", label: "Google 安全博客（美）", group: "security", color: "#1a73e8", heatLabel: "", lang: "en" },
  { id: "github-security", label: "GitHub 安全博客（美）", group: "security", color: "#24292f", heatLabel: "", lang: "en" },
  { id: "exploit-db", label: "Exploit-DB（美）", group: "security", color: "#111827", heatLabel: "", lang: "en" },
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

/** 按 public 相对路径取图标（用于深浅两套图标） */
export function sourceIconPath(relative: string): string {
  return `${import.meta.env.BASE_URL}${relative}`
}

/** 单色遮罩图标（Web/public/icons/mask/<id>.png） */
export function sourceIconMask(id: string): string {
  return `${import.meta.env.BASE_URL}icons/mask/${id}.png`
}

/** 搜索索引分块：百度/微博按年，其它（含 bilibili 与新源）按月。与 build-index.py 对齐。 */
export function searchChunkKey(platform: string, date: string): string {
  if (platform === 'baidu' || platform === 'weibo') return `${platform}/${date.slice(0, 4)}`
  return `${platform}/${date.slice(0, 6)}`
}