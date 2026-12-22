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


def http_get(url: str, headers: dict | None = None, data: bytes | None = None, tries: int = 3) -> bytes:
    merged = {
        "User-Agent": UA,
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    if headers:
        merged.update(headers)
    last_error: Exception | None = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=merged, method="POST" if data else "GET")
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read()
        except Exception as exc:  # 网络抖动 / IncompleteRead / DNS 偶发
            last_error = exc
            if attempt < tries - 1:
                time.sleep(1.5 * (attempt + 1))
    raise last_error if last_error else RuntimeError("http_get failed")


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


# ---------------------------------------------------------------- 第二批国内


def fetch_tencent_news() -> list[dict]:
    data = get_json("https://r.inews.qq.com/gw/event/hot_ranking_list?page_size=50")
    newslist = (data.get("idlist") or [{}])[0].get("newslist") or []
    items = []
    for entry in newslist:
        title = (entry.get("title") or "").strip()
        url = (entry.get("url") or entry.get("surl") or "").strip()
        if not title or not url:
            continue  # 置顶 TIP 等没有链接的条目
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": url,
                "extra": {"source": "腾讯新闻"},
            }
        )
    return items[:50]


def fetch_netease_news() -> list[dict]:
    data = get_json("https://m.163.com/fe/api/hot/news/flow")
    items = []
    for entry in (data.get("data") or {}).get("list", []):
        title = (entry.get("title") or "").strip()
        url = (entry.get("url") or "").strip()
        if not title or not url:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": url,
                "extra": {"source": entry.get("source") or ""},
            }
        )
    return items[:100]


def fetch_tieba() -> list[dict]:
    data = get_json("https://tieba.baidu.com/hottopic/browse/topicList")
    topics = ((data.get("data") or {}).get("bang_topic") or {}).get("topic_list") or []
    items = []
    for entry in topics:
        title = (entry.get("topic_name") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": entry.get("topic_url") or "",
                "heat": int(entry.get("discuss_num") or 0),
                "extra": {
                    "abstract": (entry.get("topic_desc") or "")[:300],
                    "contentNum": entry.get("content_num") or 0,
                    "tag": entry.get("tag"),
                },
            }
        )
    return items


def fetch_juejin() -> list[dict]:
    data = get_json(
        "https://api.juejin.cn/content_api/v1/content/article_rank?category_id=1&type=hot&count=50"
    )
    items = []
    for entry in data.get("data", []):
        content = entry.get("content") or {}
        counter = entry.get("content_counter") or {}
        author = entry.get("author") or {}
        title = (content.get("title") or "").strip()
        cid = content.get("content_id")
        if not title or not cid:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://juejin.cn/post/{cid}",
                "heat": int(counter.get("view") or 0),
                "extra": {
                    "likes": counter.get("like") or 0,
                    "comments": counter.get("comment_count") or 0,
                    "author": author.get("name") or "",
                    "hotRank": counter.get("hot_rank") or 0,
                },
            }
        )
    return items


def fetch_v2ex() -> list[dict]:
    data = get_json("https://www.v2ex.com/api/topics/hot.json")
    items = []
    for entry in data:
        title = (entry.get("title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": entry.get("url") or "",
                "heat": int(entry.get("replies") or 0),
                "extra": {
                    "node": (entry.get("node") or {}).get("name") or "",
                    "author": (entry.get("member") or {}).get("username") or "",
                    "excerpt": strip_tags(entry.get("content") or "")[:200],
                },
            }
        )
    return items


def fetch_eastmoney() -> list[dict]:
    payload = {
        "appId": "appId01",
        "globalId": "786e4c21-70dc-435a-93bb-38",
        "marketType": "",
        "pageNo": 1,
        "pageSize": 30,
    }
    data = get_json(
        "https://emappdata.eastmoney.com/stockrank/getAllCurrentList",
        headers={"Content-Type": "application/json"},
        data=json.dumps(payload).encode(),
    )
    rows = data.get("data") or []

    # 人气榜只给代码，再批量补一次名称
    secids = []
    for row in rows:
        sc = (row.get("sc") or "").upper()
        secids.append(("1." if sc.startswith("SH") else "0.") + sc[2:])
    names: dict[str, str] = {}
    try:
        quote = get_json(
            "https://push2.eastmoney.com/api/qt/ulist.np/get?secids="
            + ",".join(secids)
            + "&fields=f12,f14&fltt=2"
        )
        for entry in (quote.get("data") or {}).get("diff", []):
            names[str(entry.get("f12"))] = entry.get("f14") or ""
    except Exception:
        names = {}

    items = []
    for row in rows:
        sc = (row.get("sc") or "").upper()
        code = sc[2:]
        if not code:
            continue
        name = names.get(code) or code
        items.append(
            {
                "rank": int(row.get("rk") or len(items) + 1),
                "title": name,
                "url": f"https://quote.eastmoney.com/{sc.lower()}.html",
                "extra": {"code": code},
            }
        )
    return items


def fetch_netease_music() -> list[dict]:
    data = get_json("https://music.163.com/api/playlist/detail?id=19723756")
    tracks = (data.get("result") or {}).get("tracks", [])
    items = []
    for entry in tracks:
        title = (entry.get("name") or "").strip()
        if not title:
            continue
        artists = "/".join(a.get("name", "") for a in entry.get("artists") or [])
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://music.163.com/song?id={entry.get('id')}",
                "heat": int(entry.get("popularity") or 0),
                "extra": {
                    "artists": artists,
                    "album": (entry.get("album") or {}).get("name") or "",
                },
            }
        )
        if len(items) >= 100:
            break
    return items


