import json


def _write_csv(path, text="col\n1\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_merge_copies_and_updates_status(merger, tmp_path, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    src = tmp_path / "artifacts"
    for artifact, stem, minutes in [
        ("data-baidu", "百度热搜榜", 494),
        ("data-weibo", "微博热搜榜", 495),
        ("data-bilibili", "BiliBili 热门视频", 493),
    ]:
        _write_csv(src / artifact / "2026" / "1220" / f"{stem}.{minutes}.csv")
        _write_csv(src / artifact / "2026" / "1220" / f"{stem}.{minutes}.html")
    # 无关文件应被忽略
    (src / "data-baidu" / "note.txt").write_text("x", encoding="utf-8")

    assert merger.main(["--repo", str(repo), "--src", str(src)]) == 0

    summary = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert summary["copied"] == 6
    assert summary["ignored"] == 0
    assert (repo / "News/CN/2026/1220/百度热搜榜.494.csv").is_file()
    assert (repo / "News/CN/2026/1220/微博热搜榜.495.html").is_file()

    status = json.loads((repo / "data-status.json").read_text(encoding="utf-8"))
    assert status["lastDate"] == "20261220"
    assert status["lastMinutes"] == {"baidu": 494, "bilibili": 493, "weibo": 495}
    assert status["lastCaptureAt"] == "2026-12-20T08:15:00+08:00"


def test_merge_is_idempotent(merger, tmp_path, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    src = tmp_path / "artifacts"
    _write_csv(src / "data-baidu" / "2026" / "1220" / "百度热搜榜.494.csv")
    merger.main(["--repo", str(repo), "--src", str(src)])
    capsys.readouterr()

    target = repo / "News/CN/2026/1220/百度热搜榜.494.csv"
    original = target.read_text(encoding="utf-8")
    target.write_text("local change\n", encoding="utf-8")

    assert merger.main(["--repo", str(repo), "--src", str(src)]) == 0
    summary = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert summary["copied"] == 0
    assert summary["skipped"] == 1
    assert target.read_text(encoding="utf-8") == "local change\n", "已存在的归档不得被覆盖"
    assert original != ""


def test_merge_without_artifacts(merger, tmp_path, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    assert merger.main(["--repo", str(repo), "--src", str(tmp_path / "missing")]) == 0
    summary = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert summary["copied"] == 0
    assert not (repo / "data-status.json").exists()

def test_merge_uses_max_minutes_per_platform(merger, tmp_path, capsys):
    """同一平台在多个 artifact 里出现旧快照时，lastMinutes 取最大（最新）的 minutes。"""
    repo = tmp_path / "repo"
    repo.mkdir()
    src = tmp_path / "artifacts"
    _write_csv(src / "data-baidu" / "2026" / "1220" / "百度热搜榜.985.csv")
    _write_csv(src / "data-weibo" / "2026" / "1220" / "百度热搜榜.494.csv")

    assert merger.main(["--repo", str(repo), "--src", str(src)]) == 0
    summary = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert summary["byPlatform"]["baidu"]["minutes"] == 985

    status = json.loads((repo / "data-status.json").read_text(encoding="utf-8"))
    assert status["lastMinutes"]["baidu"] == 985
    assert status["lastCaptureAt"] == "2026-12-20T16:25:00+08:00"
