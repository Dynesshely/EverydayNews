from urllib.parse import quote


def wb_url(title: str) -> str:
    return "https://s.weibo.com/weibo?q=" + quote("#" + title + "#") + "&t=31"


def bd_url(title: str) -> str:
    return "https://m.baidu.com/s?word=" + quote(title) + "&sa=fyb_news"


def test_weibo_lag_repair(bi):
    """微博历史数据：标题正常、链接整体滞后一行，应被重对齐，末行置空。"""
    titles = ["话题A", "话题B", "话题C", "话题D", "话题E"]
    items = [
        {"platform": "weibo", "title": titles[i + 1], "url": wb_url(titles[i]), "hotness": 1000 - i}
        for i in range(len(titles) - 1)
    ]
    items.append({"platform": "weibo", "title": "广告位", "url": "https://s.weibo.comjavascript:void(0);", "hotness": 0})

    stats = bi.heal_snapshot_links(items)

    assert stats["direction"] == "prev"
    assert bi.url_query_word(items[0]["url"]) == bi.normalize_title("话题B")
    assert bi.url_query_word(items[1]["url"]) == bi.normalize_title("话题C")
    # 末行与广告行无法还原 → 置空（前端降级为纯文本）
    assert items[3]["url"] == ""
    assert items[4]["url"] == ""
    # 热度保持原值，不随链接平移
    assert [it["hotness"] for it in items] == [1000, 999, 998, 997, 0]


def test_baidu_normal_untouched(bi):
    items = [{"platform": "baidu", "title": t, "url": bd_url(t)} for t in ["新闻一", "新闻二", "新闻三"]]
    stats = bi.heal_snapshot_links(items)
    assert stats["direction"] == "self"
    assert all(item["url"] for item in items)


def test_baidu_rewritten_title_kept(bi):
    items = [{"platform": "baidu", "title": t, "url": bd_url(t)} for t in ["新闻一", "新闻二", "新闻三"]]
    items[1]["title"] = "新闻二（编辑改写）"
    bi.heal_snapshot_links(items)
    assert all(item["url"] for item in items), "百度改写标题不得清空链接"


def test_invalid_urls_cleared(bi):
    items = [
        {"platform": "baidu", "title": "甲", "url": bd_url("甲")},
        {"platform": "baidu", "title": "乙", "url": bd_url("乙")},
        {"platform": "baidu", "title": "丙", "url": "javascript:void(0);"},
        {"platform": "baidu", "title": "丁", "url": "https://s.weibo.comjavascript:void(0);"},
    ]
    bi.heal_snapshot_links(items)
    assert items[2]["url"] == "" and items[3]["url"] == ""
    assert items[0]["url"] and items[1]["url"]


def test_single_row_snapshot_unknown(bi):
    items = [{"platform": "weibo", "title": "单条", "url": wb_url("单条")}]
    stats = bi.heal_snapshot_links(items)
    assert stats["direction"] == "unknown"
    assert items[0]["url"]


def test_parse_weibo_hotness(bi):
    assert bi.parse_weibo_hotness("2954496") == 2954496
    assert bi.parse_weibo_hotness("电影 559962") == 559962
    assert bi.parse_weibo_hotness("剧集 96023") == 96023
    assert bi.parse_weibo_hotness("") == 0
    assert bi.parse_weibo_hotness("广告") == 0


def test_url_query_word(bi):
    assert bi.url_query_word(wb_url("测试 话题")) == bi.normalize_title("测试 话题")
    # 百度链接里的空格编码为 "+"，parse_qs 会还原成空格
    assert bi.url_query_word(bd_url("十元小贴纸 硬控年轻人")) == bi.normalize_title("十元小贴纸 硬控年轻人")
    assert bi.url_query_word("https://example.com/") == ""


def test_real_weibo_csv_repair(bi):
    """真实历史 CSV 抽样：应判定为滞后一行，且绝大多数行能命中。"""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    files = sorted(root.glob("News/CN/*/*/*微博*.csv"))[:3]
    assert files, "仓库里应有微博 CSV 样本"
    for path in files:
        items = bi.normalize_items(bi.parse_csv(path), "weibo", "v1")
        stats = bi.heal_snapshot_links(items)
        hits = sum(
            1
            for item in items
            if item["url"] and bi.url_query_word(item["url"]) == bi.normalize_title(item["title"])
        )
        assert stats["direction"] == "prev", (path.name, stats)
        assert hits >= len(items) - 4, (path.name, hits, len(items))


def test_real_baidu_csv_not_shifted(bi):
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    files = sorted(root.glob("News/CN/2026/*/*百度*.csv"))[:3]
    assert files, "仓库里应有百度 CSV 样本"
    for path in files:
        items = bi.normalize_items(bi.parse_csv(path), "baidu", "v2")
        stats = bi.heal_snapshot_links(items)
        assert stats["direction"] != "prev", (path.name, stats)
        kept = sum(1 for item in items if item["url"])
        assert kept >= len(items) - 2, (path.name, kept, len(items))

def test_generic_normalize_and_detect(bi, tmp_path):
    import csv as csv_module
    import json

    csv_path = tmp_path / "zhihu.1016.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv_module.writer(fh)
        writer.writerow(["rank", "title", "url", "heat", "extra"])
        writer.writerow(
            [1, "知乎测试问题", "https://www.zhihu.com/question/1", 25880000, json.dumps({"answers": 12})]
        )
    rows = bi.parse_csv(csv_path)
    platform, version = bi.detect_platform_and_version(list(rows[0].keys()), csv_path.name)
    assert (platform, version) == ("zhihu", "v1")
    items = bi.normalize_items(rows, platform, version)
    assert items[0]["title"] == "知乎测试问题"
    assert items[0]["heat"] == 25880000
    assert items[0]["answers"] == 12


def test_search_chunk_key(bi):
    assert bi.get_search_chunk_key("baidu", "20261220") == "baidu/2026"
    assert bi.get_search_chunk_key("weibo", "20261220") == "weibo/2026"
    assert bi.get_search_chunk_key("bilibili", "20261220") == "bilibili/202612"
    assert bi.get_search_chunk_key("hackernews", "20261220") == "hackernews/202612"