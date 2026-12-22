<script setup lang="ts">
import { useAppStore } from "../stores/app";
import { defineAsyncComponent } from "vue";
const SnapshotTimeline = defineAsyncComponent(() => import("./SnapshotTimeline.vue"));
import EmptyState from "./EmptyState.vue";
import LoadingSpinner from "./LoadingSpinner.vue";
import OverviewGrid from "./OverviewGrid.vue";

const store = useAppStore();

const emit = defineEmits<{
  (e: "showTrend", title: string, platform?: string): void;
}>();

function onShowTrend(title: string, platform?: string) {
  emit("showTrend", title, platform);
}

const isOverview = computed(() => store.currentPlatform === "all");
const overviewTitle = computed(() => {
  if (store.currentGroup === "cn") return "国内平台";
  if (store.currentGroup === "intl") return "国际平台";
  if (store.currentGroup === "media") return "主流媒体";
  if (store.currentGroup === "finance") return "财经数据";
  if (store.currentGroup === "policy") return "政策动态";
  if (store.currentGroup === "sports") return "体育";
  if (store.currentGroup === "weather") return "天气与灾害";
  if (store.currentGroup === "security") return "网络安全";
  if (store.currentGroup === "academic") return "学术前沿";
  return "全部平台";
});
const overviewCount = computed(() => {
  if (!store.daySummary) return 0;
  return store.visiblePlatformIds.filter((p) => store.daySummary?.platforms[p]).length;
});
</script>

<template>
  <div>
    <LoadingSpinner v-if="store.indexLoading" :show="true" />

    <template v-else>
      <div v-if="isOverview" class="space-y-4">
        <div class="flex items-baseline justify-between gap-2">
          <h3 class="text-base font-semibold text-en-text">
            {{ overviewTitle }} · 当日速览
          </h3>
          <span
            v-if="overviewCount"
            class="text-xs text-gray-400 dark:text-gray-500 tabular-nums"
          >
            {{ overviewCount }} 个平台有快照
          </span>
        </div>
        <div v-if="store.dataLoading" class="flex justify-center py-12">
          <n-spin size="medium" />
        </div>
        <OverviewGrid
          v-else-if="store.daySummary"
          :summary="store.daySummary"
          :platforms="store.visiblePlatformIds"
          @select="(p: string) => store.setPlatform(p)"
        />
        <EmptyState v-else title="无数据" description="该日期没有对应的热搜数据" />
      </div>

      <template v-else>
        <div v-if="store.dataLoading" class="flex justify-center py-12">
          <n-spin size="medium" />
        </div>
        <Suspense v-else-if="store.dayDataList.length === 1">
          <SnapshotTimeline :day-data="store.dayDataList[0]" @show-trend="onShowTrend" />
          <template #fallback>
            <div class="flex justify-center py-12"><n-spin size="medium" /></div>
          </template>
        </Suspense>
        <EmptyState v-else title="无数据" description="该日期没有对应的热搜数据" />
      </template>
    </template>
  </div>
</template>