def fetch_bilibili_ranking() -> list[dict]:
    data = get_json("https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all")
    entries = (data.get("data") or {}).get("list", [])
    items = []
    for entry in entries:
        stat = entry.get("stat") or {}
        title = (entry.get("title") or "").strip()
        bvid = entry.get("bvid") or ""
        if not title or not bvid:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://www.bilibili.com/video/{bvid}",
                "heat": int(stat.get("view") or 0),
                "extra": {
                    "image": (entry.get("pic") or "").replace("http://", "https://"),
                    "nickname": (entry.get("owner") or {}).get("name") or "",
                    "views": stat.get("view") or 0,
                    "comments": stat.get("reply") or 0,
                    "likes": stat.get("like") or 0,
                },
            }
        )
    return items


def fetch_douban_movie() -> list[dict]:
    url = (
        "https://movie.douban.com/j/search_subjects?type=movie&tag="
        + urllib.parse.quote("热门")
        + "&sort=recommend&page_limit=20&page_start=0"
    )
    data = get_json(url)
    items = []
    for entry in data.get("subjects", []):
        title = (entry.get("title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": entry.get("url") or "",
                "extra": {
                    "rating": entry.get("rate") or "",
                    "image": entry.get("cover") or "",
                },
            }
        )
    return items


def fetch_zhihu_daily() -> list[dict]:
    data = None
    last_error: Exception | None = None
    # GitHub Actions runner 上 news-at.zhihu.com 偶尔 DNS 解析失败；daily.zhihu.com 同一接口做兜底
    for url in (
        "https://news-at.zhihu.com/api/4/news/latest",
        "https://daily.zhihu.com/api/4/news/latest",
    ):
        try:
            data = get_json(url)
            break
        except Exception as exc:
            last_error = exc
    if data is None:
        raise last_error if last_error else RuntimeError("zhihu daily failed")
    entries = list(data.get("stories") or []) + list(data.get("top_stories") or [])
    seen = set()
    items = []
    for entry in entries:
        title = (entry.get("title") or "").strip()
        story_id = entry.get("id")
        if not title or story_id is None or story_id in seen:
            continue
        seen.add(story_id)
        images = entry.get("images") or []
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": entry.get("url") or f"https://daily.zhihu.com/story/{story_id}",
                "extra": {
                    "hint": entry.get("hint") or "",
                    "image": images[0] if images else "",
                },
            }
        )
    return items


def fetch_qq_music() -> list[dict]:
    data = get_json(
        "https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg?topid=26&format=json&num=100"
    )
    items = []
    for entry in data.get("songlist", []):
        song = entry.get("data") or {}
        title = (song.get("songname") or "").strip()
        if not title:
            continue
        singers = "/".join(s.get("name", "") for s in song.get("singer") or [])
        mid = song.get("mid") or song.get("songmid") or ""
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://y.qq.com/n/ryqq/songDetail/{mid}" if mid else "",
                "extra": {"singer": singers, "album": song.get("albumname") or ""},
            }
        )
        if len(items) >= 100:
            break
    return items


def fetch_hupu() -> list[dict]:
    page = http_get("https://bbs.hupu.com/all-gambia").decode("utf-8", "replace")
    blocks = page.split('<div class="list-item-wrap">')[1:]
    items = []
    for block in blocks:
        match = re.search(
            r'href="/(\d+)\.html"[^>]*>.*?<span class="t-title">(.*?)</span>', block, re.S
        )
        if not match:
            continue
        title = html.unescape(strip_tags(match.group(2))).strip()
        if not title:
            continue
        lights = re.search(r'<span class="t-lights">([\d,]+)亮</span>', block)
        replies = re.search(r'<span class="t-replies">([\d,]+)回复</span>', block)
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://bbs.hupu.com/{match.group(1)}.html",
                "heat": int(lights.group(1).replace(",", "")) if lights else 0,
                "extra": {"replies": int(replies.group(1).replace(",", "")) if replies else 0},
            }
        )
    return items[:50]


def fetch_smzdm() -> list[dict]:
    page = http_get("https://post.smzdm.com/hot_1/").decode("utf-8", "replace")
    chunks = re.findall(r'onclick="([^"]*article_title[^"]*)"', page)
    items = []
    seen = set()
    for chunk in chunks:
        title_match = re.search(r"'article_title':'([^']+)'", chunk)
        link_match = re.search(r"'jump_link':'([^']+)'", chunk)
        if not title_match or not link_match:
            continue
        title = html.unescape(title_match.group(1)).strip()
        link = link_match.group(1).strip()
        if not title or not link or link in seen:
            continue
        seen.add(link)
        items.append({"rank": len(items) + 1, "title": title, "url": link, "extra": {}})
    return items[:50]


