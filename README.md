<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="EverydayNews — 104 个平台热搜的自动采集、归档与可视化" src="assets/banner-light.svg" width="100%">
</picture>

<p align="center">
  <br/>
  <a href="https://github.com/Dynesshely/EverydayNews/actions/workflows/build-web.yml"><img src="https://github.com/Dynesshely/EverydayNews/actions/workflows/build-web.yml/badge.svg?branch=main" alt="build-web"></a>
  <a href="https://dynesshely.github.io/EverydayNews/"><img src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E6%B5%8F%E8%A7%88-GitHub%20Pages-2563eb?logo=github" alt="在线浏览"></a>
  <a href="https://github.com/Dynesshely/EverydayNews/stargazers"><img src="https://img.shields.io/github/stars/Dynesshely/EverydayNews?logo=github&color=e0b341" alt="stars"></a>
  <a href="https://github.com/Dynesshely/EverydayNews/network/members"><img src="https://img.shields.io/github/forks/Dynesshely/EverydayNews?logo=github" alt="forks"></a>
  <a href="https://github.com/Dynesshely/EverydayNews/commits/main"><img src="https://img.shields.io/github/last-commit/Dynesshely/EverydayNews?logo=git" alt="last commit"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/Dynesshely/EverydayNews" alt="license"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Vue-3-42b883?logo=vuedotjs&logoColor=white" alt="Vue 3">
  <img src="https://img.shields.io/badge/Vite-8-646cff?logo=vite&logoColor=white" alt="Vite">
  <img src="https://img.shields.io/badge/Tailwind_CSS-4-38bdf8?logo=tailwindcss&logoColor=white" alt="Tailwind CSS">
  <img src="https://img.shields.io/badge/Naive_UI-2-5e7ce0" alt="Naive UI">
  <img src="https://img.shields.io/badge/Python-3.10+-3776ab?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/GitHub_Actions-2088ff?logo=githubactions&logoColor=white" alt="GitHub Actions">
</p>

## 概览

**EverydayNews** 是一个面向中文互联网热搜榜的自动化归档项目：约每 8 小时抓取一次，覆盖 **国内 / 国际 / 媒体 / 财经 / 政策 / 体育 / 天气 / 网络安全 / 学术** 九组共 **104 个来源**（百度、微博、中国新闻网、BBC、纽约时报、CNBC、新浪财经、国务院政策、BBC Sport、气象预警、Hacker News、arXiv 等），把每次快照以 CSV 落进 Git 仓库，再由前端构建脚本转成 JSON，最终以 SPA 的形式提供浏览、检索、趋势回看与分享海报。

它想解决的问题很简单——热搜是**易逝**的。榜单刷新之后，当天上过什么、排到第几、热度多少，就没有地方能完整查到了。这里把「每小时都在变」的东西固化成可按天翻阅的档案。

| 项目 | 数据 |
| --- | --- |
| 采集频率 | 约每 8 小时一次（每 2 小时检查一次，错过的档会自动补抓） |
| 覆盖日期 | 2023-10-16 起，已归档 **1165 天** |
| 条目总量 | **898,620 条**（国内 23 / 国际 17 / 媒体 14 / 财经 11 / 政策 1 / 体育 3 / 天气 1 / 网络安全 21 / 学术 13 个来源） |
| 数据格式 | 原始归档 CSV，前端数据 JSON |

**主要功能**

