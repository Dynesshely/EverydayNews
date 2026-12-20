#!/usr/bin/env python3
"""抓取结束后：找到本次产生的快照目录、校验、并暂存到 artifact 目录。

用法::

    python .github/scripts/collect_snapshot.py --news-root News/CN --staging artifact-staging

会在 GITHUB_OUTPUT 里写入 dir / staging / files，供后续步骤引用。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

# Windows runner 的默认控制台编码是 cp1252，直接 print 中文会 UnicodeEncodeError。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

PATTERN = "[0-9][0-9][0-9][0-9]/[0-9][0-9][0-9][0-9]"


def newest_snapshot_dir(news_root: Path) -> Path:
    candidates = [
        path
        for path in news_root.glob(PATTERN)
        if path.is_dir() and any(path.glob("*.csv"))
    ]
    if not candidates:
        raise SystemExit(f"{news_root} 下没有找到任何快照目录")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="collect snapshot into artifact staging dir")
    parser.add_argument("--news-root", default="News/CN")
    parser.add_argument("--staging", default="artifact-staging")
    args = parser.parse_args(argv)

    news_root = Path(args.news_root)
    snapshot_dir = newest_snapshot_dir(news_root)
    relative = snapshot_dir.relative_to(news_root)
    staging_root = Path(args.staging)
    target = staging_root / relative
    target.mkdir(parents=True, exist_ok=True)

    copied = []
    for source in sorted(snapshot_dir.iterdir()):
        if source.is_file() and source.suffix in {".csv", ".html"}:
            shutil.copy2(source, target / source.name)
            copied.append(source.name)

    if not any(name.endswith(".csv") for name in copied):
        raise SystemExit(f"{snapshot_dir} 里没有 CSV")

    outputs = {
        "dir": str(snapshot_dir),
        "relative": str(relative),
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
