<script setup lang="ts">
import type { DaySummary, SummaryTopItem } from "../types";
import { sourceColor, sourceHeatLabel, sourceMeta } from "../utils/sources";
import PlatformIcon from "./PlatformIcon.vue";
import { formatDate, formatNumber } from "../utils/format";
import { useAppStore } from "../stores/app";
import { Language, Share } from "@vicons/carbon";
import { useMessage } from "naive-ui";
import { useAiStore } from "../stores/ai";
import TranslationLine from "./TranslationLine.vue";

const store = useAppStore();
const ai = useAiStore();
ai.load();
const message = useMessage();

function severityClass(severity?: string) {
  const value = (severity || "").toUpperCase();
  if (value === "CRITICAL") return "bg-red-500/15 text-red-600 dark:text-red-400";
  if (value === "HIGH") return "bg-orange-500/15 text-orange-600 dark:text-orange-400";
  if (value === "MODERATE" || value === "MEDIUM") return "bg-amber-500/15 text-amber-600 dark:text-amber-400";
  return "bg-gray-500/10 text-gray-500 dark:text-gray-400";
}

function cardLang(card: Card): string {
  return sourceMeta(card.id)?.lang ?? "";
}

function canTranslate(card: Card): boolean {
  return cardLang(card) !== ai.settings.targetLang;
}

async function toggleTranslate(card: Card) {
  if (!canTranslate(card)) return;
  const ok = await ai.toggleCard(card.id, card.top.map((item) => item.title), cardLang(card));
  if (!ok && ai.lastError) message.error(ai.lastError, { duration: 6000 });
}

const props = defineProps<{
  summary: DaySummary | null;
  platforms: string[];
}>();

const emit = defineEmits<{
  (e: "select", platform: string): void;
}>();

type CardKind = "video" | "rich" | "list" | "quote" | "policy" | "score" | "event" | "vuln";

interface Card {
  id: string;
  label: string;
  color: string;
  heatLabel: string;
  snapshots: number;
  count: number;
  top: SummaryTopItem[];
  kind: CardKind;
}

async function shareCard(event: MouseEvent, card: Card) {
  const article = (event.currentTarget as HTMLElement | null)?.closest("article");
  if (!article) return;
  const { shareElement } = await import("../share/poster");
  await shareElement(article as HTMLElement, {
    title: card.label,
    subtitle: `${formatDate(store.currentDate)} · ${card.count} 条快照`,
    filename: `everydaynews-${store.currentDate}-${card.id}.png`,
    layout: "card",
  });
}

const RICH_PLATFORMS = new Set([
  "github-trending",
  "hackernews",
  "zhihu",
  "stackoverflow",
  "devto",
  "lobsters",
  "huggingface",
  "apple-charts",
  "google-trends",
  "36kr",
  "netease-news",
  "tieba",
  "juejin",
  "v2ex",
  "netease-music",
  "douban-movie",
  "zhihu-daily",
  "qq-music",
  "hupu",
  "thepaper",
  "cls",
  "arxiv",
  "biorxiv",
  "medrxiv",
  "nature",
  "science",
  "pnas",
  "nature-comms",
  "elife",
  "pubmed-trending",
  "openalex",
  "crossref",
  "chinaxiv",
  "ncpssd",
]);

const cards = computed<Card[]>(() => {
  if (!props.summary) return [];
  const summary = props.summary;
  return props.platforms
    .filter((p) => summary.platforms[p])
    .map((p) => ({
      id: p,
      label: sourceMeta(p)?.label ?? p,
      color: sourceColor(p),
      heatLabel: sourceHeatLabel(p),
      snapshots: summary.platforms[p].snapshots,
      count: summary.platforms[p].count,
      top: summary.platforms[p].top,
      kind:
        p === "bilibili" || p === "bilibili-ranking"
          ? "video"
          : sourceMeta(p)?.kind === "quote"
            ? "quote"
            : sourceMeta(p)?.kind === "policy"
              ? "policy"
              : sourceMeta(p)?.kind === "score"
                ? "score"
                : sourceMeta(p)?.kind === "event"
                  ? "event"
                  : sourceMeta(p)?.kind === "vuln"
                    ? "vuln"
                    : RICH_PLATFORMS.has(p)
                    ? "rich"
                    : "list",
    }));
});