def fetch_ithome() -> list[dict]:
    page = http_get("https://www.ithome.com/").decode("utf-8", "replace")
    block_match = re.search(r'<ul class="bd order sel" id="d-1">(.*?)</ul>', page, re.S)
    if not block_match:
        raise RuntimeError("ithome ranking block not found")
    pairs = re.findall(r'<li><a title="([^"]+)"[^>]*href="([^"]+)"', block_match.group(1))
    items = []
    for title, link in pairs:
        title = html.unescape(title).strip()
        if title:
            items.append({"rank": len(items) + 1, "title": title, "url": link, "extra": {}})
    return items


def fetch_thepaper() -> list[dict]:
    data = get_json("https://cache.thepaper.cn/contentapi/wwwIndex/rightSidebar")
    entries = (data.get("data") or {}).get("hotNews", [])
    items = []
    for entry in entries:
        title = (entry.get("name") or "").strip()
        cid = entry.get("contId") or ""
        if not title or not cid:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": entry.get("link") or f"https://www.thepaper.cn/newsDetail_forward_{cid}",
                "heat": int(entry.get("praiseTimes") or 0),
                "extra": {"interactions": entry.get("interactionNum") or "0"},
            }
        )
    return items


def fetch_cls() -> list[dict]:
    page = http_get("https://www.cls.cn/").decode("utf-8", "replace")
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not match:
        raise RuntimeError("cls NEXT_DATA not found")
    data = json.loads(match.group(1))
    entries = data["props"]["pageProps"].get("hotArticleData", [])
    items = []
    for entry in entries:
        title = (entry.get("title") or "").strip()
        if not title:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://www.cls.cn/detail/{entry.get('id')}",
                "heat": int(entry.get("readNum") or 0),
                "extra": {
                    "brief": (entry.get("brief") or "").replace("\n", " ")[:200],
                    "author": entry.get("author") or "",
                },
            }
        )
    return items


# ---------------------------------------------------------------- 学术


def _xml_text(el: ET.Element, name: str) -> str:
    """按本地名取第一个后代元素的文本（兼容 RSS 1.0 / Atom 命名空间）。"""
    for child in el.iter():
        if child.tag.split("}")[-1] == name:
            return " ".join("".join(child.itertext()).split())
    return ""


def _xml_all(el: ET.Element, name: str) -> list[str]:
    out = []
    for child in el.iter():
        if child.tag.split("}")[-1] == name:
            text = " ".join("".join(child.itertext()).split())
            if text:
                out.append(text)
    return out


def fetch_arxiv() -> list[dict]:
    url = (
        "https://export.arxiv.org/api/query?search_query=cat:cs.AI"
        "&sortBy=submittedDate&sortOrder=descending&max_results=30"
    )
    root = ET.fromstring(http_get(url))
    ns = "{http://www.w3.org/2005/Atom}"
    items = []
    for entry in root.findall(ns + "entry"):
        title = " ".join((entry.findtext(ns + "title") or "").split())
        link = entry.findtext(ns + "id") or ""
        if not title or not link:
            continue
        authors = [a.findtext(ns + "name") or "" for a in entry.findall(ns + "author")]
        author_text = ", ".join(a for a in authors[:3] if a)
        if len(authors) > 3:
            author_text += " 等"
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": link,
                "extra": {
                    "authors": author_text,
                    "date": (entry.findtext(ns + "published") or "")[:10],
                    "abstract": " ".join((entry.findtext(ns + "summary") or "").split())[:300],
                },
            }
        )
    return items


def _fetch_biorxiv(server: str) -> list[dict]:
    today = datetime.now(BJT).date()
    start = today - timedelta(days=3)
    url = f"https://api.{server}.org/details/{server}/{start.isoformat()}/{today.isoformat()}"
    data = get_json(url)
    items = []
    for entry in data.get("collection", []):
        title = " ".join((entry.get("title") or "").split())
        doi = (entry.get("doi") or "").strip()
        if not title or not doi:
            continue
        authors = [a.strip() for a in (entry.get("authors") or "").split(";") if a.strip()]
        author_text = ", ".join(authors[:3])
        if len(authors) > 3:
            author_text += " 等"
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://doi.org/{doi}",
                "extra": {
                    "authors": author_text,
                    "date": entry.get("date") or "",
                    "category": entry.get("category") or "",
                    "abstract": " ".join((entry.get("abstract") or "").split())[:300],
                },
            }
        )
    return items


def fetch_biorxiv() -> list[dict]:
    return _fetch_biorxiv("biorxiv")


def fetch_medrxiv() -> list[dict]:
    return _fetch_biorxiv("medrxiv")


def _fetch_journal_rss(url: str, journal: str) -> list[dict]:
    root = ET.fromstring(http_get(url))
    entries = [e for e in root.iter() if e.tag.split("}")[-1] == "item"]
    items = []
    for entry in entries[:40]:
        title = strip_tags(_xml_text(entry, "title")).strip()
        link = _xml_text(entry, "link")
        if not title or not link:
            continue
        creators = _xml_all(entry, "creator") or _xml_all(entry, "author")
        date = _xml_text(entry, "date") or _xml_text(entry, "pubDate")
        description = strip_tags(_xml_text(entry, "description") or _xml_text(entry, "encoded"))
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": link,
                "extra": {
                    "authors": ", ".join(creators[:3]),
                    "date": date[:10],
                    "journal": journal,
                    "abstract": " ".join(description.split())[:250],
                },
            }
        )
    return items


def fetch_nature() -> list[dict]:
    return _fetch_journal_rss("https://www.nature.com/nature.rss", "Nature")


