#!/usr/bin/env python3
"""数据质量门禁。

两种模式：

* --data-dir：校验前端构建产物（build-web 用），只看最新一天；
* --news-dir：校验一份刚抓下来的 CSV 目录（merge 前用），只看条数与 URL 填充率。

退出码：有硬失败返回 1，否则 0。输出可直接进 GITHUB_STEP_SUMMARY。
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path

# Windows runner 的默认控制台编码是 cp1252，直接 print 中文会 UnicodeEncodeError。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

# Web/ 目录（本文件位于 Web/scripts/）
WEB_ROOT = Path(__file__).resolve().parent.parent
BUILD_INDEX = WEB_ROOT / "scripts" / "build-index.py"

PLATFORMS = ("baidu", "weibo", "bilibili")
SOURCES_PATH = WEB_ROOT.parent / "sources.json"
SOURCES = json.loads(SOURCES_PATH.read_text(encoding="utf-8")) if SOURCES_PATH.exists() else {}

# 单个快照的条数下限（一次抓取的条数）
MIN_ROWS = {"baidu": 20, "weibo": 20, "bilibili": 100}
# URL 非空率下限
MIN_URL_FILLED = {"baidu": 0.99, "weibo": 0.90, "bilibili": 1.0}
# URL 与标题一致率下限（bilibili 用 videoId 校验，不在此表）
MIN_URL_MATCH = {"baidu": 0.95, "weibo": 0.90}

_PLATFORM_KEYWORDS = (
    ("百度", "baidu"),
    ("微博", "weibo"),
    ("BiliBili", "bilibili"),
)


def load_build_index():
    """加载 build-index.py（文件名带连字符，只能按路径加载）。"""
    spec = importlib.util.spec_from_file_location("build_index", BUILD_INDEX)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 {BUILD_INDEX}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def platform_of(filename: str):
    stem = filename.split(".")[0]
    if stem in SOURCES:
        return stem
    for keyword, platform in _PLATFORM_KEYWORDS:
        if keyword in filename:
            return platform
    return None


def check_items(bi, platform: str, items, source: str, check_links: bool = True):
    """校验一个快照的归一化条目，返回 (errors, warnings)。"""
    errors = []
    warnings = []
    prefix = f"{source} [{platform}]"

    min_rows = MIN_ROWS.get(platform) or SOURCES.get(platform, {}).get("minRows", 5)
    if len(items) < min_rows:
        errors.append(f"{prefix} 条数 {len(items)} < 下限 {min_rows}")

    empty_titles = [i for i, item in enumerate(items) if not (item.get("title") or "").strip()]
    if empty_titles:
        errors.append(f"{prefix} 有 {len(empty_titles)} 条标题为空（行号 {empty_titles[:5]}）")

    urls = [(item.get("url") or "").strip() for item in items]
    filled = sum(1 for u in urls if u)
    if items:
        ratio = filled / len(items)
        min_filled = MIN_URL_FILLED.get(platform, 0.5)
        if ratio < min_filled:
            errors.append(f"{prefix} URL 非空率 {ratio:.1%} < 下限 {min_filled:.0%}")
        bad_scheme = [u for u in urls if u and not u.lower().startswith(("http://", "https://"))]
        if bad_scheme:
            errors.append(f"{prefix} 有 {len(bad_scheme)} 条非 http(s) 链接，例如 {bad_scheme[0][:60]}")

    if check_links and platform in MIN_URL_MATCH and items:
        matched = sum(
            1
            for item in items
            if (item.get("url") or "").strip()
            and bi.url_query_word(item["url"]) == bi.normalize_title(item.get("title", ""))
        )
        ratio = matched / len(items)
        if ratio < MIN_URL_MATCH[platform]:
            errors.append(
                f"{prefix} 链接与标题一致率 {ratio:.1%} < 下限 {MIN_URL_MATCH[platform]:.0%}"
            )

    if check_links and platform == "bilibili":
        broken = [
            item
            for item in items
            if not (item.get("url") or "").strip()
            or (item.get("videoId") or "") not in (item.get("url") or "")
        ]
        if broken:
            errors.append(f"{prefix} 有 {len(broken)} 条 B 站链接缺少 videoId")

    ranks = [item.get("rank") for item in items]
    if len(set(ranks)) != len(ranks):
        warnings.append(f"{prefix} rank 有重复：{sorted({r for r in ranks if ranks.count(r) > 1})[:5]}")

    return errors, warnings


def read_csv_header(path: Path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return next(csv.reader(handle), [])


def validate_news_dir(bi, news_dir: Path):
    """校验一份新抓的 CSV 目录。"""
    errors = []
    warnings = []
    if not news_dir.is_dir():
        return [f"{news_dir} 不存在或不是目录"], []

    files = sorted(news_dir.glob("*.csv"))
    if not files:
        return [f"{news_dir} 下没有 CSV"], []

    seen = set()
    for path in files:
        platform = platform_of(path.name)
        if platform is None:
            warnings.append(f"忽略未知平台文件：{path.name}")
            continue
        seen.add(platform)
        headers = read_csv_header(path)
        detected_platform, version = bi.detect_platform_and_version(headers, path.name)
        if detected_platform != platform:
            errors.append(f"{path.name} 平台判定不一致：文件名={platform} 表头={detected_platform}")
            continue
        rows = bi.parse_csv(path)
        items = bi.normalize_items(rows, detected_platform, version)
        item_errors, item_warnings = check_items(
            bi, platform, items, path.name, check_links=False
        )
        errors.extend(item_errors)
        warnings.extend(item_warnings)

    missing = [p for p in PLATFORMS if p not in seen]
    if missing:
        warnings.append(f"本次没有这些平台的数据：{', '.join(missing)}")

    return errors, warnings


def validate_data_dir(bi, data_dir: Path):
    """校验 build-index.py 的构建产物，只看最新一天。"""
    errors = []
    warnings = []
    index_path = data_dir / "index.json"
    meta_path = data_dir / "meta.json"
    if not index_path.is_file():
        return [f"缺少 {index_path}"], []
    index = json.loads(index_path.read_text(encoding="utf-8"))
    days = index.get("days") or {}
    if not days:
        return ["index.json 里没有任何日期"], []

    dates = sorted(days)
    latest = dates[-1]
    source = f"latest={latest}"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("totalDays") != len(days):
            errors.append(f"meta.totalDays={meta.get('totalDays')} 与 index 实际 {len(days)} 不一致")
        date_range = meta.get("dateRange") or []
        if date_range != [dates[0], latest]:
            errors.append(f"meta.dateRange={date_range} 与 index 实际 {[dates[0], latest]} 不一致")
    else:
        warnings.append("缺少 meta.json")

    present_platforms = []
    latest_platforms = sorted(days[latest])
    for platform in PLATFORMS:
        if platform not in days[latest]:
            warnings.append(f"{source} 没有 {platform} 的快照（可能是该平台抓取失败）")
    for platform in latest_platforms:
        present_platforms.append(platform)
        day_path = data_dir / "day" / f"{latest}-{platform}.json"
        if not day_path.is_file():
            errors.append(f"缺少 {day_path.name}")
            continue
        day = json.loads(day_path.read_text(encoding="utf-8"))
        snapshots = day.get("snapshots") or []
        if not snapshots:
            errors.append(f"{day_path.name} 没有任何快照")
            continue
        for snapshot in snapshots:
            label = f"{latest}-{platform} {snapshot.get('captureTime')}"
            item_errors, item_warnings = check_items(bi, platform, snapshot.get("items") or [], label)
            errors.extend(item_errors)
            warnings.extend(item_warnings)

    if not present_platforms:
        errors.append(f"{source} 三个平台都没有数据")

    return errors, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="validate EverydayNews dataset")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--data-dir", help="build-index.py 输出目录，例如 Web/public/data")
    group.add_argument("--news-dir", help="一份新抓的 CSV 目录，例如 News/CN/2026/1220")
    args = parser.parse_args(argv)

    bi = load_build_index()
    if args.data_dir:
        errors, warnings = validate_data_dir(bi, Path(args.data_dir).resolve())
        scope = f"data-dir {args.data_dir}"
    else:
        errors, warnings = validate_news_dir(bi, Path(args.news_dir).resolve())
        scope = f"news-dir {args.news_dir}"

    print(f"## 数据校验：{scope}")
    for warning in warnings:
        print(f"- [warn] {warning}")
    for error in errors:
        print(f"- [error] {error}")
    if not errors and not warnings:
        print("- 全部检查通过")
    print()
    print(f"结果：{'FAIL' if errors else 'PASS'}（{len(errors)} 个错误，{len(warnings)} 个警告）")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())