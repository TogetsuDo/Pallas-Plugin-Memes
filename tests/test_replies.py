from __future__ import annotations

from replies import format_param_range, format_params_mismatch


def test_format_param_range():
    assert format_param_range(2, 2) == "2"
    assert format_param_range(1, 3) == "1 ~ 3"
    assert format_param_range(0, 999) == "不限"
    assert format_param_range(2, 999) == "2+"


def test_format_params_mismatch_shows_actual():
    text = format_params_mismatch(
        {"min_images": 0, "max_images": 0, "min_texts": 2, "max_texts": 2},
        n_images=1,
        n_texts=1,
    )
    assert "图片数量不符，应为 0，实际传入 1" in text
    assert "文字数量不符，应为 2，实际传入 1" in text
    assert "取昵称作文案" in text


def test_format_params_mismatch_image_template_hint():
    text = format_params_mismatch(
        {"min_images": 1, "max_images": 1, "min_texts": 0, "max_texts": 0},
        n_images=0,
        n_texts=0,
    )
    assert "作为图片" in text