def fetch_science() -> list[dict]:
    return _fetch_journal_rss(
        "https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=science", "Science"
    )


def fetch_pnas() -> list[dict]:
    return _fetch_journal_rss(
        "https://www.pnas.org/action/showFeed?type=etoc&feed=rss&jc=pnas", "PNAS"
    )


def fetch_nature_comms() -> list[dict]:
    return _fetch_journal_rss("https://www.nature.com/ncomms.rss", "Nature Communications")


def fetch_elife() -> list[dict]:
    return _fetch_journal_rss("https://elifesciences.org/rss/recent.xml", "eLife")


def fetch_pubmed_trending() -> list[dict]:
    page = http_get("https://pubmed.ncbi.nlm.nih.gov/trending/").decode("utf-8", "replace")
    anchors = re.findall(r"<a[^>]*docsum-title[^>]*>.*?</a>", page, re.S)
    items = []
    for anchor in anchors:
        href = re.search(r'href="([^"]+)"', anchor)
        text = re.search(r">(.*?)</a>", anchor, re.S)
        if not href or not text:
            continue
        title = " ".join(strip_tags(text.group(1)).split())
        if not title:
            continue
        link = href.group(1)
        if link.startswith("/"):
            link = "https://pubmed.ncbi.nlm.nih.gov" + link
        items.append({"rank": len(items) + 1, "title": title, "url": link, "extra": {}})
    return items[:20]


def fetch_openalex() -> list[dict]:
    today = datetime.now(BJT).date()
    start = today - timedelta(days=30)
    url = (
        "https://api.openalex.org/works?filter=from_publication_date:"
        + start.isoformat()
        + ",type:article&sort=cited_by_count:desc&per-page=25"
    )
    data = get_json(url)
    items = []
    for work in data.get("results", []):
        title = " ".join((work.get("display_name") or work.get("title") or "").split())
        if not title:
            continue
        location = work.get("primary_location") or {}
        source = location.get("source") or {}
        authors = [
            (a.get("author") or {}).get("display_name") or ""
            for a in work.get("authorships", [])
        ]
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": work.get("doi") or location.get("landing_page_url") or "",
                "heat": int(work.get("cited_by_count") or 0),
                "extra": {
                    "authors": ", ".join(a for a in authors[:3] if a),
                    "journal": source.get("display_name") or "",
                    "date": work.get("publication_date") or "",
                },
            }
        )
    return items


def fetch_crossref() -> list[dict]:
    today = datetime.now(BJT).date()
    start = today - timedelta(days=2)
    url = (
        "https://api.crossref.org/works?filter=from-pub-date:"
        + start.isoformat()
        + "&sort=created&order=desc&rows=30"
    )
    data = get_json(url)
    items = []
    for work in (data.get("message") or {}).get("items", []):
        titles = work.get("title") or []
        title = " ".join((titles[0] if titles else "").split())
        if not title:
            continue
        authors = []
        for a in work.get("author") or []:
            name = " ".join(x for x in [a.get("given"), a.get("family")] if x)
            if name:
                authors.append(name)
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": work.get("URL") or ("https://doi.org/" + (work.get("DOI") or "")),
                "extra": {
                    "authors": ", ".join(authors[:3]),
                    "journal": ((work.get("container-title") or [""])[0] or ""),
                    "date": ((work.get("created") or {}).get("date-time") or "")[:10],
                },
            }
        )
    return items


def fetch_chinaxiv() -> list[dict]:
    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=14)).strftime("%Y-%m-%dT00:00:00Z")
    end = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    url = (
        "https://global.chinaxiv.org/oaiapi/getdata?verb=ListRecords&metadataPrefix=oai_dc"
        "&source=chinaxiv&startTime=" + urllib.parse.quote(start) + "&endTime=" + urllib.parse.quote(end)
    )
    root = ET.fromstring(http_get(url))
    records = [e for e in root.iter() if e.tag.split("}")[-1] == "record"]
    items = []
    for record in records[:40]:
        title = _xml_text(record, "title")
        article_id = _xml_text(record, "article-id")
        if not title or not article_id:
            continue
        authors = _xml_all(record, "author")
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": f"https://www.chinaxiv.org/abs/{article_id}",
                "extra": {
                    "authors": ", ".join(authors[:3]),
                    "date": _xml_text(record, "date"),
                    "abstract": _xml_text(record, "abstract")[:250],
                },
            }
        )
    return items


