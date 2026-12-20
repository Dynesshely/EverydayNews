<script setup lang="ts">
import type { DaySummary, SummaryTopItem } from "../types";
import { sourceColor, sourceHeatLabel, sourceIcon, sourceIconMask, sourceIconPath, sourceMeta } from "../utils/sources";
import { BILIBILI_ICONS, MASKED_ICONS, PLATFORM_MARKS, THEME_ICONS } from "../utils/platformMarks";
import { formatDate, formatNumber } from "../utils/format";
import { useAppStore } from "../stores/app";
import { Share } from "@vicons/carbon";

const store = useAppStore();

const props = defineProps<{
  summary: DaySummary | null;
  platforms: string[];
}>();

const emit = defineEmits<{
  (e: "select", platform: string): void;
}>();

type CardKind = "video" | "rich" | "list";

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

const failedIcons = ref<Set<string>>(new Set())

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
      kind: p === "bilibili" || p === "bilibili-ranking" ? "video" : RICH_PLATFORMS.has(p) ? "rich" : "list",
    }));
});

function maskStyle(id: string) {
  const url = `url(${sourceIconMask(id)})`;
  return { maskImage: url, WebkitMaskImage: url };
}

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
  <div v-if="cards.length" data-share-region="cards" class="columns-1 gap-4 md:columns-2 xl:columns-3">
    <article
      v-for="card in cards"
      :key="card.id"
      class="mb-4 break-inside-avoid rounded-2xl border border-en-border bg-en-surface p-4 shadow-en-card"
    >
      <header class="flex items-center gap-2">
        <!-- B 站：站点当前 favicon + 圆角底（浅色淡蓝 / 深色半透明） -->
        <span
          v-if="BILIBILI_ICONS.has(card.id)"
          class="flex size-5 shrink-0 items-center justify-center rounded-md bg-[#00a1d6]/10 ring-1 ring-black/5 dark:bg-white/10 dark:ring-white/10"
        >
          <img
            :src="sourceIcon(card.id)"
            :alt="card.label"
            width="16"
            height="16"
            loading="lazy"
            class="size-4 object-contain"
          />
        </span>
        <!-- 单色 SVG 主体（GitHub / Stack Overflow），颜色跟随主题 -->
        <svg
          v-else-if="PLATFORM_MARKS[card.id]"
          :viewBox="PLATFORM_MARKS[card.id].viewBox"
          fill="currentColor"
          aria-hidden="true"
          class="size-5 shrink-0 text-gray-800 dark:text-gray-100"
        >
          <path :d="PLATFORM_MARKS[card.id].path" />
        </svg>
        <!-- 深浅两套图（澎湃 / PNAS） -->
        <span
          v-else-if="THEME_ICONS[card.id]"
          class="shrink-0"
          :class="THEME_ICONS[card.id].size"
        >
          <img
            :src="sourceIconPath(THEME_ICONS[card.id].light)"
            :alt="card.label"
            loading="lazy"
            class="size-full rounded-[5px] object-contain dark:hidden"
          />
          <img
            :src="sourceIconPath(THEME_ICONS[card.id].dark)"
            :alt="card.label"
            loading="lazy"
            class="hidden size-full rounded-[5px] object-contain dark:block"
          />
        </span>
        <!-- PNG alpha 遮罩主体（PTT），颜色跟随主题 -->
        <span
          v-else-if="MASKED_ICONS.has(card.id)"
          class="inline-block size-5 shrink-0 bg-gray-800 dark:bg-gray-100 [mask-size:contain] [mask-repeat:no-repeat] [mask-position:center] [-webkit-mask-size:contain] [-webkit-mask-repeat:no-repeat] [-webkit-mask-position:center]"
          :style="maskStyle(card.id)"
          aria-hidden="true"
        ></span>
        <img
          v-else-if="!failedIcons.has(card.id)"
          :src="sourceIcon(card.id)"
          :alt="card.label"
          width="20"
          height="20"
          loading="lazy"
          class="size-5 shrink-0 rounded-[5px] object-contain"
          @error="failedIcons.add(card.id)"
        />
        <span
          v-else
          class="w-2 h-2 rounded-full shrink-0"
          :style="{ backgroundColor: card.color }"
        ></span>
        <h3 class="text-sm font-semibold text-gray-900 dark:text-gray-100 truncate">
          {{ card.label }}
        </h3>
        <span class="ml-auto flex shrink-0 items-center gap-1">
          <span class="text-xs text-gray-400 dark:text-gray-500 tabular-nums">
            {{ card.snapshots }} 个快照 · {{ card.count }} 条
          </span>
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
      <div v-if="card.kind === 'video'" class="mt-3 flex flex-col gap-3">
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
          <div class="mt-0.5 flex items-center gap-2 text-xs text-gray-400 dark:text-gray-500">
            <span class="truncate">{{ item.nickname }}</span>
            <span class="shrink-0 tabular-nums">▶ {{ formatNumber(item.views ?? 0) }}</span>
            <span class="shrink-0 tabular-nums">💬 {{ formatNumber(item.comments ?? 0) }}</span>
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
          <a
            v-if="item.url"
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
            class="min-w-0 flex-1 truncate text-gray-700 dark:text-gray-200 hover:text-blue-600 dark:hover:text-blue-400 hover:underline underline-offset-2"
            :title="item.title"
          >{{ item.title }}</a>
          <span v-else class="min-w-0 flex-1 truncate text-gray-700 dark:text-gray-200" :title="item.title">{{ item.title }}</span>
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