watch(
  cards,
  (list) => {
    ai.setPageCards(
      list.map((card) => ({
        id: card.id,
        titles: card.top.map((item) => item.title),
        lang: sourceMeta(card.id)?.lang ?? "",
      })),
    )
  },
  { immediate: true },
)

// --- 瀑布流：grid + 行跨度（支持跨列卡片） ---
const spans = ref<Record<string, number>>({})
const cardEls = new Map<string, HTMLElement>()
const DEFAULT_SPAN = 14
const ROW_HEIGHT = 8
const GAP = 16
let resizeObserver: ResizeObserver | null = null
let raf = 0

function setCardRef(id: string, el: unknown) {
  if (el instanceof HTMLElement) {
    cardEls.set(id, el)
    resizeObserver?.observe(el)
  } else {
    const previous = cardEls.get(id)
    if (previous) resizeObserver?.unobserve(previous)
    cardEls.delete(id)
  }
}

function measureCards() {
  if (raf) return
  raf = requestAnimationFrame(() => {
    raf = 0
    const next: Record<string, number> = { ...spans.value }
    let changed = false
    for (const [id, el] of cardEls) {
      const height = el.getBoundingClientRect().height
      if (!height) continue
      const span = Math.max(1, Math.ceil((height + GAP) / (ROW_HEIGHT + GAP)))
      if (next[id] !== span) {
        next[id] = span
        changed = true
      }
    }
    if (changed) spans.value = next
  })
}

function changeClass(change?: string): string {
  if (!change) return "text-transparent"
  return change.startsWith("-")
    ? "text-emerald-600 dark:text-emerald-400"
    : "text-red-600 dark:text-red-400"
}

function spanFor(card: Card): number {
  return spans.value[card.id] ?? DEFAULT_SPAN
}

onMounted(() => {
  resizeObserver = new ResizeObserver(() => measureCards())
  for (const el of cardEls.values()) resizeObserver.observe(el)
  measureCards()
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  if (raf) cancelAnimationFrame(raf)
})

watch(cards, () => {
  nextTick(() => measureCards())
})

