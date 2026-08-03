from __future__ import annotations

import json

from recommend import format_candidate_fallback, format_missing_materials, rank_candidate_keys
from recommend_ai import (
    build_recommend_prompt,
    candidate_brief,
    chat_completions_url,
    extract_json_object,
    parse_recommend_pick,
)


def test_chat_completions_url():
    assert chat_completions_url("https://api.example.com") == "https://api.example.com/v1/chat/completions"
    assert (
        chat_completions_url("https://api.example.com/v1/")
        == "https://api.example.com/v1/chat/completions"
    )


def test_candidate_brief():
    brief = candidate_brief(
        {
            "key": "petpet",
            "keywords": ["摸", "摸摸", "a", "b", "c", "d", "e"],
            "tags": ["cute"],
            "params": {"min_images": 1, "max_images": 1, "min_texts": 0, "max_texts": 999},
        }
    )
    assert brief["key"] == "petpet"
    assert brief["min_images"] == 1
    assert len(brief["keywords"]) == 6


def test_rank_candidate_keys_prefers_search_then_keyword_hit():
    infos = [
        {"key": "kiss", "keywords": ["亲"]},
        {"key": "petpet", "keywords": ["摸", "摸摸"]},
        {"key": "fight", "keywords": ["击剑"]},
    ]
    keys = rank_candidate_keys("摸", search_keys=["petpet"], infos=infos, top_k=5)
    assert keys[0] == "petpet"
    assert "kiss" not in keys


def test_parse_recommend_pick_valid():
    pick = parse_recommend_pick(
        '{"key":"petpet","texts":["你好"],"reason":"摸头"}',
        allowed_keys={"petpet", "kiss"},
    )
    assert pick is not None
    assert pick.key == "petpet"
    assert pick.texts == ["你好"]


def test_parse_recommend_pick_rejects_unknown_key():
    pick = parse_recommend_pick(
        '{"key":"nope","texts":[],"reason":"x"}',
        allowed_keys={"petpet"},
    )
    assert pick is None


def test_parse_recommend_pick_empty_key():
    pick = parse_recommend_pick(
        '{"key":"","texts":[],"reason":"没有合适"}',
        allowed_keys={"petpet"},
    )
    assert pick is not None
    assert pick.key == ""
    assert "没有" in pick.reason


def test_extract_json_from_fence():
    data = extract_json_object('```json\n{"key":"petpet","texts":[]}\n```')
    assert data == {"key": "petpet", "texts": []}


def test_build_recommend_prompt_has_candidates():
    messages = build_recommend_prompt(
        query="摸鱼",
        n_images=1,
        n_texts_hint=0,
        candidates=[{"key": "petpet", "keywords": ["摸"]}],
    )
    assert messages[0]["role"] == "system"
    assert "摸鱼" in messages[1]["content"]
    assert "petpet" in messages[1]["content"]


def test_build_recommend_prompt_marks_avatar_as_usable_image_and_nickname():
    messages = build_recommend_prompt(
        query="摸",
        n_images=1,
        n_avatar_images=1,
        n_texts_hint=0,
        candidates=[{"key": "petpet", "keywords": ["摸"]}],
    )

    material = json.loads(messages[1]["content"])
    assert material["available_images"] == 1
    assert material["available_avatar_images"] == 1
    assert "昵称" in messages[0]["content"]


def test_format_candidate_fallback():
    text = format_candidate_fallback(
        [{"key": "petpet", "keywords": ["摸"], "min_images": 1, "min_texts": 0}]
    )
    assert "摸" in text
    assert "AI 暂不可用" in text


def test_format_missing_materials():
    text = format_missing_materials(
        {
            "key": "fight",
            "keywords": ["击剑"],
            "params": {"min_images": 2, "max_images": 2, "min_texts": 0, "max_texts": 0},
        },
        n_images=1,
        n_texts=0,
        reason="双人击剑",
    )
    assert "击剑" in text
    assert "图片数量不符，应为 2，实际传入 1" in text
