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
    suggest_keyword_labels,
)
from list_render import (
    build_forward_nodes,
    display_keyword,
    list_entries,
    paginate_entries,
    render_catalog_image,
    render_infos_catalog_pages,
    resolve_font_path,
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


def test_paginate_entries_splits_by_page_size():
    entries = [(f"k{i}", True) for i in range(301)]
    pages = paginate_entries(entries)
    assert [len(page) for page in pages] == [150, 150, 1]
    assert len(paginate_entries(entries[:150])) == 1
    assert paginate_entries([]) == [[]]


def test_render_infos_catalog_pages_splits_long_list():
    infos = [
        {
            "key": f"k{i}",
            "keywords": [f"模板{i}"],
            "params": {"min_images": i % 2},
        }
        for i in range(301)
    ]
    pages = render_infos_catalog_pages(infos)
    assert len(pages) == 3
    assert all(page[:8] == b"\x89PNG\r\n\x1a\n" for page in pages)


def test_build_forward_nodes_uses_bot_identity_and_base64_images():
    nodes = build_forward_nodes(12345, [b"\x89PNGone", b"\x89PNGtwo"])
    assert len(nodes) == 2
    assert all(node["type"] == "node" for node in nodes)
    assert all(node["data"]["uin"] == "12345" for node in nodes)
    assert all(node["data"]["name"] == "牛牛表情" for node in nodes)
    assert all("[CQ:image,file=base64://" in node["data"]["content"] for node in nodes)


def test_display_keyword_prefers_chinese_keyword():
    info = {"key": "pjsk", "keywords": ["pjsk", "世界计划"]}
    assert display_keyword(info) == "世界计划"
    assert display_keyword({"key": "ph", "keywords": ["ph", "pornhub"]}) == "ph"
    assert display_keyword({"key": "fallback"}) == "fallback"


def test_list_entries_puts_cjk_before_ascii():
    infos = [
        {"key": "google", "keywords": ["google"], "params": {"min_images": 0}},
        {"key": "pjsk", "keywords": ["pjsk", "世界计划"], "params": {"min_images": 1}},
        {"key": "kiss", "keywords": ["亲"], "params": {"min_images": 1}},
    ]
    entries = list_entries(infos)
    labels = [label for label, _ in entries]
    assert "世界计划" in labels
    assert "pjsk" not in labels
    assert labels[-1] == "google"
    assert labels[:2] == ["世界计划", "亲"]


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
    assert "没找到相关表情" in format_search_result([])


def test_format_search_labels():
    text = format_search_labels(["摸 / 摸摸", "亲"], total=2)
    assert "找到 2 个" in text
    assert "摸 / 摸摸" in text
    assert "亲" in text
    assert "发「牛牛表情 关键词」制作" in text


def test_format_search_labels_empty_echoes_query():
    text = format_search_labels([], total=0, query="奶蛙")
    assert "奶蛙" in text
    assert "牛牛表情列表" in text


def test_sanitize_intent_query_strips_self_and_noise():
    from handlers_format import sanitize_intent_query

    assert sanitize_intent_query("吃自己") == "吃"
    assert sanitize_intent_query("自己自己") == ""
    assert sanitize_intent_query("牛牛表情推荐 吃自己") == "吃"
    assert sanitize_intent_query("牛牛自己") == ""
    assert sanitize_intent_query("摸") == "摸"


def test_sanitize_intent_query_handles_plus_punctuation_and_placeholders():
    from handlers_format import sanitize_intent_query

    assert sanitize_intent_query("+白羽鸡+自己") == "白羽鸡"
    assert sanitize_intent_query("＋白羽鸡＋自己") == "白羽鸡"
    assert sanitize_intent_query("，对称") == "对称"
    assert sanitize_intent_query("牛牛表情搜索+关键词") == ""
    assert sanitize_intent_query("+ 关键词") == ""
    assert sanitize_intent_query("牛牛表情包 亲亲") == "亲亲"


def test_suggest_keyword_labels_finds_close_keywords():
    infos = [
        {"key": "pound", "keywords": ["导", "捣"]},
        {"key": "kiss", "keywords": ["亲", "亲亲"]},
        {"key": "petpet", "keywords": ["摸", "摸摸"]},
        {"key": "kaleidoscope", "keywords": ["万花筒"]},
        {"key": "thief", "keywords": ["切格瓦拉"]},
    ]
    assert suggest_keyword_labels(infos, "导一发") == ["导"]
    assert "亲" in suggest_keyword_labels(infos, "亲亲我")
    assert suggest_keyword_labels(infos, "窃格瓦拉") == ["切格瓦拉"]
    assert suggest_keyword_labels(infos, "千恋万花") == []
    assert suggest_keyword_labels(infos, "完全无关") == []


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