- **首页概览**：最新日期的全部平台速览卡（每源 Top 5 / 封面网格），按国内 / 国际 / 媒体 / 财经 / 政策 / 体育 / 天气 / 网络安全 / 学术分组
- **日期浏览**：按天翻看历史快照，仅开放有数据的日期
- **媒体速览**：新增「媒体」分组，按国家/媒体展示当天要闻（官方 RSS，每天 1 次）
- **财经速览**：新增「财经」分组，资讯 + 行情/指标两种卡片（指数、汇率、商品、美债、加密、宏观）
- **政策 / 体育 / 天气**：政策卡片（发文机关/文号/日期）、赛果卡片（联赛/比分/时间）、预警事件卡片
- **网络安全**：21 个安全源；CISA KEV 使用 `vuln` 卡片（CVE 编号、厂商/产品、加入日期、勒索利用标记）
- **AI 翻译**：用自己的 OpenAI 兼容接口翻译卡片标题；左下角「译」FAB 打开面板：配置 API / 目标语言 / 开始翻译（支持暂停/继续）；每个源在 `sources.json` 里有主语言 `lang`，只翻译主语言与目标语言不同的卡片；Base URL / Key / 模型保存在本机 localStorage（**明文**，设置弹窗内已提示风险），译文按标题缓存，重复访问不会重复调用
- **平台筛选**：全部 / 国内 / 国际 / 媒体 / 财经 / 政策 / 体育 / 天气 / 网络安全 / 学术 + 单平台视图，单平台展示全量条目
- **全文检索**：客户端分块索引，精确匹配走子串扫描、模糊匹配走 Fuse.js；分块并发加载、可取消、结果渐进出现，并按平台 + 标题去重
- **趋势回看**：点任意标题查看该话题在历史快照中的排名变化（ECharts）
- **分享海报**：右下角 FAB / 卡片分享按钮，生成带二维码的整页或单平台海报（PNG）
- **亮 / 暗主题**：跟随系统或手动切换，图表、图标与海报配色同步

> 在线地址：<https://dynesshely.github.io/EverydayNews/>

## 部署

站点通过 **GitHub Pages** 托管，全部构建流程跑在 GitHub Actions 上，仓库本身不存构建产物。

```mermaid
flowchart LR
  cron["GitHub Actions<br/>每 2 小时检查一次"] --> gate{"距上次快照 ≥ 7h？"}
  gate -->|"否"| skip["跳过，不占 runner"]
  gate -->|"是"| fetchers["Fetchers<br/>国内 / 国际 / 媒体 / 财经 / 政策 / 体育 / 天气 / 网络安全 / 学术"]
  fetchers --> archive["News/CN · INTL<br/>CSV + 归档"]
  archive --> build["build-index.py<br/>CSV → JSON"]
  build --> spa["Vue 3 SPA"]
  spa --> pages["GitHub Pages"]
```

| 工作流 | 触发方式 | 职责 |
| --- | --- | --- |
| [`launcher-cn.yml`](.github/workflows/launcher-cn.yml) | 定时（`17 */2 * * *` UTC，每 2 小时）+ 手动 | 先用 due job 判断距上次快照是否已满 7 小时，到期才调用抓取工作流，最后合并成一次提交 |
| [`fetcher-*.yml`](.github/workflows) | 由 launcher 调用 / 手动 | 单平台抓取；只读仓库，产物以 artifact 交给 merge job |
| [`fetcher-more.yml`](.github/workflows/fetcher-more.yml) | 由 launcher 调用 / 手动 | 国内扩展源 + 国际 17 源 + 媒体 14 源 + 财经 11 源 + 政策/体育/天气 5 源 + 学术 13 源（`Fetchers/fetch_more_sources.py`） |
| [`build-web.yml`](.github/workflows/build-web.yml) | push `main` / 数据提交后由 launcher 触发 / 手动 | 生成 JSON、校验、构建 SPA、发布到 Pages |
| [`ci.yml`](.github/workflows/ci.yml) | PR / push `main`（按 paths 过滤）/ 手动 | pytest、ruff、`actionlint`、前端构建（含 vue-tsc） |

一次完整发布包含四步：

1. **判定**：`launcher-cn` 每 2 小时被唤起一次，`due` job 读取 `data-status.json`，距上次快照不足 7 小时就直接跳过（下游 job 不启动）；
2. **抓取**：到期时三个 fetcher 并行抓取，产物上传为 artifact，不再写 Git 分支，也不需要写权限；
3. **合并**：merge job 把 artifact 展开到 `News/CN`，跑一遍数据校验后**一次性提交**，并更新 `data-status.json`；
4. **构建**：提交后由 launcher 触发 `build-web`，生成 JSON、再校验一次，`pnpm build` 产出静态站点并部署到 Pages。

> GitHub 的 `schedule` 是 best-effort（会延迟、偶尔丢档），所以「抓不抓」不取决于某个固定时刻是否成功，而取决于 due 判定：丢掉一个触发点，下一个 2 小时会补上。

