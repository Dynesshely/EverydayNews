import pytest


def test_collect_newest_snapshot(collector, tmp_path):
    news_root = tmp_path / "News/CN"
    day = news_root / "2026" / "1220"
    day.mkdir(parents=True)
    (day / "百度热搜榜.494.csv").write_text("a\n1\n", encoding="utf-8")
    (day / "百度热搜榜.494.html").write_text("<html></html>", encoding="utf-8")
    (day / "note.txt").write_text("x", encoding="utf-8")

    staging = tmp_path / ".artifact"
    assert collector.main(["--news-root", str(news_root), "--staging", str(staging)]) == 0

    staged = staging / "2026" / "1220"
    assert (staged / "百度热搜榜.494.csv").is_file()
    assert (staged / "百度热搜榜.494.html").is_file()
    assert not (staged / "note.txt").exists()


def test_collect_requires_csv(collector, tmp_path):
    news_root = tmp_path / "News/CN"
    day = news_root / "2026" / "1220"
    day.mkdir(parents=True)
    with pytest.raises(SystemExit):
        collector.main(["--news-root", str(news_root), "--staging", str(tmp_path / ".artifact")])
