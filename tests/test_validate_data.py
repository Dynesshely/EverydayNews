import json
from urllib.parse import quote


def baidu_item(rank, title):
    return {
        "platform": "baidu",
        "version": "v2",
        "rank": rank,
        "title": title,
        "url": "https://m.baidu.com/s?word=" + quote(title) + "&sa=fyb_news",
        "tag": "",
        "isTop": False,
        "heatType": "NORMAL",
    }


def test_check_items_pass(validator, bi):
    items = [baidu_item(rank, f"新闻{rank}") for rank in range(1, 22)]
    errors, warnings = validator.check_items(bi, "baidu", items, "case")
    assert errors == []


def test_check_items_too_few_rows(validator, bi):
    items = [baidu_item(1, "只有一条")]
    errors, _ = validator.check_items(bi, "baidu", items, "case")
    assert any("条数" in error for error in errors)


def test_check_items_empty_title_and_bad_scheme(validator, bi):
    items = [baidu_item(rank, f"新闻{rank}") for rank in range(1, 22)]
    items[0]["title"] = " "
    items[1]["url"] = "javascript:void(0);"
    errors, _ = validator.check_items(bi, "baidu", items, "case")
    assert any("标题为空" in error for error in errors)
    assert any("非 http" in error for error in errors)


def test_check_items_link_mismatch(validator, bi):
    items = [baidu_item(rank, f"新闻{rank}") for rank in range(1, 22)]
    for item in items[:10]:
        item["url"] = "https://m.baidu.com/s?word=" + quote("完全无关的链接")
    errors, _ = validator.check_items(bi, "baidu", items, "case")
    assert any("一致率" in error for error in errors)


def test_validate_data_dir_pass(validator, bi, tmp_path):
    data = tmp_path / "data"
    (data / "day").mkdir(parents=True)
    (data / "index.json").write_text(
        json.dumps({"days": {"20261220": {"baidu": [494]}}}), encoding="utf-8"
    )
    (data / "meta.json").write_text(
        json.dumps({"dateRange": ["20261220", "20261220"], "totalDays": 1}), encoding="utf-8"
    )
    items = [baidu_item(rank, f"新闻{rank}") for rank in range(1, 22)]
    (data / "day" / "20261220-baidu.json").write_text(
        json.dumps(
            {
                "date": "20261220",
                "platform": "baidu",
                "snapshots": [{"minutes": 494, "captureTime": "08:14", "items": items}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    errors, warnings = validator.validate_data_dir(bi, data)
    assert errors == []
    assert any("没有 weibo" in warning for warning in warnings)


def test_validate_data_dir_detects_broken_day(validator, bi, tmp_path):
    data = tmp_path / "data"
    (data / "day").mkdir(parents=True)
    (data / "index.json").write_text(
        json.dumps({"days": {"20261220": {"baidu": [494]}}}), encoding="utf-8"
    )
    (data / "meta.json").write_text(
        json.dumps({"dateRange": ["20261220", "20261220"], "totalDays": 2}), encoding="utf-8"
    )
    (data / "day" / "20261220-baidu.json").write_text(
        json.dumps(
            {
                "date": "20261220",
                "platform": "baidu",
                "snapshots": [{"minutes": 494, "captureTime": "08:14", "items": [baidu_item(1, "仅一条")]}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    errors, _ = validator.validate_data_dir(bi, data)
    assert any("totalDays" in error for error in errors)
    assert any("条数" in error for error in errors)