def fetch_ncpssd() -> list[dict]:
    page = http_get("https://www.ncpssd.org/").decode("utf-8", "replace")
    marker = page.find('class="clr latest-list"')
    if marker < 0:
        marker = page.find("latest-list")
    block = page[marker : marker + 30000] if marker >= 0 else page
    matches = list(
        re.finditer(r"<a[^>]*onclick=\"openDetail\('([^']+)'\)\"[^>]*title='([^']*)'", block)
    )
    items = []
    for idx, match in enumerate(matches):
        path = html.unescape(match.group(1))
        title = html.unescape(match.group(2)).strip()
        if not title:
            continue
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(block)
        tail = block[match.end() : end]
        journal_match = re.search(r"<span>(.*?)</span>", tail, re.S)
        journal = strip_tags(journal_match.group(1)).strip() if journal_match else ""
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": "https://www.ncpssd.org" + path,
                "extra": {"journal": journal},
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
    "tencent-news": ("CN", fetch_tencent_news),
    "netease-news": ("CN", fetch_netease_news),
    "tieba": ("CN", fetch_tieba),
    "juejin": ("CN", fetch_juejin),
    "v2ex": ("CN", fetch_v2ex),
    "eastmoney": ("CN", fetch_eastmoney),
    "netease-music": ("CN", fetch_netease_music),
    "bilibili-ranking": ("CN", fetch_bilibili_ranking),
    "douban-movie": ("CN", fetch_douban_movie),
    "zhihu-daily": ("CN", fetch_zhihu_daily),
    "qq-music": ("CN", fetch_qq_music),
    "hupu": ("CN", fetch_hupu),
    "smzdm": ("CN", fetch_smzdm),
    "ithome": ("CN", fetch_ithome),
    "thepaper": ("CN", fetch_thepaper),
    "cls": ("CN", fetch_cls),
    "arxiv": ("INTL", fetch_arxiv),
    "biorxiv": ("INTL", fetch_biorxiv),
    "medrxiv": ("INTL", fetch_medrxiv),
    "nature": ("INTL", fetch_nature),
    "science": ("INTL", fetch_science),
    "pnas": ("INTL", fetch_pnas),
    "nature-comms": ("INTL", fetch_nature_comms),
    "elife": ("INTL", fetch_elife),
    "pubmed-trending": ("INTL", fetch_pubmed_trending),
    "openalex": ("INTL", fetch_openalex),
    "crossref": ("INTL", fetch_crossref),
    "chinaxiv": ("INTL", fetch_chinaxiv),
    "ncpssd": ("INTL", fetch_ncpssd),
}


FEED_META = {
    key: value
    for key, value in json.loads((ROOT / "sources.json").read_text(encoding="utf-8")).items()
    if value.get("group") in ("media", "finance", "sports", "security") and value.get("feed")
}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _element_text(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def fetch_media(source: str) -> list[dict]:
    """通用 RSS 2.0 / Atom / RDF 解析：只取标题、链接、发布时间与栏目。"""
    meta = FEED_META[source]
    root = ET.fromstring(http_get(meta["feed"]))
    entries = [element for element in root.iter() if _local(element.tag) in ("item", "entry")]
    items: list[dict] = []
    seen: set[str] = set()
    limit = int(meta.get("limit", 20))
    for entry in entries:
        title = ""
        link = ""
        published = ""
        section = ""
        for child in entry:
            name = _local(child.tag)
            if name == "title" and not title:
                title = _element_text(child)
            elif name == "link":
                link = (child.text or "").strip() or (child.attrib.get("href") or "").strip()
            elif name in ("pubDate", "published", "updated", "date") and not published:
                published = (child.text or "").strip()
            elif name == "category" and not section:
                section = _element_text(child)
        title = strip_tags(html.unescape(title))
        if not title or title in seen:
            continue
        if not link:
            for child in entry:
                if _local(child.tag) in ("guid", "id"):
                    link = (child.text or "").strip()
                    break
        if not link:
            continue
        seen.add(title)
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": link,
                "heat": "",
                "extra": {"section": section, "published": published},
            }
        )
        if len(items) >= limit:
            break
    if not items:
        raise RuntimeError("empty feed")
    return items


for _source, _meta in FEED_META.items():
    ADAPTERS[_source] = (_meta.get("dir", "INTL"), (lambda sid=_source: fetch_media(sid)))


FINANCE_JSON_SOURCES: dict[str, str] = {
    "sina-finance": "CN",
    "wallstreetcn": "CN",
    "sina-quotes": "CN",
    "treasury": "INTL",
    "worldbank": "INTL",
    "coingecko": "INTL",
}

SINA_QUOTES = [
    ("sh000001", "上证指数", "点", "a"),
    ("sz399001", "深证成指", "点", "a"),
    ("sz399006", "创业板指", "点", "a"),
    ("hkHSI", "恒生指数", "点", "hk"),
    ("int_dji", "道琼斯", "点", "int"),
    ("int_nasdaq", "纳斯达克", "点", "int"),
    ("int_sp500", "标普 500", "点", "int"),
    ("fx_susdcny", "美元/人民币", "", "fx"),
    ("hf_GC", "COMEX 黄金", "美元/盎司", "hf"),
    ("hf_CL", "NYMEX 原油", "美元/桶", "hf"),
]


def _num(value: str) -> float:
    try:
        return float((value or "").replace(",", ""))
    except ValueError:
        return 0.0


def _fmt_money(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}"


def _pct_text(current: float, previous: float) -> str:
    if not previous:
        return ""
    change = (current - previous) / previous * 100
    return f"{change:+.2f}%"


def fetch_sina_finance() -> list[dict]:
    data = get_json("https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=2516&k=&num=20&page=1")
    rows = data.get("result", {}).get("data", [])
    items: list[dict] = []
    for row in rows:
        title = (row.get("title") or "").strip()
        url = (row.get("url") or "").strip()
        if not title or not url:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": url,
                "heat": "",
                "extra": {"published": row.get("intime") or "", "source": row.get("media_name") or "新浪财经"},
            }
        )
        if len(items) >= 20:
            break
    if not items:
        raise RuntimeError("empty result")
    return items