站点使用 `/EverydayNews/` 作为 base path（见 `Web/vite.config.ts`），本地开发与线上路径一致。

## 开发

**前置依赖**

| 依赖 | 版本 | 说明 |
| --- | --- | --- |
| Node.js | ≥ 22 | 前端构建 |
| pnpm | ≥ 9 | 包管理器（CI 用 pnpm） |
| Python | ≥ 3.10（CI 使用 3.12） | 数据预处理；抓取依赖见 `Fetchers/CN/requirements*.txt` |

```bash
cd Web

# 1) 安装依赖
pnpm install

# 2) CSV → JSON（数据量大，首次约需 1~3 分钟）
python scripts/build-index.py

# 3) 启动开发服务器（http://localhost:52611/EverydayNews/）
pnpm dev

# 4) 生产构建（含 vue-tsc 类型检查）
pnpm build
```

测试与 lint（可选，CI 会跑同样的命令）：

```bash
pip install pytest ruff
python -m pytest tests -q
ruff check .
```

**注意事项**

- `Web/public/data/` 是 `build-index.py` 的产物，**不入库**（见 `.gitignore`），拉仓库后必须先跑一次生成脚本，否则页面无数据。
- 开发服务器固定端口 `52611`，监听 `0.0.0.0`：本机用 `http://localhost:52611/EverydayNews/`，局域网用 `http://<本机 IP>:52611/EverydayNews/`。
- 抓取脚本位于 `Fetchers/CN/`，需要访问百度 / 微博 / B 站线上接口；微博走 Selenium，需要本机有 Chrome 与对应 chromedriver。
- 单个抓取脚本都可以独立运行，产物直接落到 `News/CN/<年>/<月日>/`，例如：

```bash
cd Fetchers/CN
python fetcher-baidu-hot-search-v2.py
```

## 架构

### 数据管线

```
采集 ──► 归档 ──► 归一化 ──► 前端
CSV      Git        JSON        SPA
```

**1. 采集（`Fetchers/CN/`）**

| 平台 | 脚本 | 来源 | 方式 | 单次条数 |
| --- | --- | --- | --- | --- |
| 百度热搜 | `fetcher-baidu-hot-search-v2.py` | `top.baidu.com` API | HTTP GET + JSON 解析 | ~50 |
| 微博热搜 | `fetcher-weibo-hot-search.py` | `s.weibo.com/top/summary` | Selenium + BeautifulSoup | ~50 |
| B 站热门 | `fetcher-bilibili-hot-videos.py` | `api.bilibili.com` 热门接口 | HTTP GET 分页（×10 页） | 200 |
| 扩展源（国内 20 / 国际 17 / 媒体 14 / 财经 11 / 政策 1 / 体育 3 / 天气 1 / 学术 13） | `fetch_more_sources.py` | 见根目录 `sources.json` | HTTP / RSS / 第三方 API | 动态 |

**扩展数据源**

基础三源之外还有 **80 个扩展源**（统一由 `Fetchers/fetch_more_sources.py` 抓取，CSV 列为 `rank,title,url,heat,extra`，源元数据在仓库根 `sources.json`）：

