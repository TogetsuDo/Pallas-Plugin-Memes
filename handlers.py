from __future__ import annotations

import time

import httpx
from nonebot import logger
from nonebot.adapters.onebot.v11 import Message, MessageSegment

from pallas.api.commands import (
    PluginHandlerContext,
    bind_alias_handlers,
    message_command,
)

try:
    from . import replies
    from .config import get_config
    from .handlers_format import (
        format_info_text,
        format_keys_list,
        format_search_result,
        split_image_sources,
        strip_avatar_tokens,
    )
    from .meme_client import MemeClient, MemeClientError
    from .resolve import (
        avatar_url,
        collect_image_sources,
        count_params_ok,
        resolve_template_key,
        split_make_args,
    )
except ImportError:  # pragma: no cover - flat pytest via conftest sys.path
    import replies
    from handlers_format import (
        format_info_text,
        format_keys_list,
        format_search_result,
        split_image_sources,
        strip_avatar_tokens,
    )
    from meme_client import MemeClient, MemeClientError
    from resolve import (
        avatar_url,
        collect_image_sources,
        count_params_ok,
        resolve_template_key,
        split_make_args,
    )

    from config import get_config

list_cmd = message_command(
    "memes.list", "牛牛表情列表", aliases=("表情包制作",), cd_sec=5
)
search_cmd = message_command("memes.search", "牛牛表情搜索", cd_sec=3)
info_cmd = message_command("memes.info", "牛牛表情详情", cd_sec=3)
make_cmd = message_command("memes.make", "牛牛表情", cd_sec=0)

_make_last_at: dict[str, float] = {}


def make_cooldown_key(context: PluginHandlerContext) -> str:
    group_id = context.group_id or 0
    return f"{group_id}:{context.user_id}"


def check_make_cooldown(context: PluginHandlerContext) -> bool:
    cd_sec = int(get_config().meme_cooldown_seconds)
    if cd_sec <= 0:
        return True
    key = make_cooldown_key(context)
    now = time.monotonic()
    last = _make_last_at.get(key, 0.0)
    if now - last < cd_sec:
        return False
    _make_last_at[key] = now
    return True


def require_client() -> MemeClient | str:
    cfg = get_config()
    if not cfg.meme_enabled:
        return replies.DISABLED
    base = (cfg.meme_api_base_url or "").strip()
    if not base:
        return replies.NEED_API
    return MemeClient(base, timeout=float(cfg.meme_api_timeout))


def command_remainder(context: PluginHandlerContext, command: str) -> str:
    text = context.plain_text.strip()
    if text.startswith(command):
        return text[len(command) :].strip()
    return text.strip()


async def finish_backend_error(context: PluginHandlerContext, action: str, err: Exception) -> None:
    logger.warning("{}: {}", action, err)
    await context.finish(replies.BACKEND_ERROR)


async def handle_list(context: PluginHandlerContext) -> None:
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        keys = await client_or_msg.keys()
    except MemeClientError as err:
        await finish_backend_error(context, "表情列表请求失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情列表 HTTP 错误", err)
        return
    await context.finish(format_keys_list(keys))


async def handle_search(context: PluginHandlerContext) -> None:
    query = command_remainder(context, "牛牛表情搜索")
    if not query:
        await context.finish(replies.USAGE_SEARCH)
        return
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        keys = await client_or_msg.search(query)
    except MemeClientError as err:
        await finish_backend_error(context, "表情搜索请求失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情搜索 HTTP 错误", err)
        return
    await context.finish(format_search_result(keys))


async def handle_info(context: PluginHandlerContext) -> None:
    query = command_remainder(context, "牛牛表情详情")
    if not query:
        await context.finish(replies.USAGE_INFO)
        return
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        key = await resolve_template_key(client_or_msg, query)
    except MemeClientError as err:
        await finish_backend_error(context, "表情详情解析失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情详情 HTTP 错误", err)
        return
    if key is None:
        await context.finish(replies.UNKNOWN_TEMPLATE)
        return
    try:
        info = await client_or_msg.info(key)
    except MemeClientError as err:
        await finish_backend_error(context, "表情详情请求失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情详情 HTTP 错误", err)
        return

    message = Message(format_info_text(key, info))
    try:
        preview = await client_or_msg.preview_bytes(key)
        message += MessageSegment.image(preview)
    except MemeClientError as err:
        logger.warning("表情预览失败 key={}: {}", key, err)
    except httpx.HTTPError as err:
        logger.warning("表情预览 HTTP 错误 key={}: {}", key, err)
    await context.finish(message)


async def handle_make(context: PluginHandlerContext) -> None:
    keyword, texts = split_make_args(command_remainder(context, "牛牛表情"))
    if not keyword:
        await context.finish(replies.USAGE_MAKE)
        return
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    if not check_make_cooldown(context):
        await context.finish(replies.COOLDOWN)
        return
    try:
        key = await resolve_template_key(client_or_msg, keyword)
    except MemeClientError as err:
        await finish_backend_error(context, "表情制作解析失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情制作 HTTP 错误", err)
        return
    if key is None:
        await context.finish(replies.UNKNOWN_TEMPLATE)
        return

    try:
        info = await client_or_msg.info(key)
    except MemeClientError as err:
        await finish_backend_error(context, "表情制作详情失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情制作 HTTP 错误", err)
        return

    sources, dropped_images = await collect_image_sources(context.event, context.bot)
    if "自己" in texts:
        sender_avatar = avatar_url(context.event.user_id)
        if not any(
            isinstance(source, str) and source == sender_avatar for _name, source in sources
        ):
            sources.append((f"img{len(sources)}", sender_avatar))
        texts = strip_avatar_tokens(texts)

    image_urls, image_bytes = split_image_sources(sources)
    params = info.get("params") or {}
    min_images = int(params.get("min_images", 0))
    n_images = len(image_urls) + len(image_bytes)
    if not count_params_ok(params, n_images=n_images, n_texts=len(texts)):
        force_hint = dropped_images > 0 and min_images > 0 and n_images == 0
        if get_config().meme_params_mismatch == "silent" and not force_hint:
            return
        await context.finish(replies.PARAMS_MISMATCH)
        return

    try:
        result = await client_or_msg.make(
            key,
            image_urls=image_urls or None,
            image_bytes=image_bytes or None,
            texts=texts,
        )
    except MemeClientError as err:
        await finish_backend_error(context, "表情制作请求失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情制作 HTTP 错误", err)
        return
    await context.finish(MessageSegment.image(result))


bind_alias_handlers(list_cmd, handle_list)
bind_alias_handlers(search_cmd, handle_search)
bind_alias_handlers(info_cmd, handle_info)
bind_alias_handlers(make_cmd, handle_make)
