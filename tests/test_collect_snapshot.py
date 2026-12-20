import pytest


def test_collect_keeps_only_latest_snapshot_for_platform(collector, tmp_path):
    news_root = tmp_path / "News/CN"
    day = news_root / "2026" / "1220"
    day.mkdir(parents=True)
    for name in [
        "百度热搜榜.11.csv",
        "百度热搜榜.11.html",
        "百度热搜榜.985.csv",
        "百度热搜榜.985.html",
        "微博热搜榜.13.csv",
    ]:
        (day / name).write_text("a\n1\n", encoding="utf-8")
    (day / "note.txt").write_text("x", encoding="utf-8")

    staging = tmp_path / "artifact-staging"
    assert collector.main(
        ["--news-root", str(news_root), "--staging", str(staging), "--platform", "baidu"]
    ) == 0

    staged = staging / "CN" / "2026" / "1220"
    assert sorted(p.name for p in staged.iterdir()) == ["百度热搜榜.985.csv", "百度热搜榜.985.html"]


def test_collect_requires_csv(collector, tmp_path):
    news_root = tmp_path / "News/CN"
    day = news_root / "2026" / "1220"
    day.mkdir(parents=True)
    (day / "微博热搜榜.13.csv").write_text("a\n1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        collector.main(
            ["--news-root", str(news_root), "--staging", str(tmp_path / "artifact-staging"), "--platform", "baidu"]
        )