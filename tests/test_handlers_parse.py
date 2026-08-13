from __future__ import annotations

import list_render
from handlers_format import (
    format_info_text,
    format_infos_list_text,
    format_keys_list,
    format_search_labels,
    format_search_result,
    infos_by_key,
    labels_for_keys,
    primary_keyword,
    split_image_sources,
    strip_avatar_tokens,
)
from list_render import list_entries, render_catalog_image, resolve_font_path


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


def test_format_infos_list_text_uses_primary_keywords():
    infos = [
        {"key": "petpet", "keywords": ["摸", "摸摸"]},
        {"key": "kiss", "keywords": ["亲"]},
    ]
    text = format_infos_list_text(infos)
    assert "摸" in text
    assert "亲" in text
    assert "petpet" not in text
    assert "共 2 个" in text
    assert "牛牛表情" in text


def test_list_entries_sorted_with_image_flag():
    infos = [
        {"key": "kiss", "keywords": ["亲"], "params": {"min_images": 2}},
        {"key": "petpet", "keywords": ["摸"], "params": {"min_images": 1}},
        {"key": "5000choyen", "keywords": ["5000兆"], "params": {"min_images": 0}},
    ]
    entries = list_entries(infos)
    assert entries[0][0] == "5000兆"
    assert entries[0][1] is False
    assert ("摸", True) in entries
    assert ("亲", True) in entries


def test_render_catalog_image_returns_png():
    data = render_catalog_image([("摸", True), ("亲", True), ("5000兆", False)])
    assert data[:8] == b"\x89PNG\r\n\x1a\n"


def test_resolve_font_path_finds_existing_absolute_candidate(monkeypatch, tmp_path):
    fake = tmp_path / "msyh.ttc"
    fake.write_bytes(b"font")
    monkeypatch.setattr(list_render, "_FONT_CANDIDATES", (str(fake),))
    assert resolve_font_path() == fake


def test_render_catalog_image_falls_back_without_cjk_font(monkeypatch):
    monkeypatch.setattr(list_render, "_FONT_CANDIDATES", ("C:/Windows/Fonts/not-exist.ttc",))
    assert resolve_font_path() is None
    assert render_catalog_image([("摸", True), ("亲", True)]) is None


def test_labels_for_keys():
    by_key = infos_by_key([
        {"key": "petpet", "keywords": ["摸", "摸摸"]},
        {"key": "kiss", "keywords": ["亲", "亲亲"]},
    ])
    assert labels_for_keys(["petpet", "unknown"], by_key) == ["摸 / 摸摸", "unknown"]
    assert primary_keyword(by_key["kiss"]) == "亲"


def test_format_search_result_empty():
    assert format_search_result([]) == "没有找到相关表情！"


def test_format_search_labels():
    text = format_search_labels(["摸 / 摸摸", "亲"], total=2)
    assert "摸 / 摸摸" in text
    assert "亲" in text


def test_sanitize_intent_query_strips_self_and_noise():
    from handlers_format import sanitize_intent_query

    assert sanitize_intent_query("吃自己") == "吃"
    assert sanitize_intent_query("自己自己") == ""
    assert sanitize_intent_query("牛牛表情推荐 吃自己") == "吃"
    assert sanitize_intent_query("牛牛自己") == ""
    assert sanitize_intent_query("摸") == "摸"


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
            "default_texts": ["你好"],
        },
        "keywords": ["摸", "摸摸"],
        "tags": ["pet"],
    }
    text = format_info_text("petpet", info)
    assert "表情名：petpet" in text
    assert "需要图片数目：1" in text
    assert "需要文字数目：不限" in text
    assert '"摸"、"摸摸"' in text
    assert '标签："pet"' in text
    assert '默认文字：["你好"]' in text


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
    assert strip_avatar_tokens(["滚自己", "自己你好"]) == ["滚", "你好"]
