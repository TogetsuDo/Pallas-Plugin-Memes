from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from meme_client import MemeClientError
from resolve import (
    avatar_url,
    collect_image_sources,
    count_params_ok,
    pick_template_key,
    recommend_material_counts,
    resolve_image_source,
    resolve_template_key,
    split_make_args,
)


def test_split_make_args_keyword_and_texts():
    keyword, texts = split_make_args("摸 你好 世界")
    assert keyword == "摸"
    assert texts == ["你好", "世界"]


def test_split_make_args_empty():
    keyword, texts = split_make_args("")
    assert keyword == ""
    assert texts == []


def test_split_make_args_keyword_only():
    keyword, texts = split_make_args("摸")
    assert keyword == "摸"
    assert texts == []


def test_split_make_args_extra_whitespace():
    keyword, texts = split_make_args("  摸   你好  世界  ")
    assert keyword == "摸"
    assert texts == ["你好", "世界"]


def test_split_make_args_treats_plus_as_separator():
    keyword, texts = split_make_args("＋白羽鸡＋自己")
    assert keyword == "白羽鸡"
    assert texts == ["自己"]
    keyword, texts = split_make_args("摸+你好")
    assert keyword == "摸"
    assert texts == ["你好"]


def test_pick_template_key_exact_keyword():
    infos = {
        "petpet": {"key": "petpet", "keywords": ["摸", "摸摸"]},
        "kiss": {"key": "kiss", "keywords": ["亲"]},
    }
    assert pick_template_key("摸", ["petpet", "kiss"], infos) == "petpet"


def test_pick_template_key_single_key():
    infos = {"petpet": {"key": "petpet", "keywords": ["摸"]}}
    assert pick_template_key("无关", ["petpet"], infos) == "petpet"


def test_pick_template_key_query_equals_key():
    infos = {
        "petpet": {"key": "petpet", "keywords": ["摸"]},
        "kiss": {"key": "kiss", "keywords": ["亲"]},
    }
    assert pick_template_key("kiss", ["petpet", "kiss"], infos) == "kiss"


def test_pick_template_key_fallback_first():
    infos = {
        "a": {"key": "a", "keywords": ["x"]},
        "b": {"key": "b", "keywords": ["y"]},
    }
    assert pick_template_key("未知", ["a", "b"], infos) == "a"


def test_pick_template_key_empty():
    assert pick_template_key("摸", [], {}) is None


def test_count_params_ok():
    params = {"min_images": 1, "max_images": 1, "min_texts": 0, "max_texts": 0}
    assert count_params_ok(params, n_images=1, n_texts=0) is True
    assert count_params_ok(params, n_images=0, n_texts=0) is False


def test_recommend_material_counts_keeps_avatar_available_as_image():
    image_count, avatar_count = recommend_material_counts(
        [avatar_url(3023094357)],
        [],
    )

    assert image_count == 1
    assert avatar_count == 1


def test_count_params_ok_max_texts():
    params = {"min_texts": 1, "max_texts": 2}
    assert count_params_ok(params, n_images=0, n_texts=1) is True
    assert count_params_ok(params, n_images=0, n_texts=3) is False


def test_count_params_ok_defaults():
    assert count_params_ok({}, n_images=0, n_texts=0) is True
    assert count_params_ok({}, n_images=100, n_texts=100) is True


def test_avatar_url():
    assert avatar_url(12345) == "https://q.qlogo.cn/headimg_dl?dst_uin=12345&spec=640"
    assert avatar_url("67890") == "https://q.qlogo.cn/headimg_dl?dst_uin=67890&spec=640"


@pytest.mark.asyncio
async def test_collect_image_sources_from_segments():
    try:
        from nonebot.adapters.onebot.v11 import Message, MessageSegment
    except ImportError:
        pytest.skip("onebot.v11 adapter not available")

    event = MagicMock()
    event.user_id = 111
    event.original_message = None
    event.get_message.return_value = Message([
        MessageSegment.image("https://example.com/a.png"),
        MessageSegment.at(222),
        MessageSegment.text("自己"),
    ])
    event.reply = None

    sources, dropped = await collect_image_sources(event, MagicMock())
    assert dropped == 0
    assert len(sources) == 3
    assert sources[0] == ("img0", "https://example.com/a.png")
    assert sources[1][1] == avatar_url(222)
    assert sources[2][1] == avatar_url(111)


@pytest.mark.asyncio
async def test_collect_image_sources_glued_self_token():
    """「滚自己」粘连写法也应取发送者头像。"""
    try:
        from nonebot.adapters.onebot.v11 import Message, MessageSegment
    except ImportError:
        pytest.skip("onebot.v11 adapter not available")

    event = MagicMock()
    event.user_id = 111
    event.original_message = None
    event.get_message.return_value = Message([MessageSegment.text("牛牛表情推荐 滚自己")])
    event.reply = None

    sources, dropped = await collect_image_sources(event, MagicMock())
    assert dropped == 0
    assert sources == [("img0", avatar_url(111))]


