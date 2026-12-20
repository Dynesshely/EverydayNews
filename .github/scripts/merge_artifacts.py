#!/usr/bin/env python3
"""把各 fetcher 上传的 artifact 合并进仓库，并更新 data-status.json。

artifact 目录约定（由 actions/upload-artifact 生成）::

    <src>/
      data-baidu/
        2026/1220/百度热搜榜.494.csv
      data-weibo/
        2026/1220/微博热搜榜.495.csv

合并规则：

* 只接受 YYYY/MMDD/文件名.分钟.(csv|html) 结构，其它文件忽略；
* 目标文件已存在则跳过（重复运行幂等，不覆盖历史归档）；
* 三个平台的捕获时间取最大值，写入 data-status.json。

用法::

    python .github/scripts/merge_artifacts.py --repo . --src artifacts --status data-status.json

stdout 输出一段 JSON 摘要，便于写进 GITHUB_STEP_SUMMARY。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Windows runner 的默认控制台编码是 cp1252，直接 print 中文会 UnicodeEncodeError。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

TZ_CN = timezone(timedelta(hours=8))

_SOURCES_FILE = Path(__file__).resolve().parents[2] / "sources.json"
try:
    SOURCES = json.loads(_SOURCES_FILE.read_text(encoding="utf-8"))
except (OSError, ValueError):
    SOURCES = {}
GENERIC_SOURCES = {key for key, meta in SOURCES.items() if not meta.get("legacy")}

# 文件名：<标题>.<当天分钟数>.csv，例如「百度热搜榜.494.csv」
_FILE_RE = re.compile(r"^(?P<stem>.+)\.(?P<minutes>\d{1,4})\.(?P<ext>csv|html)$")
_YEAR_RE = re.compile(r"^\d{4}$")
_MMDD_RE = re.compile(r"^\d{4}$")

# 文件名关键词 -> 平台标识
_PLATFORM_KEYWORDS = (
    ("百度", "baidu"),
    ("微博", "weibo"),
    ("BiliBili", "bilibili"),
)


def platform_of(filename: str) -> str | None:
    """按文件名判断平台；未知平台返回 None。"""
    stem = filename.split(".")[0]
    if stem in GENERIC_SOURCES:
        return stem
    for keyword, platform in _PLATFORM_KEYWORDS:
        if keyword in filename:
            return platform
    return None


def capture_time(year: int, mmdd: str, minutes: int) -> datetime:
    """把「年 + MMDD + 当天分钟数」还原成北京时间。"""
    month, day = int(mmdd[:2]), int(mmdd[2:])
    if not 0 <= minutes < 24 * 60:
        raise ValueError(f"分钟数越界: {minutes}")
    return datetime(year, month, day, minutes // 60, minutes % 60, tzinfo=TZ_CN)


def iter_candidates(src: Path):
    """遍历 artifact 目录，产出 (源文件, 相对路径, 正则匹配)；只认 YYYY/MMDD/file 结构。"""
    if not src.exists():
        return
    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        parts = path.relative_to(src).parts
        if len(parts) < 3:
            continue
        region = parts[-4] if len(parts) >= 4 and parts[-4] in ("CN", "INTL") else "CN"
        year, mmdd, filename = parts[-3], parts[-2], parts[-1]
        if not (_YEAR_RE.match(year) and _MMDD_RE.match(mmdd)):
            continue
        match = _FILE_RE.match(filename)
        if not match or platform_of(filename) is None:
            continue
        yield path, Path(region) / year / mmdd / filename, match


def load_status(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def merge_status(old: dict, captures: dict) -> dict:
    """captures: {(YYYYMMDD, platform): minutes} -> 新的 status 字典。"""
    if not captures:
        return old

    new_date = max(date for date, _ in captures)
    old_date = str(old.get("lastDate") or "")
    old_minutes = old.get("lastMinutes") if isinstance(old.get("lastMinutes"), dict) else {}

    # 只有同一日期才沿用旧的分平台记录；换成新日期就重置
    minutes = dict(old_minutes) if new_date == old_date else {}
    latest = None
    for (date, platform), value in captures.items():
        if date != new_date:
            continue
        minutes[platform] = max(minutes.get(platform, 0), value)
        moment = capture_time(int(date[:4]), date[4:], value)
        if latest is None or moment > latest:
            latest = moment

    status = dict(old)
    status["lastDate"] = new_date
    status["lastMinutes"] = {k: minutes[k] for k in sorted(minutes)}
    if latest is not None:
        status["lastCaptureAt"] = latest.isoformat()
    return status


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="merge fetcher artifacts into News/CN")
    parser.add_argument("--repo", required=True, help="仓库根目录")
    parser.add_argument("--src", default="artifacts", help="download-artifact 落盘的目录")
    parser.add_argument("--status", default="data-status.json", help="状态文件（相对仓库根）")
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    src = Path(args.src)
    if not src.is_absolute():
        src = (Path.cwd() / src).resolve()
    status_path = repo / args.status

    copied = []
    skipped = []
    ignored = []
    captures = {}

    for source, relative, match in iter_candidates(src):
        target = repo / "News" / relative
        platform = platform_of(relative.name)
        minutes = int(match.group("minutes"))
        try:
            moment = capture_time(int(relative.parts[1]), relative.parts[2], minutes)
        except ValueError:
            ignored.append(str(relative))
            continue
        if target.exists():
            skipped.append(str(relative))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            copied.append(str(relative))
        key = (moment.strftime("%Y%m%d"), platform)
        # 同一个平台可能有多份快照（旧文件也会被收集），必须取最大的分钟数而不是最后遍历到的
        captures[key] = max(captures.get(key, 0), minutes)

    status = load_status(status_path)
    new_status = merge_status(status, captures)
    if new_status != status:
        status_path.write_text(
            json.dumps(new_status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    by_platform = {}
    for (date, platform), minutes in sorted(captures.items()):
        by_platform[platform] = {"date": date, "minutes": minutes}

    summary = {
        "copied": len(copied),
        "skipped": len(skipped),
        "ignored": len(ignored),
        "byPlatform": by_platform,
        "lastCaptureAt": new_status.get("lastCaptureAt"),
        "copiedFiles": copied[:20],
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())