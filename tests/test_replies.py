from __future__ import annotations

from replies import (
    format_param_range,
    format_params_mismatch,
    format_recommend_no_match,
    format_search_no_result,
    format_unknown_template,
    short_query,
)


def test_format_param_range():
    assert format_param_range(2, 2) == "2"
    assert format_param_range(1, 3) == "1 ~ 3"
    assert format_param_range(0, 999) == "不限"
    assert format_param_range(2, 999) == "2+"


def test_format_params_mismatch_shows_gap_and_example():
    text = format_params_mismatch(
        {"min_images": 0, "max_images": 0, "min_texts": 2, "max_texts": 2},
        n_images=1,
        n_texts=1,
        label="举牌",
    )
    assert "需要图片 0 张、文字 2 段" in text
    assert "现在有 1 张图、1 段文字" in text
    assert "纯文字模板" in text
    assert "牛牛表情 举牌 要写的字" in text
    assert "取昵称当文字" in text


def test_format_params_mismatch_image_template_hint():
    text = format_params_mismatch(
        {"min_images": 1, "max_images": 1, "min_texts": 0, "max_texts": 0},
        n_images=0,
        n_texts=0,
        label="摸",
    )
    assert "需要图片 1 张，现在有 0 张图" in text
    assert "都会当图片" in text
    assert "例：牛牛表情 摸 @某人" in text


def test_format_params_mismatch_example_repeats_required_images():
    text = format_params_mismatch(
        {"min_images": 2, "max_images": 2, "min_texts": 1, "max_texts": 1},
        n_images=1,
        n_texts=0,
        label="亲",
    )
    assert "例：牛牛表情 亲 @某人 @某人 要写的字" in text


def test_format_unknown_template_with_suggestions():
    text = format_unknown_template("导一发", suggestions=["导", "跳"])
    assert "「导一发」" in text
    assert "相近的：导、跳" in text
    assert "发「牛牛表情 导」试试" in text


def test_format_unknown_template_without_suggestions():
    text = format_unknown_template("，睡觉")
    assert "「，睡觉」" in text
    assert "牛牛表情列表" in text
    assert "牛牛表情 摸 @某人" in text


def test_format_empty_result_copy():
    assert "「奶蛙」" in format_search_no_result("奶蛙")
    assert "「奶蛙」" in format_recommend_no_match("奶蛙")
    assert "牛牛表情列表" in format_search_no_result()
    assert "换个说法" in format_recommend_no_match()


def test_short_query_truncates():
    assert short_query("  摸  头 ") == "摸 头"
    assert short_query("一" * 30).endswith("…")
    assert len(short_query("一" * 30)) == 20
