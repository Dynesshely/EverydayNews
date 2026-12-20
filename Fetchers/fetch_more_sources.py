#!/usr/bin/env python3
"""抓取新增的数据源（国内第一梯队 + 国际源）。

每轮把每个源的结果写成 <source>.<minutes>.csv 到：

    News/CN/<YYYY>/<MMDD>/<source>.<minutes>.csv     国内源
    News/INTL/<YYYY>/<MMDD>/<source>.<minutes>.csv   国际源

CSV 列统一为：rank,title,url,heat,extra（extra 是 JSON）。
来源元数据（label/group/heatLabel/minRows）在仓库根的 sources.json。

用法::

    python Fetchers/fetch_more_sources.py [--root .] [--only zhihu,hackernews]
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BJT = timezone(timedelta(hours=8))
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
HT = "{https://trends.google.com/trending/rss}"
TIMEOUT = 25


def http_get(url: str, headers: dict | None = None, data: bytes | None = None) -> bytes:
    merged = {
        "User-Agent": UA,
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    if headers:
        merged.update(headers)
    req = urllib.request.Request(url, data=data, headers=merged, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def get_json(url: str, headers: dict | None = None, data: bytes | None = None):
    return json.loads(http_get(url, headers=headers, data=data).decode("utf-8", "replace"))


def strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def clean_url(url: str) -> str:
    return (url or "").split("?")[0].strip()


# ---------------------------------------------------------------- 国内第一梯队


def fetch_zhihu() -> list[dict]:
    data = get_json("https://api.zhihu.com/topstory/hot-list?limit=50").get("data", [])
    items = []
    for entry in data:
        target = entry.get("target") or {}
        title = (target.get("title") or "").strip()
        if not title:
            continue
        qid = target.get("id")
        text = entry.get("detail_text") or ""
        match = re.search(r"([\d.]+)\s*(万|亿)?", text)
        heat = 0
        if match:
            value = float(match.group(1))
            unit = match.group(2)
            heat = int(value * (10000 if unit == "万" else 100000000 if unit == "亿" else 1))
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://www.zhihu.com/question/{qid}" if qid else "",
                "heat": heat,
                "extra": {
                    "answers": target.get("answer_count"),
                    "followers": target.get("follower_count"),
                    "label": (entry.get("card_label") or {}).get("type"),
                },
            }
        )
    return items


def fetch_toutiao() -> list[dict]:
    payload = get_json("https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc")
    items = []
    for entry in payload.get("data", []):
        title = (entry.get("Title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": clean_url(entry.get("Url") or ""),
                "heat": int(float(entry.get("HotValue") or 0)),
                "extra": {"label": entry.get("Label") or ""},
            }
        )
    return items


def fetch_bilibili_hotword() -> list[dict]:
    payload = get_json("https://s.search.bilibili.com/main/hotword?limit=50")
    items = []
    for entry in payload.get("list", []):
        keyword = (entry.get("keyword") or "").strip()
        title = (entry.get("show_name") or keyword).strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": "https://search.bilibili.com/all?keyword=" + urllib.parse.quote(keyword),
                "heat": int(float(entry.get("heat_score") or 0)),
                "extra": {"wordType": entry.get("word_type")},
            }
        )
    return items


def fetch_36kr() -> list[dict]:
    payload = {
        "partner_id": "wap",
        "param": {"siteId": 1, "platformId": 2},
        "timestamp": int(time.time() * 1000),
    }
    data = get_json(
        "https://gateway.36kr.com/api/mis/nav/home/nav/rank/hot",
        headers={"Content-Type": "application/json"},
        data=json.dumps(payload).encode(),
    )
    items = []
    for entry in (data.get("data") or {}).get("hotRankList", []):
        material = entry.get("templateMaterial") or {}
        title = (material.get("widgetTitle") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://36kr.com/p/{entry.get('itemId')}",
                "heat": int(material.get("statRead") or 0),
                "extra": {
                    "author": material.get("authorName") or "",
                    "praise": material.get("statPraise") or 0,
                },
            }
        )
    return items


# ---------------------------------------------------------------- 国际源


def fetch_hackernews() -> list[dict]:
    ids = get_json("https://hacker-news.firebaseio.com/v0/topstories.json")[:30]
    items = []
    for story_id in ids:
        try:
            story = get_json(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json")
        except Exception:
            continue
        if not story or story.get("type") != "story" or not story.get("title"):
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": story["title"],
                "url": story.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
                "heat": int(story.get("score") or 0),
                "extra": {
                    "comments": story.get("descendants") or 0,
                    "discussionUrl": f"https://news.ycombinator.com/item?id={story_id}",
                },
            }
        )
    return items


def fetch_google_trends() -> list[dict]:
    root = ET.fromstring(http_get("https://trends.google.com/trending/rss?geo=US"))
    items = []
    for entry in root.findall(".//item"):
        title = (entry.findtext("title") or "").strip()
        if not title:
            continue
        traffic = entry.findtext(HT + "approx_traffic") or ""
        digits = re.sub(r"[^\d]", "", traffic)
        news = entry.findall(HT + "news_item")
        news_titles = [
            (n.findtext(HT + "news_item_title") or "").strip() for n in news[:3]
        ]
        news_url = news[0].findtext(HT + "news_item_url") if news else ""
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": news_url or ("https://www.google.com/search?q=" + urllib.parse.quote(title)),
                "heat": int(digits) if digits else 0,
                "extra": {"traffic": traffic, "news": news_titles},
            }
        )
    return items


def fetch_wikipedia() -> list[dict]:
    today = datetime.now(BJT).date()
    articles = None
    for delta in (1, 2, 3):
        day = today - timedelta(days=delta)
        try:
            data = get_json(
                "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
                f"en.wikipedia/all-access/{day:%Y}/{day:%m}/{day:%d}"
            )
            articles = data["items"][0]["articles"]
            break
        except Exception:
            continue
    if not articles:
        raise RuntimeError("wikipedia pageviews: no data")
    items = []
    for article in articles:
        name = article["article"]
        if ":" in name or name == "Main_Page":
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": name.replace("_", " "),
                "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(name.replace(" ", "_")),
                "heat": int(article.get("views") or 0),
                "extra": {},
            }
        )
        if len(items) >= 50:
            break
    return items


def fetch_github_trending() -> list[dict]:
    page = http_get("https://github.com/trending?since=daily").decode("utf-8", "replace")
    blocks = page.split('<article class="Box-row">')[1:]
    items = []
    for block in blocks:
        repo_match = re.search(r'<h2[^>]*>.*?href="/([^"/?#]+/[^"/?#]+)"', block, re.S)
        if not repo_match:
            continue
        repo = repo_match.group(1).strip()
        desc_match = re.search(r'<p class="col-9[^>]*>(.*?)</p>', block, re.S)
        description = html.unescape(strip_tags(desc_match.group(1))) if desc_match else ""
        stars_match = re.search(r"([\d,]+)\s+stars\s+today", block)
        stars = int(stars_match.group(1).replace(",", "")) if stars_match else 0
        lang_match = re.search(r'itemprop="programmingLanguage">([^<]+)<', block)
        items.append(
            {
                "rank": len(items) + 1,
                "title": repo,
                "url": f"https://github.com/{repo}",
                "heat": stars,
                "extra": {
                    "description": description,
                    "language": lang_match.group(1) if lang_match else "",
                },
            }
        )
    return items


def fetch_bluesky() -> list[dict]:
    data = get_json(
        "https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics?limit=20"
    )
    items = []
    for entry in data.get("topics", []):
        title = (entry.get("topic") or entry.get("displayName") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": "https://bsky.app" + (entry.get("link") or ""),
                "heat": 0,
                "extra": {"description": entry.get("description") or ""},
            }
        )
    return items


def fetch_mastodon() -> list[dict]:
    data = get_json("https://mastodon.social/api/v1/trends/tags?limit=20")
    items = []
    for entry in data:
        history = entry.get("history") or []
        uses = int(history[0].get("uses", 0)) if history else 0
        accounts = int(history[0].get("accounts", 0)) if history else 0
        items.append(
            {
                "rank": len(items) + 1,
                "title": entry.get("name") or "",
                "url": entry.get("url") or "",
                "heat": uses,
                "extra": {"accounts": accounts},
            }
        )
    return items


def fetch_lobsters() -> list[dict]:
    data = get_json("https://lobste.rs/hottest.json")
    items = []
    for entry in data[:25]:
        items.append(
            {
                "rank": len(items) + 1,
                "title": entry.get("title") or "",
                "url": entry.get("url") or entry.get("comments_url") or "",
                "heat": int(entry.get("score") or 0),
                "extra": {
                    "comments": entry.get("comment_count") or 0,
                    "tags": entry.get("tags") or [],
                    "discussionUrl": entry.get("comments_url") or "",
                },
            }
        )
    return items


def fetch_stackoverflow() -> list[dict]:
    data = get_json(
        "https://api.stackexchange.com/2.3/questions?order=desc&sort=hot"
        "&site=stackoverflow&pagesize=30"
    )
    items = []
    for entry in data.get("items", []):
        items.append(
            {
                "rank": len(items) + 1,
                "title": html.unescape(entry.get("title") or ""),
                "url": entry.get("link") or "",
                "heat": int(entry.get("score") or 0),
                "extra": {
                    "answers": entry.get("answer_count") or 0,
                    "views": entry.get("view_count") or 0,
                    "tags": entry.get("tags") or [],
                },
            }
        )
    return items


def fetch_devto() -> list[dict]:
    data = get_json("https://dev.to/api/articles?top=1&per_page=30")
    items = []
    for entry in data:
        items.append(
            {
                "rank": len(items) + 1,
                "title": entry.get("title") or "",
                "url": entry.get("url") or "",
                "heat": int(entry.get("positive_reactions_count") or 0),
                "extra": {
                    "comments": entry.get("comments_count") or 0,
                    "tags": entry.get("tag_list") or [],
                },
            }
        )
    return items


def fetch_huggingface() -> list[dict]:
    data = get_json("https://huggingface.co/api/daily_papers")
    items = []
    for entry in data[:30]:
        paper = entry.get("paper") or {}
        title = (entry.get("title") or paper.get("title") or "").strip()
        if not title:
            continue
        paper_id = paper.get("id") or ""
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://huggingface.co/papers/{paper_id}" if paper_id else "",
                "heat": int(paper.get("upvotes") or 0),
                "extra": {"comments": entry.get("numComments") or 0},
            }
        )
    return items


def fetch_apple_charts() -> list[dict]:
    data = get_json(
        "https://rss.applemarketingtools.com/api/v2/us/apps/top-free/100/apps.json"
    )
    items = []
    for entry in (data.get("feed") or {}).get("results", []):
        items.append(
            {
                "rank": len(items) + 1,
                "title": entry.get("name") or "",
                "url": entry.get("url") or "",
                "heat": 0,
                "extra": {
                    "artist": entry.get("artistName") or "",
                    "genres": entry.get("genres") or [],
                },
            }
        )
    return items


def fetch_steam() -> list[dict]:
    data = get_json("https://store.steampowered.com/api/featuredcategories?cc=us&l=english")
    entries = (data.get("top_sellers") or {}).get("items", [])[:30]
    items = []
    for entry in entries:
        items.append(
            {
                "rank": len(items) + 1,
                "title": entry.get("name") or "",
                "url": f"https://store.steampowered.com/app/{entry.get('id')}/",
                "heat": 0,
                "extra": {
                    "price": entry.get("final_price"),
                    "currency": entry.get("currency") or "",
                },
            }
        )
    return items


def fetch_netflix() -> list[dict]:
    page = http_get("https://www.netflix.com/tudum/top10").decode("utf-8", "replace")
    rows = re.findall(
        r'<td class="title" data-uia="top10-table-row-title">\s*'
        r'<span class="rank">(\d+)</span>.*?<button>(.*?)</button></td>'
        r'.*?<td class="views" data-uia="top10-table-row-views">([\d,]+)</td>'
        r'.*?<td class="desktop-only" data-uia="top10-table-row-hours">([\d,]+)</td>',
        page,
        re.S,
    )
    items = []
    for rank, title, views, hours in rows:
        items.append(
            {
                "rank": int(rank),
                "title": html.unescape(title).strip(),
                "url": "https://www.netflix.com/tudum/top10",
                "heat": int(hours.replace(",", "")),
                "extra": {"views": int(views.replace(",", ""))},
            }
        )
    return items


def _rss_items(url: str) -> list[dict]:
    root = ET.fromstring(http_get(url))
    return root.findall(".//item")


def fetch_yahoo_japan() -> list[dict]:
    items = []
    for entry in _rss_items("https://news.yahoo.co.jp/rss/topics/top-picks.xml"):
        title = (entry.findtext("title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": (entry.findtext("link") or "").strip(),
                "heat": 0,
                "extra": {},
            }
        )
    return items


def fetch_google_news() -> list[dict]:
    items = []
    for entry in _rss_items("https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"):
        title = (entry.findtext("title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": (entry.findtext("link") or "").strip(),
                "heat": 0,
                "extra": {"source": (entry.findtext("source") or "").strip()},
            }
        )
    return items


def fetch_ptt() -> list[dict]:
    page = http_get("https://www.ptt.cc/bbs/hotboards.html").decode("utf-8", "replace")
    blocks = page.split('<div class="b-ent">')[1:]
    items = []
    for block in blocks:
        name_match = re.search(r'<div class="board-name">([^<]+)</div>', block)
        href_match = re.search(r'<a class="board" href="([^"]+)"', block)
        if not name_match or not href_match:
            continue
        nuser_match = re.search(r'<div class="board-nuser">.*?>([\d,]+)<', block)
        title_match = re.search(r'<div class="board-title">(.*?)</div>', block, re.S)
        items.append(
            {
                "rank": len(items) + 1,
                "title": html.unescape(name_match.group(1)).strip(),
                "url": "https://www.ptt.cc" + href_match.group(1),
                "heat": int(nuser_match.group(1).replace(",", "")) if nuser_match else 0,
                "extra": {
                    "topic": html.unescape(strip_tags(title_match.group(1))) if title_match else ""
                },
            }
        )
    return items


def fetch_yahoo_taiwan() -> list[dict]:
    items = []
    for entry in _rss_items("https://tw.news.yahoo.com/rss/"):
        title = (entry.findtext("title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": (entry.findtext("link") or "").strip(),
                "heat": 0,
                "extra": {},
            }
        )
    return items


ADAPTERS = {
    "zhihu": ("CN", fetch_zhihu),
    "toutiao": ("CN", fetch_toutiao),
    "bilibili-hotword": ("CN", fetch_bilibili_hotword),
    "36kr": ("CN", fetch_36kr),
    "hackernews": ("INTL", fetch_hackernews),
    "google-trends": ("INTL", fetch_google_trends),
    "wikipedia": ("INTL", fetch_wikipedia),
    "github-trending": ("INTL", fetch_github_trending),
    "bluesky": ("INTL", fetch_bluesky),
    "mastodon": ("INTL", fetch_mastodon),
    "lobsters": ("INTL", fetch_lobsters),
    "stackoverflow": ("INTL", fetch_stackoverflow),
    "devto": ("INTL", fetch_devto),
    "huggingface": ("INTL", fetch_huggingface),
    "apple-charts": ("INTL", fetch_apple_charts),
    "steam": ("INTL", fetch_steam),
    "netflix": ("INTL", fetch_netflix),
    "yahoo-japan": ("INTL", fetch_yahoo_japan),
    "google-news": ("INTL", fetch_google_news),
    "ptt": ("INTL", fetch_ptt),
    "yahoo-taiwan": ("INTL", fetch_yahoo_taiwan),
}


def write_snapshot(root: Path, source: str, region: str, items: list[dict], now: datetime) -> Path:
    day_dir = root / "News" / region / f"{now:%Y}" / f"{now:%m%d}"
    day_dir.mkdir(parents=True, exist_ok=True)
    path = day_dir / f"{source}.{now.hour * 60 + now.minute}.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rank", "title", "url", "heat", "extra"])
        for item in items:
            writer.writerow(
                [
                    item.get("rank") or "",
                    item.get("title") or "",
                    item.get("url") or "",
                    item.get("heat") or "",
                    json.dumps(item.get("extra") or {}, ensure_ascii=False),
                ]
            )
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--only", default="")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    now = datetime.now(BJT)
    ok = 0
    failed = 0

    for source, (region, fetch) in ADAPTERS.items():
        if only and source not in only:
            continue
        try:
            items = [it for it in fetch() if (it.get("title") or "").strip()]
            if not items:
                raise RuntimeError("empty result")
            path = write_snapshot(root, source, region, items, now)
            ok += 1
            print(f"[ok] {source}: {len(items)} items -> {path.relative_to(root)}", flush=True)
        except Exception as exc:  # 单个源失败不影响其它源
            failed += 1
            print(f"[fail] {source}: {type(exc).__name__}: {exc}", flush=True)

    print(f"done: {ok} ok, {failed} failed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