def fetch_wallstreetcn() -> list[dict]:
    data = get_json("https://api-one-wscn.awtmt.com/apiv1/content/lives?channel=global-channel&limit=20")
    rows = data.get("data", {}).get("items", [])
    items: list[dict] = []
    for row in rows:
        title = (row.get("title") or "").strip()
        if not title:
            title = " ".join((row.get("content_text") or "").split())[:80]
        url = (row.get("uri") or "").strip()
        if not title or not url:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": url,
                "heat": "",
                "extra": {"published": row.get("display_time") or "", "source": "华尔街见闻"},
            }
        )
        if len(items) >= 20:
            break
    if not items:
        raise RuntimeError("empty result")
    return items


def _parse_sina_quote(code: str, kind: str, text: str) -> tuple[str, float, str, str] | None:
    parts = [piece.strip() for piece in text.split(",")]
    if len(parts) < 4:
        return None
    if kind == "a":
        name, current, previous = parts[0], _num(parts[3]), _num(parts[2])
        stamp = f"{parts[30]} {parts[31]}" if len(parts) > 31 else ""
        return name, current, _pct_text(current, previous), stamp
    if kind == "hk":
        name, current, pct = parts[1], _num(parts[6]), _num(parts[8])
        stamp = f"{parts[17]} {parts[18]}" if len(parts) > 18 else ""
        return name, current, f"{pct:+.2f}%" if pct else "", stamp
    if kind == "int":
        name, current, pct = parts[0], _num(parts[1]), _num(parts[3])
        return name, current, f"{pct:+.2f}%", ""
    if kind == "fx":
        name, current, pct = parts[9], _num(parts[8]), _num(parts[10])
        return name, current, f"{pct:+.2f}%", parts[0]
    if kind == "hf":
        name, current, previous = parts[13], _num(parts[0]), _num(parts[3])
        stamp = f"{parts[12]} {parts[6]}" if len(parts) > 12 else ""
        return name, current, _pct_text(current, previous), stamp
    return None


def fetch_sina_quotes() -> list[dict]:
    codes = ",".join(code for code, _, _, _ in SINA_QUOTES)
    raw = http_get(
        "https://hq.sinajs.cn/list=" + codes,
        headers={"Referer": "https://finance.sina.com.cn/"},
    )
    lines = raw.decode("gbk", "replace").splitlines()
    mapping = {code: (label, unit, kind) for code, label, unit, kind in SINA_QUOTES}
    items: list[dict] = []
    for line in lines:
        if '="' not in line:
            continue
        head, body = line.split('="', 1)
        code = head.replace("var hq_str_", "").strip()
        if code not in mapping:
            continue
        label, unit, kind = mapping[code]
        parsed = _parse_sina_quote(code, kind, body.split('"')[0])
        if not parsed:
            continue
        _, current, pct, stamp = parsed
        digits = 4 if kind == "fx" else 2
        items.append(
            {
                "rank": len(items) + 1,
                "title": label,
                "url": "https://finance.sina.com.cn/",
                "heat": "",
                "extra": {
                    "value": _fmt_money(current, digits),
                    "change": pct,
                    "time": stamp,
                    "unit": unit,
                },
            }
        )
    if not items:
        raise RuntimeError("empty result")
    return items


def fetch_treasury() -> list[dict]:
    url = (
        "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
        "daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve"
        "&field_tdr_date_value=2026&page&_format=csv"
    )
    raw = http_get(url, headers={"User-Agent": UA})
    rows = list(csv.reader(raw.decode("utf-8", "replace").splitlines()))
    if len(rows) < 2:
        raise RuntimeError("empty treasury csv")
    header, latest = rows[0], rows[1]
    previous = rows[2] if len(rows) > 2 else None
    wanted = [("10 Yr", "10Y 美债收益率"), ("2 Yr", "2Y 美债收益率"), ("30 Yr", "30Y 美债收益率")]
    items: list[dict] = []
    for column, label in wanted:
        if column not in header:
            continue
        index = header.index(column)
        try:
            value = float(latest[index])
        except (ValueError, IndexError):
            continue
        change = ""
        if previous:
            try:
                delta = (value - float(previous[index])) * 100
                change = f"{delta:+.0f}bp"
            except (ValueError, IndexError):
                change = ""
        items.append(
            {
                "rank": len(items) + 1,
                "title": label,
                "url": "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve",
                "heat": "",
                "extra": {"value": f"{value:.2f}%", "change": change, "time": latest[0], "unit": "%"},
            }
        )
    if not items:
        raise RuntimeError("empty result")
    return items


def fetch_worldbank() -> list[dict]:
    indicators = [
        ("NY.GDP.MKTP.CD", "中国 GDP", "万亿美元", 1e12, 2),
        ("SP.POP.TOTL", "中国人口", "亿人", 1e8, 2),
        ("SL.UEM.TOTL.ZS", "中国失业率", "%", 1, 1),
    ]
    items: list[dict] = []
    for code, label, unit, scale, digits in indicators:
        data = get_json(
            f"https://api.worldbank.org/v2/country/CN/indicator/{code}?format=json&per_page=5"
        )
        if not isinstance(data, list) or len(data) < 2:
            continue
        row = next((entry for entry in data[1] if entry.get("value") is not None), None)
        if not row:
            continue
        value = row["value"] / scale
        items.append(
            {
                "rank": len(items) + 1,
                "title": label,
                "url": f"https://data.worldbank.org/indicator/{code}?locations=CN",
                "heat": "",
                "extra": {"value": _fmt_money(value, digits), "change": "", "time": row.get("date", ""), "unit": unit},
            }
        )
    if not items:
        raise RuntimeError("empty result")
    return items


