#!/usr/bin/env python3
"""抓取结束后：找到本次产生的快照、只挑出该平台最新的一份，暂存到 artifact 目录。

用法::

    python .github/scripts/collect_snapshot.py --news-root News/CN --staging artifact-staging --platform baidu

会在 GITHUB_OUTPUT 里写入 dir / staging / files，供后续步骤引用。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

# Windows runner 的默认控制台编码是 cp1252，直接 print 中文会 UnicodeEncodeError。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

PATTERN = "[0-9][0-9][0-9][0-9]/[0-9][0-9][0-9][0-9]"
PLATFORM_KEYWORDS = {"baidu": "百度", "weibo": "微博", "bilibili": "BiliBili"}
_MINUTES_RE = re.compile(r"\.(\d{1,4})\.(?:csv|html)$")


def newest_snapshot_dir(news_root: Path) -> Path:
    candidates = [
        path
        for path in news_root.glob(PATTERN)
        if path.is_dir() and any(path.glob("*.csv"))
    ]
    if not candidates:
        raise SystemExit(f"{news_root} 下没有找到任何快照目录")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def minutes_of(path: Path) -> int:
    match = _MINUTES_RE.search(path.name)
    return int(match.group(1)) if match else -1


def select_snapshot_files(snapshot_dir: Path, platform: str | None = None) -> list[Path]:
    """只要「该平台、minutes 最大」的那一份快照文件（csv + html）。

    目录里还留着历史快照，全部上传没有意义（还会让 merge 端把旧分钟数当成最新）。
    """
    files = [
        path
        for path in snapshot_dir.iterdir()
        if path.is_file() and path.suffix in {".csv", ".html"}
    ]
    if platform:
        keyword = PLATFORM_KEYWORDS.get(platform)
        if keyword is not None:
            files = [path for path in files if keyword in path.name]
        else:
            files = [path for path in files if path.name.startswith(platform + ".")]
    if not files:
        return []
    top = max(minutes_of(path) for path in files)
    if top < 0:
        return []
    return sorted(path for path in files if minutes_of(path) == top)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="collect snapshot into artifact staging dir")
    parser.add_argument("--news-root", default="News/CN")
    parser.add_argument("--staging", default="artifact-staging")
    parser.add_argument("--platform", default=None)
    args = parser.parse_args(argv)

    news_root = Path(args.news_root)
    snapshot_dir = newest_snapshot_dir(news_root)
    selected = select_snapshot_files(snapshot_dir, args.platform)
    if not any(path.suffix == ".csv" for path in selected):
        raise SystemExit(f"{snapshot_dir} 里没有 {args.platform or ''} 的 CSV")

    relative = snapshot_dir.relative_to(news_root)
    staging_root = Path(args.staging)
    region = news_root.name  # CN / INTL
    target = staging_root / region / relative
    target.mkdir(parents=True, exist_ok=True)

    copied = []
    for source in selected:
        shutil.copy2(source, target / source.name)
        copied.append(source.name)

    outputs = {
        "dir": str(snapshot_dir),
        "relative": str(relative),
        "region": region,
        "staging": str(staging_root),
        "files": str(len(copied)),
    }
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as handle:
            for key, value in outputs.items():
                handle.write(f"{key}={value}\n")

    print(json.dumps({"snapshotDir": str(snapshot_dir), "files": copied}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())