- 国内：知乎热榜、今日头条热榜、B 站热搜词、36Kr 热榜、腾讯新闻热榜、网易新闻热榜、贴吧热议、掘金热榜、V2EX 热帖、东方财富人气榜、网易云音乐飙升榜、B 站全站排行榜、豆瓣热门电影、知乎日报、QQ 音乐热歌榜、虎扑热帖、什么值得买、IT之家、澎湃新闻、财联社
- 国际（`News/INTL/`）：Hacker News、Google Trends、Wikipedia、GitHub Trending、Bluesky、Mastodon、Lobsters、Stack Overflow、DEV Community、HF Daily Papers、Apple 榜单、Steam 热销、Netflix Top 10、Yahoo! Japan、Google News、PTT 热门看板、Yahoo 奇摩新闻
- 媒体（`News/CN` / `News/INTL`，官方 RSS，每天 1 次）：中国新闻网、纽约时报、NPR、BBC、卫报、世界报、France 24、DW、明镜、国家报、朝日新闻、The Hindu、Korea Herald、Al Jazeera
- 财经（`News/CN` / `News/INTL`）：CNBC、WSJ、MarketWatch、FT、ECB、新浪财经、华尔街见闻（资讯）；市场行情（新浪）、美债收益率、World Bank、CoinGecko（指标）
- 政策（`News/CN`）：国务院政策文件库（puborg / 文号 / 日期）
- 体育（`News/INTL`）：BBC Sport、卫报体育、赛果速览（TheSportsDB，五大联赛 + NBA）
- 天气（`News/CN`）：中央气象台气象预警
- 网络安全（`News/CN` / `News/INTL`）：The Hacker News、BleepingComputer、Krebs on Security、SecurityWeek、嘶吼、Seebug Paper、CISA 安全公告、CISA 已知被利用漏洞（KEV）
- 学术（`News/INTL/`，界面「学术」分组）：arXiv 最新（cs.AI）、bioRxiv、medRxiv、Nature、Science、PNAS、Nature Communications、eLife、PubMed Trending、OpenAlex 高被引、Crossref 最新、ChinaXiv 最新、NCPSSD 最新文献

**2. 归档（`News/CN/`）**

```
News/CN/{YYYY}/{MMDD}/
├── 百度热搜榜.{minutes}.csv / .html
├── 微博热搜榜.{minutes}.csv / .html
└── BiliBili 热门视频.{minutes}.csv
```

`{minutes}` 是抓取时刻在当天的分钟序号（北京时间 `hour * 60 + minute`），例如 `1200` 表示 20:00。归档文件**只增不改**，历史快照永不被覆写。国际源归档在 `News/INTL/{YYYY}/{MMDD}/`，文件名是源 id（如 `hackernews.1016.csv`）。

每轮抓取的所有来源会作为**一次提交**落库，并同步更新仓库根目录的 `data-status.json`（记录最近一次快照时间与各平台分钟数，供 launcher 判断「是否到期」）。

**3. 归一化（`Web/scripts/build-index.py`）**

扫描全部 CSV，按表头识别平台与版本（百度有 v1/v2 两代格式），归一化成统一的 `NewsItem`，输出四组 JSON：

| 产物 | 内容 | 用途 |
| --- | --- | --- |
| `data/index.json` | 日期 → 平台 → 采集时刻列表 | 首屏加载，驱动日期选择器 |
| `data/meta.json` | 日期范围、天数、条目总数等统计 | 页头信息 |
| `data/day/{date}-{platform}.json` | 单天单平台的全部快照与条目 | 按需懒加载 |
| `data/search/{platform}/{chunk}.json` | 检索索引分块（v2：字典 + 整数行，按标题去重；微博/百度按年，其余按月） | 客户端检索 |

构建期还会做两件事：

- **链接自愈**：历史微博归档存在抓取端 off-by-one（标题与链接错位一行），且部分置顶/广告行的 `href` 是 `javascript:void(0)`。构建时按「链接参数与哪一行标题一致」判定错位方向，重对齐后逐行校验，无法还原的置空，前端自动降级为纯文本，避免点错页面。
- **单位解析**：微博热度形如 `电影 559962`（带分类前缀），需取其中的数值部分。

### 数据结构

**原始 CSV（各平台表头不同，构建时归一化）**

```text
百度 v1（2023—2024）: 热搜排名, 热搜标题, 描述, 热搜指数, 链接地址, 封图链接
百度 v2（2025 起）  : 热搜排名, 热搜标题, 标签, 是否置顶, 链接地址, 热度类型
微博                : 排名, 标题, 链接, 热点
B 站                : 视频 ID, 用户 ID, 用户昵称, 标题, 归属类别, 图片, 发布时间,
                      观看人数, 弹幕数, 点赞数, 投币数, 收藏数, 分享数, 评论数, 当前时间
```

**归一化后的 JSON**