def fetch_coingecko() -> list[dict]:
    data = get_json(
        "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum&vs_currencies=usd&include_24hr_change=true"
    )
    labels = [("bitcoin", "BTC"), ("ethereum", "ETH")]
    items: list[dict] = []
    for coin, label in labels:
        entry = data.get(coin)
        if not entry:
            continue
        price = _num(str(entry.get("usd", "")))
        change = entry.get("usd_24h_change")
        items.append(
            {
                "rank": len(items) + 1,
                "title": label,
                "url": f"https://www.coingecko.com/en/coins/{coin}",
                "heat": "",
                "extra": {
                    "value": f"${_fmt_money(price, 0)}",
                    "change": f"{change:+.2f}%" if isinstance(change, (int, float)) else "",
                    "time": "",
                    "unit": "",
                },
            }
        )
    if not items:
        raise RuntimeError("empty result")
    return items


ADAPTERS.update(
    {
        "sina-finance": ("CN", fetch_sina_finance),
        "wallstreetcn": ("CN", fetch_wallstreetcn),
        "sina-quotes": ("CN", fetch_sina_quotes),
        "treasury": ("INTL", fetch_treasury),
        "worldbank": ("INTL", fetch_worldbank),
        "coingecko": ("INTL", fetch_coingecko),
    }
)

def fetch_gov_policy() -> list[dict]:
    url = (
        "https://sousuo.www.gov.cn/search-gov/data?t=zhengcelibrary_gw&q=&timetype=timeqb"
        "&mintime=&maxtime=&sort=pubtime&sortType=1&searchfield=title&p=1&n=20&type=gwyzcwjk"
    )
    data = get_json(url)
    rows = data.get("searchVO", {}).get("listVO", [])
    items: list[dict] = []
    for row in rows:
        title = (row.get("title") or "").strip()
        link = (row.get("url") or "").strip()
        if not title or not link:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": link,
                "heat": "",
                "extra": {
                    "organ": row.get("puborg") or "",
                    "docNo": row.get("pcode") or "",
                    "date": row.get("pubtimeStr") or "",
                },
            }
        )
        if len(items) >= 20:
            break
    if not items:
        raise RuntimeError("empty result")
    return items


def fetch_nmc_alarm() -> list[dict]:
    data = get_json(
        "http://www.nmc.cn/rest/findAlarm?pageNo=1&pageSize=20&signaltype=&signallevel=&province="
    )
    rows = (data.get("data") or {}).get("provinceAlarms") or []
    items: list[dict] = []
    for row in rows:
        title = (row.get("title") or "").strip()
        if not title:
            continue
        link = row.get("url") or ""
        if link.startswith("/"):
            link = "http://www.nmc.cn" + link
        items.append(
            {
                "rank": len(items) + 1,
                "title": title,
                "url": link,
                "heat": "",
                "extra": {"time": row.get("issuetime") or ""},
            }
        )
        if len(items) >= 20:
            break
    if not items:
        raise RuntimeError("empty result")
    return items


def fetch_sports_scores() -> list[dict]:
    leagues = [
        ("4328", "英超"),
        ("4335", "西甲"),
        ("4332", "意甲"),
        ("4331", "德甲"),
        ("4334", "法甲"),
        ("4387", "NBA"),
    ]
    seen: set[str] = set()
    events: list[dict] = []
    for league_id, league_name in leagues:
        for endpoint in ("eventspastleague.php", "eventsnextleague.php"):
            try:
                data = get_json(f"https://www.thesportsdb.com/api/v1/json/123/{endpoint}?id={league_id}")
            except Exception:
                continue
            for row in data.get("events") or []:
                event_id = str(row.get("idEvent") or "")
                if not event_id or event_id in seen:
                    continue
                seen.add(event_id)
                events.append(
                    {
                        "id": event_id,
                        "title": row.get("strEvent") or "",
                        "league": league_name,
                        "home": row.get("strHomeTeam") or "",
                        "away": row.get("strAwayTeam") or "",
                        "homeScore": row.get("intHomeScore"),
                        "awayScore": row.get("intAwayScore"),
                        "status": row.get("strStatus") or "",
                        "date": row.get("dateEvent") or "",
                        "time": row.get("strTime") or "",
                    }
                )
    events.sort(key=lambda item: (item["date"], item["time"]))
    items: list[dict] = []
    for event in events[:12]:
        items.append(
            {
                "rank": len(items) + 1,
                "title": event["title"],
                "url": f"https://www.thesportsdb.com/event/{event['id']}",
                "heat": "",
                "extra": {
                    "league": event["league"],
                    "home": event["home"],
                    "away": event["away"],
                    "homeScore": event["homeScore"],
                    "awayScore": event["awayScore"],
                    "status": event["status"],
                    "date": event["date"],
                    "time": event["time"],
                },
            }
        )
    if not items:
        raise RuntimeError("empty result")
    return items