@pytest.mark.asyncio
async def test_adapt_materials_text_only_uses_nickname():
    try:
        from nonebot.adapters.onebot.v11 import Message, MessageSegment
    except ImportError:
        pytest.skip("onebot.v11 adapter not available")

    from resolve import adapt_materials_for_template, collect_subject_ids

    message = Message([
        MessageSegment.text("牛牛表情 举牌 "),
        MessageSegment.at(2860123867),
    ])
    subjects = collect_subject_ids(message, sender_id=111)
    assert subjects == ["2860123867"]

    bot = MagicMock()

    async def _member_info(**_kwargs):
        return {"card": "小明", "nickname": "明明"}

    bot.get_group_member_info = _member_info
    event = MagicMock()
    event.group_id = 733291779
    event.user_id = 111
    event.sender = None

    urls, blobs, texts = await adapt_materials_for_template(
        {"min_images": 0, "max_images": 0, "min_texts": 1, "max_texts": 1},
        image_urls=[avatar_url(2860123867)],
        image_bytes=[],
        texts=[],
        subject_ids=subjects,
        bot=bot,
        event=event,
    )
    assert urls == []
    assert blobs == []
    assert texts == ["小明"]


@pytest.mark.asyncio
async def test_collect_image_sources_keeps_stripped_at_self():
    """NoneBot 会从 event.message 剥掉首尾 @self；素材须从 original_message 取。"""
    try:
        from nonebot.adapters.onebot.v11 import Message, MessageSegment
    except ImportError:
        pytest.skip("onebot.v11 adapter not available")

    bot_qq = 3879348674
    original = Message([
        MessageSegment.text("牛牛表情 滚"),
        MessageSegment.at(bot_qq),
        MessageSegment.text(" "),
    ])
    stripped = Message([MessageSegment.text("牛牛表情 滚")])

    event = MagicMock()
    event.user_id = 111
    event.self_id = bot_qq
    event.original_message = original
    event.get_message.return_value = stripped
    event.reply = None

    sources, dropped = await collect_image_sources(event, MagicMock())
    assert dropped == 0
    assert len(sources) == 1
    assert sources[0][1] == avatar_url(bot_qq)


@pytest.mark.asyncio
async def test_collect_image_sources_from_reply():
    try:
        from nonebot.adapters.onebot.v11 import Message, MessageSegment
    except ImportError:
        pytest.skip("onebot.v11 adapter not available")

    reply_msg = Message([MessageSegment.image("https://example.com/reply.png")])
    reply = MagicMock()
    reply.message = reply_msg

    event = MagicMock()
    event.user_id = 111
    event.original_message = None
    event.get_message.return_value = Message([])
    event.reply = reply

    sources, dropped = await collect_image_sources(event, MagicMock())
    assert dropped == 0
    assert len(sources) == 1
    assert sources[0] == ("img0", "https://example.com/reply.png")


@pytest.mark.asyncio
async def test_resolve_template_key_single_search_result():
    client = MagicMock()
    client.search = AsyncMock(return_value=["petpet"])

    key = await resolve_template_key(client, "摸")
    assert key == "petpet"
    client.search.assert_awaited_once_with("摸")


@pytest.mark.asyncio
async def test_resolve_template_key_fallback_to_info():
    client = MagicMock()
    client.search = AsyncMock(return_value=[])
    client.info = AsyncMock(return_value={"key": "petpet", "keywords": ["摸"]})

    key = await resolve_template_key(client, "petpet")
    assert key == "petpet"
    client.info.assert_awaited_once_with("petpet")


@pytest.mark.asyncio
async def test_resolve_template_key_info_fails():
    client = MagicMock()
    client.search = AsyncMock(return_value=[])
    client.info = AsyncMock(side_effect=MemeClientError("not found"))

    key = await resolve_template_key(client, "missing")
    assert key is None


@pytest.mark.asyncio
async def test_resolve_template_key_picks_by_keyword():
    client = MagicMock()
    client.search = AsyncMock(return_value=["petpet", "kiss"])
    client.info = AsyncMock(
        side_effect=lambda k: {
            "petpet": {"key": "petpet", "keywords": ["摸"]},
            "kiss": {"key": "kiss", "keywords": ["亲"]},
        }[k]
    )

    key = await resolve_template_key(client, "摸")
    assert key == "petpet"


@pytest.mark.asyncio
async def test_resolve_image_source_http():
    bot = MagicMock()
    result = await resolve_image_source(bot, "https://example.com/a.png")
    assert result == "https://example.com/a.png"
    bot.call_api.assert_not_called()


@pytest.mark.asyncio
async def test_resolve_image_source_get_image():
    bot = MagicMock()
    bot.call_api = AsyncMock(return_value={"url": "https://cdn.example.com/img.png"})
    result = await resolve_image_source(bot, "opaque-file-id")
    assert result == "https://cdn.example.com/img.png"
    bot.call_api.assert_awaited_once_with("get_image", file="opaque-file-id")


@pytest.mark.asyncio
async def test_resolve_image_source_drops_on_failure():
    bot = MagicMock()
    bot.call_api = AsyncMock(side_effect=RuntimeError("unsupported"))
    result = await resolve_image_source(bot, "opaque-file-id")
    assert result is None


@pytest.mark.asyncio
async def test_collect_image_sources_resolves_opaque_file():
    try:
        from nonebot.adapters.onebot.v11 import Message, MessageSegment
    except ImportError:
        pytest.skip("onebot.v11 adapter not available")

    bot = MagicMock()
    bot.call_api = AsyncMock(return_value={"url": "https://cdn.example.com/from-id.png"})

    event = MagicMock()
    event.user_id = 111
    event.original_message = None
    event.get_message.return_value = Message([
        MessageSegment("image", {"file": "opaque-id", "url": ""}),
    ])
    event.reply = None

    sources, dropped = await collect_image_sources(event, bot)
    assert dropped == 0
    assert sources == [("img0", "https://cdn.example.com/from-id.png")]