```ts
type NewsItem = BaiduNewsItem | WeiboNewsItem | BilibiliNewsItem

// 百度：v1 带 desc / heatScore / image，v2 带 tag / isTop / heatType
{ platform: 'baidu', version: 'v1' | 'v2', rank, title, url, desc?, heatScore?, image?, tag?, isTop?, heatType? }

// 微博
{ platform: 'weibo', version: 'v1', rank, title, url, hotness }

// B 站
{ platform: 'bilibili', version: 'v1', rank, title, url, videoId, nickname, category,
  image, publishTime, views, danmaku, likes, coins, favorites, shares, comments }

// 单天单平台的快照集合
{ date: 'YYYYMMDD', platform: 'baidu' | 'weibo' | 'bilibili',
  snapshots: [{ minutes, captureTime: 'HH:mm', items: NewsItem[] }] }
```

### 前端结构

```text
Web/
├── scripts/build-index.py       CSV → JSON 预处理
├── public/data/                 生成的数据（不入库）
├── public/icons/                104 个平台图标（B 站 / GitHub / PTT / 媒体 / 财经等有特殊处理）
├── public/favicon.svg           品牌 logo / 站点 favicon
└── src/
    ├── api/loader.ts            带缓存的 JSON 加载器（index/meta sessionStorage、summary localStorage）
    ├── stores/app.ts            Pinia：日期 / 分组 / 平台 / 主题 / 数据加载 / URL 恢复 / 请求序号
    ├── types/index.ts           NewsItem、DaySummary 等类型定义
    ├── utils/format.ts          日期、数字、平台名格式化
    ├── utils/sources.ts         104 个源的注册表（label / group / color / heatLabel）+ 搜索分块键
    ├── workers/search.worker.ts 搜索 Worker（v2 分块解码、并发 + 取消 + 渐进结果 + IndexedDB 缓存）
    ├── components/
    │   ├── AppHeader.vue        品牌头 + 统计 + 主题切换
    │   ├── AppFooter.vue        页脚（统计、仓库链接、访问计数）
    │   ├── PlatformTabs.vue     分组 tab（全部 / 国内 / 国际 / 媒体 / 财经 / 政策 / 体育 / 天气 / 网络安全 / 学术）+ 平台下拉
    │   ├── DateNavigator.vue    日期选择（仅开放有数据的日期）+「最新」
    │   ├── SearchPanel.vue      检索面板（范围跟随当前分组/平台）
    │   ├── DayView.vue          速览网格 / 单平台的编排层（表格异步加载）
    │   ├── OverviewGrid.vue     「当日速览」网格（每源 top3 卡，读 day-summary.json）
    │   ├── SnapshotTimeline.vue 多快照网格布局（异步组件）
    │   ├── SnapshotCard.vue     榜单表格（宽度自适应，含「趋势」按钮）
    │   ├── BilibiliGrid.vue     B 站封面网格
    │   ├── SearchResultItem.vue 搜索结果行（平台 chip + 图标）
    │   ├── PlatformIcon.vue     平台图标（favicon / SVG / 遮罩 / 深浅双图）
    │   ├── ShareFab.vue         分享海报 FAB
    │   ├── ShareDialog.vue      分享海报预览 / 下载 / 复制
    │   ├── TrendChart.vue       排名变化趋势（ECharts，异步组件）
    │   └── ...
    └── assets/main.css          Tailwind 主题变量（亮 / 暗）

> URL 状态：`?date=YYYYMMDD&group=cn|intl&platform=<source id>`，可刷新/分享；键盘 ← → 切换日期。
```

| 层 | 选型 |
| --- | --- |
| 框架 | Vue 3 + Vite + TypeScript |
| UI 组件 | Naive UI |
| 样式 | Tailwind CSS 4 |
| 状态管理 | Pinia |
| 检索 | Fuse.js（模糊）+ 子串扫描（精确），客户端分块 + 进度 + IndexedDB 缓存 |
| 图表 | ECharts + vue-echarts |
| 图标 | @vicons/carbon |
| 工具 | @vueuse/core |

## Star History

<a href="https://star-history.com/#Dynesshely/EverydayNews&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Dynesshely/EverydayNews&type=Date&theme=dark">
    <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=Dynesshely/EverydayNews&type=Date">
  </picture>
</a>

## 许可证

本项目采用 [MIT 许可证](LICENSE)。

> 仓库内 `News/` 下的热搜数据仅用于归档与研究，版权归原平台及原作者所有；引用或再分发前请自行确认合规性。