ADAPTERS.update(
    {
        "gov-policy": ("CN", fetch_gov_policy),
        "sports-scores": ("INTL", fetch_sports_scores),
        "nmc-alarm": ("CN", fetch_nmc_alarm),
    }
)

def fetch_cisa_kev() -> list[dict]:
    data = get_json(
        "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    )
    rows = data.get("vulnerabilities") or []
    rows = sorted(rows, key=lambda row: row.get("dateAdded") or "", reverse=True)
    items: list[dict] = []
    for row in rows[:20]:
        cve = (row.get("cveID") or "").strip()
        name = (row.get("vulnerabilityName") or "").strip()
        if not cve or not name:
            continue
        items.append(
            {
                "rank": len(items) + 1,
                "title": f"{cve} · {name}",
                "url": f"https://nvd.nist.gov/vuln/detail/{cve}",
                "heat": "",
                "extra": {
                    "cve": cve,
                    "vendor": row.get("vendorProject") or "",
                    "product": row.get("product") or "",
                    "dateAdded": row.get("dateAdded") or "",
                    "dueDate": row.get("dueDate") or "",
                    "ransomware": row.get("knownRansomwareCampaignUse") or "",
                },
            }
        )
    if not items:
        raise RuntimeError("empty KEV catalog")
    return items


ADAPTERS.update({"cisa-kev": ("INTL", fetch_cisa_kev)})

def fetch_nvd_critical() -> list[dict]:
    today = datetime.now(BJT).date()
    items: list[dict] = []
    for days in (7, 30):
        start = today - timedelta(days=days)
        url = (
            "https://services.nvd.nist.gov/rest/json/cves/2.0"
            f"?pubStartDate={start.isoformat()}T00:00:00.000"
            f"&pubEndDate={today.isoformat()}T23:59:59.999"
            "&cvssV3Severity=CRITICAL&resultsPerPage=200"
        )
        try:
            data = get_json(url, headers={"Accept": "application/json"})
        except Exception:
            continue
        rows = data.get("vulnerabilities") or []
        for row in rows:
            cve = row.get("cve") or {}
            cid = (cve.get("id") or "").strip()
            desc = next(
                (d.get("value") or "" for d in cve.get("descriptions", []) if d.get("lang") == "en"),
                "",
            )
            desc = " ".join(desc.split())
            if not cid or not desc:
                continue
            metrics = cve.get("metrics") or {}
            score = ""
            for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
                arr = metrics.get(key) or []
                if arr:
                    score = str((arr[0].get("cvssData") or {}).get("baseScore") or "")
                    break
            items.append(
                {
                    "rank": 0,
                    "title": f"{cid} · {desc[:140]}",
                    "url": f"https://nvd.nist.gov/vuln/detail/{cid}",
                    "heat": "",
                    "extra": {
                        "cve": cid,
                        "severity": "CRITICAL",
                        "cvss": score,
                        "dateAdded": (cve.get("published") or "")[:10],
                        "vendor": "",
                        "product": "",
                    },
                }
            )
        if items:
            break
    if not items:
        raise RuntimeError("empty result")
    items.sort(key=lambda item: item["extra"].get("dateAdded") or "", reverse=True)
    items = items[:20]
    for index, item in enumerate(items, 1):
        item["rank"] = index
    return items


def fetch_github_advisories() -> list[dict]:
    data = get_json(
        "https://api.github.com/advisories?per_page=20",
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if not isinstance(data, list) or not data:
        raise RuntimeError("empty result")
    items: list[dict] = []
    for row in data[:20]:
        ghsa = (row.get("ghsa_id") or "").strip()
        summary = " ".join((row.get("summary") or "").split())
        if not ghsa or not summary:
            continue
        vulns = row.get("vulnerabilities") or []
        package = (vulns[0].get("package") or {}) if vulns else {}
        cve = (row.get("cve_id") or ghsa).strip()
        items.append(
            {
                "rank": len(items) + 1,
                "title": f"{cve} · {summary}",
                "url": row.get("html_url") or f"https://github.com/advisories/{ghsa}",
                "heat": "",
                "extra": {
                    "cve": cve,
                    "severity": (row.get("severity") or "").upper(),
                    "vendor": package.get("ecosystem") or "",
                    "product": package.get("name") or "",
                    "dateAdded": (row.get("published_at") or "")[:10],
                },
            }
        )
    if not items:
        raise RuntimeError("empty result")
    return items


ADAPTERS.update(
    {
        "nvd": ("INTL", fetch_nvd_critical),
        "github-advisories": ("INTL", fetch_github_advisories),
    }
)

DAILY_SOURCES = set(FEED_META) | set(FINANCE_JSON_SOURCES) | {
    "sports-scores",
    "gov-policy",
    "cisa-kev",
    "nvd",
    "github-advisories",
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
    parser.add_argument("--force", action="store_true", help="媒体源也重新抓取（忽略当天已抓过）")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    now = datetime.now(BJT)
    ok = 0
    failed = 0

    for source, (region, fetch) in ADAPTERS.items():
        if only and source not in only:
            continue
        if source in DAILY_SOURCES and not args.force:
            today_dir = root / "News" / region / f"{now:%Y}" / f"{now:%m%d}"
            if today_dir.exists() and any(today_dir.glob(f"{source}.*.csv")):
                print(f"[skip] {source}: 今天已抓取", flush=True)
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