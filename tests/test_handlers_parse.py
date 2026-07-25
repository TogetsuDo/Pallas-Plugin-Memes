from __future__ import annotations

from handlers_format import (
    format_info_text,
    format_keys_list,
    format_search_result,
    split_image_sources,
    strip_avatar_tokens,
)


def test_format_keys_list_truncates_with_hint():
    keys = [f"k{i}" for i in range(35)]
    text = format_keys_list(keys, limit=30)
    assert "k0" in text
    assert "k29" in text
    assert "k30" not in text.split("、")[0]
    assert "共 35 个" in text
    assert "牛牛表情搜索" in text


def test_format_keys_list_short_list():
    text = format_keys_list(["petpet", "kiss"], limit=30)
    assert text == "petpet、kiss\n共 2 个。"


def test_format_search_result_empty():
    assert format_search_result([]) == "未找到匹配模板。"


def test_format_search_result_limits():
    keys = [f"t{i}" for i in range(50)]
    text = format_search_result(keys, limit=40)
    assert "t39" in text
    assert "共 50 个" in text


def test_format_info_text():
    info = {
        "params": {
            "min_images": 1,
            "max_images": 1,
            "min_texts": 0,
            "max_texts": 999,
        },
        "keywords": ["摸", "摸摸"],
    }
    text = format_info_text("petpet", info)
    assert "模板：petpet" in text
    assert "图片：1–1" in text
    assert "文字：0–不限" in text
    assert "摸、摸摸" in text


def test_split_image_sources():
    sources = [
        ("img0", "https://example.com/a.png"),
        ("img1", b"\x89PNG"),
        ("img2", "opaque-file-id"),
    ]
    urls, blobs = split_image_sources(sources)
    assert urls == ["https://example.com/a.png"]
    assert blobs == [b"\x89PNG"]


def test_strip_avatar_tokens():
    assert strip_avatar_tokens(["自己", "你好", "自己"]) == ["你好"]
    assert strip_avatar_tokens(["摸鱼"]) == ["摸鱼"]