function proxyImage(url: string): string {
  if (!url) return "";
  if (import.meta.env.DEV) {
    return url.replace(/^https:\/\/(i\d+)\.hdslb\.com\//, "/proxy/bimg-$1/");
  }
  return url;
}

/** 每个源的第二行说明（内容特点不一样） */
function secondLine(id: string, item: SummaryTopItem): string {
  switch (id) {
    case "github-trending":
      return [item.language, item.description].filter(Boolean).join(" · ");
    case "hackernews":
    case "huggingface":
      return `${formatNumber(item.comments ?? 0)} 评论`;
    case "zhihu":
      return `${formatNumber(item.answers ?? 0)} 回答 · ${formatNumber(item.followers ?? 0)} 关注`;
    case "stackoverflow":
      return `${formatNumber(item.answers ?? 0)} 回答 · ${formatNumber(item.views ?? 0)} 浏览`;
    case "devto":
    case "lobsters": {
      const rawTags: unknown = item.tags;
      const tags = Array.isArray(rawTags)
        ? rawTags.slice(0, 3).join(", ")
        : typeof rawTags === "string"
          ? rawTags
          : "";
      return [`${formatNumber(item.comments ?? 0)} 评论`, tags].filter(Boolean).join(" · ");
    }
    case "apple-charts":
      return item.artist ?? "";
    case "google-trends":
      return item.traffic ? `搜索量 ${item.traffic}` : "";
    case "36kr":
      return [item.author, item.praise ? `${formatNumber(item.praise)} 赞` : ""].filter(Boolean).join(" · ");
    case "netease-news":
      return item.source ? `来源：${item.source}` : "";
    case "tieba":
      return item.abstract ?? "";
    case "juejin":
      return [
        item.author,
        `${formatNumber(item.likes ?? 0)} 赞`,
        `${formatNumber(item.comments ?? 0)} 评论`,
      ].filter(Boolean).join(" · ");
    case "v2ex":
      return [item.node, item.author].filter(Boolean).join(" · ");
    case "netease-music":
      return item.artists ?? "";
    case "qq-music":
      return item.singer ?? "";
    case "douban-movie":
      return item.rating ? `评分 ${item.rating}` : "";
    case "zhihu-daily":
      return item.hint ?? "";
    case "hupu":
      return `${formatNumber(item.replies ?? 0)} 回复`;
    case "thepaper":
      return item.interactions ? `互动 ${item.interactions}` : "";
    case "cls":
      return item.brief ?? "";
    case "arxiv":
    case "biorxiv":
    case "medrxiv":
    case "nature":
    case "science":
    case "pnas":
    case "nature-comms":
    case "elife":
    case "openalex":
    case "crossref":
    case "chinaxiv":
      return [item.authors, item.journal, item.date].filter(Boolean).join(" · ");
    case "ncpssd":
      return item.journal ?? "";
    case "pubmed-trending":
      return "";
    default:
      return "";
  }
}
</script>

<template>
  <!-- 瀑布流：CSS multi-column，卡片高度按内容自然错落 -->
  <div
    v-if="cards.length"
    data-share-region="cards"
    class="grid grid-cols-1 grid-flow-row-dense gap-4 md:grid-cols-2 xl:grid-cols-3"
    :style="{ gridAutoRows: ROW_HEIGHT + 'px' }"
  >
    <article
      v-for="card in cards"
      :key="card.id"
      :ref="(el) => setCardRef(card.id, el)"
      :style="{ gridRowEnd: 'span ' + spanFor(card) }"
      class="self-start rounded-2xl border border-en-border bg-en-surface p-4 shadow-en-card"
      :class="card.kind === 'video' ? 'md:col-span-2' : ''"
    >
      <header class="flex items-center gap-2">
        <PlatformIcon :platform="card.id" />
        <h3 class="text-sm font-semibold text-gray-900 dark:text-gray-100 truncate">
          {{ card.label }}
        </h3>
        <span class="ml-auto flex shrink-0 items-center gap-1">
          <span class="text-xs text-gray-400 dark:text-gray-500 tabular-nums">
            {{ card.snapshots }} 个快照 · {{ card.count }} 条
          </span>
          <button
            type="button"
            class="share-hide inline-flex size-6 items-center justify-center rounded-md transition-colors hover:bg-black/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 disabled:opacity-40 dark:hover:bg-white/10"
            :class="ai.activeCards[card.id] ? 'text-blue-600 dark:text-blue-400' : 'text-gray-400 hover:text-blue-600 dark:text-gray-500 dark:hover:text-blue-400'"
            :aria-label="`翻译 ${card.label}`"
            :title="ai.activeCards[card.id] ? '显示原文' : canTranslate(card) ? 'AI 翻译' : '已是目标语言'"
            :disabled="!!ai.translating[card.id] || !canTranslate(card)"
            @click.stop="toggleTranslate(card)"
          >
            <n-icon :size="14"><Language /></n-icon>
          </button>
          <button
            type="button"
            class="share-hide inline-flex size-6 items-center justify-center rounded-md text-gray-400 transition-colors hover:bg-black/5 hover:text-gray-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 dark:text-gray-500 dark:hover:bg-white/10 dark:hover:text-gray-200"
            :aria-label="`分享 ${card.label}`"
            :title="`分享 ${card.label}`"
            @click.stop="shareCard($event, card)"
          >
            <n-icon :size="14"><Share /></n-icon>
          </button>
        </span>
      </header>

      <!-- B 站：视频封面缩略图 -->
      <div v-if="card.kind === 'video'" class="mt-3 grid grid-cols-2 gap-3">
        <a
          v-for="item in card.top"
          :key="item.rank"
          :href="item.url"
          target="_blank"
          rel="noopener noreferrer"
          class="group block focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 rounded-xl"
        >
          <div class="aspect-video overflow-hidden rounded-xl bg-gray-100 dark:bg-gray-800">
            <img
              v-if="item.image"
              :src="proxyImage(item.image)"
              :alt="item.title"
              loading="lazy"
              referrerpolicy="no-referrer"
              class="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
            />
          </div>
          <div class="mt-1.5 text-sm font-medium leading-snug line-clamp-2 text-gray-800 dark:text-gray-100 group-hover:text-blue-600 dark:group-hover:text-blue-400">
            {{ item.title }}
          </div>
          <TranslationLine :card-id="card.id" :text="item.title" />
          <div class="mt-0.5 flex items-center gap-2 text-xs text-gray-400 dark:text-gray-500">
            <span class="truncate">{{ item.nickname }}</span>
            <span class="shrink-0 tabular-nums">▶ {{ formatNumber(item.views ?? 0) }}</span>
            <span class="shrink-0 tabular-nums">💬 {{ formatNumber(item.comments ?? 0) }}</span>
          </div>
        </a>
      </div>

      <!-- CISA KEV：CVE + 厂商/产品 + 加入日期 + 勒索标记 -->
      <div v-else-if="card.kind === 'vuln'" class="mt-3 flex flex-col gap-2.5">
        <a
          v-for="item in card.top"
          :key="item.rank"
          :href="item.url"
          target="_blank"
          rel="noopener noreferrer"
          class="block rounded-lg px-1 py-1 transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.03]"
        >
          <div class="text-sm leading-snug text-gray-800 dark:text-gray-100">{{ item.title }}</div>
          <TranslationLine :card-id="card.id" :text="item.title" />
          <div class="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-[11px] text-gray-400 dark:text-gray-500">
            <span
              v-if="item.severity"
              class="rounded px-1.5 py-0.5"
              :class="severityClass(item.severity)"
            >{{ item.severity }}</span>
            <span
              v-if="item.ransomware === 'Known'"
              class="rounded bg-amber-500/15 px-1.5 py-0.5 text-amber-600 dark:text-amber-400"
            >勒索利用</span>
            <span v-if="item.vendor || item.product">{{ item.vendor }} · {{ item.product }}</span>
            <span v-if="item.dateAdded">· {{ item.dateAdded }}</span>
          </div>
        </a>
      </div>

      <!-- 政策：标题 + 发文机关/文号/日期 -->
      <div v-else-if="card.kind === 'policy'" class="mt-3 flex flex-col gap-2.5">
        <a
          v-for="item in card.top"
          :key="item.rank"
          :href="item.url"
          target="_blank"
          rel="noopener noreferrer"
          class="block rounded-lg px-1 py-1 transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.03]"
        >
          <div class="text-sm leading-snug text-gray-800 dark:text-gray-100">{{ item.title }}</div>
          <TranslationLine :card-id="card.id" :text="item.title" />
          <div class="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-[11px] text-gray-400 dark:text-gray-500">
            <span v-if="item.organ">{{ item.organ }}</span>
            <span v-if="item.docNo">· {{ item.docNo }}</span>
            <span v-if="item.date">· {{ item.date }}</span>
          </div>
        </a>
      </div>

      <!-- 赛果：联赛 + 对阵 + 比分/时间 -->
      <div v-else-if="card.kind === 'score'" class="mt-3 flex flex-col divide-y divide-gray-100 dark:divide-white/5">
        <a
          v-for="item in card.top"
          :key="item.rank"
          :href="item.url"
          target="_blank"
          rel="noopener noreferrer"
          class="flex items-center gap-3 px-1 py-2 first:pt-0 last:pb-0 transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.03]"
        >
          <span class="w-9 shrink-0 text-[11px] text-gray-400 dark:text-gray-500">{{ item.league }}</span>
          <div class="min-w-0 flex-1">
            <div class="truncate text-sm text-gray-800 dark:text-gray-100">{{ item.title }}</div>
            <TranslationLine :card-id="card.id" :text="item.title" />
            <div class="text-[11px] text-gray-400 dark:text-gray-500">
              {{ item.status === 'FT' ? '完赛' : [item.date, item.time].filter(Boolean).join(' ') }}
            </div>
          </div>
          <span class="shrink-0 text-sm font-semibold tabular-nums text-gray-900 dark:text-gray-100">
            {{ item.homeScore !== null && item.homeScore !== undefined ? item.homeScore + ' - ' + item.awayScore : 'vs' }}
          </span>
        </a>
      </div>

      <!-- 事件（气象预警等）：标题 + 时间 -->
      <div v-else-if="card.kind === 'event'" class="mt-3 flex flex-col gap-2">
        <a
          v-for="item in card.top"
          :key="item.rank"
          :href="item.url"
          target="_blank"
          rel="noopener noreferrer"
          class="flex items-start gap-2 rounded-lg px-1 py-1 transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.03]"
        >
          <span class="mt-1.5 size-1.5 shrink-0 rounded-full bg-amber-500" aria-hidden="true"></span>
          <div class="min-w-0 flex-1">
            <div class="text-sm leading-snug text-gray-800 dark:text-gray-100">{{ item.title }}</div>
            <TranslationLine :card-id="card.id" :text="item.title" />
            <div v-if="item.time" class="text-[11px] text-gray-400 dark:text-gray-500">{{ item.time }}</div>
          </div>
        </a>
      </div>

      <!-- 行情 / 指标：名称 + 数值 + 涨跌幅 -->
      <div v-else-if="card.kind === 'quote'" class="mt-3 flex flex-col divide-y divide-gray-100 dark:divide-white/5">
        <a
          v-for="item in card.top"
          :key="item.rank"
          :href="item.url || undefined"
          target="_blank"
          rel="noopener noreferrer"
          class="flex items-center gap-3 rounded-lg px-1 py-2 first:pt-0 last:pb-0 transition-colors hover:bg-black/[0.02] dark:hover:bg-white/[0.03]"
        >
          <div class="min-w-0 flex-1">
            <div class="truncate text-sm text-gray-700 dark:text-gray-200">{{ item.title }}</div>
            <TranslationLine :card-id="card.id" :text="item.title" />
            <div v-if="item.time" class="text-[11px] text-gray-400 dark:text-gray-500">{{ item.time }}</div>
          </div>
          <div class="shrink-0 text-right">
            <div class="text-sm font-semibold tabular-nums text-gray-900 dark:text-gray-100">{{ item.value }}</div>
            <div v-if="item.change" class="text-[11px] tabular-nums" :class="changeClass(item.change)">{{ item.change }}</div>
          </div>
        </a>
      </div>

      <!-- 富信息平台：标题 + 第二行（描述 / 评论数 / 语言等） -->
      <ol v-else-if="card.kind === 'rich'" class="mt-3 flex flex-col gap-2.5">
        <li v-for="item in card.top" :key="item.rank" class="flex items-start gap-2">
          <span class="w-4 shrink-0 text-right text-xs tabular-nums text-gray-400 dark:text-gray-500">
            {{ item.rank }}
          </span>
          <div class="min-w-0 flex-1">
            <a
              v-if="item.url"
              :href="item.url"
              target="_blank"
              rel="noopener noreferrer"
              class="block text-sm leading-snug text-gray-800 dark:text-gray-100 hover:text-blue-600 dark:hover:text-blue-400 hover:underline underline-offset-2"
            >{{ item.title }}</a>
            <span v-else class="block text-sm leading-snug text-gray-800 dark:text-gray-100">{{ item.title }}</span>
            <TranslationLine :card-id="card.id" :text="item.title" />
            <p
              v-if="secondLine(card.id, item)"
              class="mt-0.5 text-xs leading-snug text-gray-400 dark:text-gray-500 line-clamp-2"
            >{{ secondLine(card.id, item) }}</p>
          </div>
        </li>
      </ol>

      <!-- 普通榜单：标题 + 热度 -->
      <ol v-else class="mt-3 flex flex-col gap-2">
        <li v-for="item in card.top" :key="item.rank" class="flex items-start gap-2 text-sm leading-snug">
          <span class="w-4 shrink-0 text-right text-xs tabular-nums text-gray-400 dark:text-gray-500">
            {{ item.rank }}
          </span>
          <div class="min-w-0 flex-1">
            <a
              v-if="item.url"
              :href="item.url"
              target="_blank"
              rel="noopener noreferrer"
              class="block truncate text-gray-700 dark:text-gray-200 hover:text-blue-600 dark:hover:text-blue-400 hover:underline underline-offset-2"
              :title="item.title"
            >{{ item.title }}</a>
            <span v-else class="block truncate text-gray-700 dark:text-gray-200" :title="item.title">{{ item.title }}</span>
            <TranslationLine :card-id="card.id" :text="item.title" />
          </div>
          <span
            v-if="item.heat"
            class="shrink-0 text-xs tabular-nums text-gray-400 dark:text-gray-500"
          >{{ formatNumber(item.heat) }}</span>
        </li>
      </ol>

      <button
        type="button"
        class="share-hide mt-3 inline-flex items-center gap-1 text-xs font-medium text-blue-600 dark:text-blue-400 hover:underline underline-offset-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/60 rounded"
        @click="emit('select', card.id)"
      >
        查看该平台全部 {{ card.count }} 条 →
      </button>
    </article>
  </div>

  <p v-else class="text-sm text-gray-400 dark:text-gray-500 py-8 text-center">
    该日期没有此分组的数据
  </p>
</template>