from __future__ import annotations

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
        format_infos_list_text,
        format_search_labels,
        infos_by_key,
        labels_for_keys,
        sanitize_intent_query,
        split_image_sources,
        strip_avatar_tokens,
    )
    from .list_render import render_infos_catalog
    from .meme_client import MemeClient, MemeClientError
    from .recommend import (
        format_candidate_fallback,
        format_missing_materials,
        plan_can_make,
        plan_recommend,
    )
    from .replies import format_params_mismatch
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
        format_infos_list_text,
        format_search_labels,
        infos_by_key,
        labels_for_keys,
        sanitize_intent_query,
        split_image_sources,
        strip_avatar_tokens,
    )
    from list_render import render_infos_catalog
    from meme_client import MemeClient, MemeClientError
    from recommend import (
        format_candidate_fallback,
        format_missing_materials,
        plan_can_make,
        plan_recommend,
    )
    from replies import format_params_mismatch
    from resolve import (
        avatar_url,
        collect_image_sources,
        count_params_ok,
        resolve_template_key,
        split_make_args,
    )

    from config import get_config

list_cmd = message_command("memes.list", "牛牛表情列表", aliases=("表情包制作",), cd_sec=5, priority=5)
search_cmd = message_command("memes.search", "牛牛表情搜索", cd_sec=3, priority=5)
info_cmd = message_command("memes.info", "牛牛表情详情", cd_sec=3, priority=5)
recommend_cmd = message_command("memes.recommend", "牛牛表情推荐", cd_sec=5, priority=5)
# 短前缀，优先级低于列表/搜索/详情/推荐，避免抢更长口令
make_cmd = message_command("memes.make", "牛牛表情", cd_sec=3, priority=10)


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


async def collect_make_materials(
    context: PluginHandlerContext,
    texts: list[str],
) -> tuple[list[str], list[bytes], list[str], int]:
    sources, dropped_images = await collect_image_sources(context.event, context.bot)
    out_texts = list(texts)
    if "自己" in out_texts:
        sender_avatar = avatar_url(context.event.user_id)
        if not any(isinstance(source, str) and source == sender_avatar for _name, source in sources):
            sources.append((f"img{len(sources)}", sender_avatar))
        out_texts = strip_avatar_tokens(out_texts)
    image_urls, image_bytes = split_image_sources(sources)
    return image_urls, image_bytes, out_texts, dropped_images


async def handle_list(context: PluginHandlerContext) -> None:
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        infos = await client_or_msg.infos()
    except MemeClientError as err:
        await finish_backend_error(context, "表情列表请求失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情列表 HTTP 错误", err)
        return

    image = render_infos_catalog(infos)
    if image:
        await context.finish(MessageSegment.image(image))
        return
    await context.finish(format_infos_list_text(infos))


async def handle_search(context: PluginHandlerContext) -> None:
    query = sanitize_intent_query(command_remainder(context, "牛牛表情搜索"))
    if not query:
        await context.finish(replies.USAGE_SEARCH)
        return
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        keys = await client_or_msg.search(query)
        infos = await client_or_msg.infos() if keys else []
    except MemeClientError as err:
        await finish_backend_error(context, "表情搜索请求失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情搜索 HTTP 错误", err)
        return
    labels = labels_for_keys(keys, infos_by_key(infos))
    await context.finish(format_search_labels(labels, total=len(keys)))


async def handle_info(context: PluginHandlerContext) -> None:
    query = sanitize_intent_query(command_remainder(context, "牛牛表情详情"))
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
        message += MessageSegment.text(f"\n{replies.INFO_PREVIEW_LABEL}\n")
        message += MessageSegment.image(preview)
    except MemeClientError as err:
        logger.warning("表情预览失败 key={}: {}", key, err)
    except httpx.HTTPError as err:
        logger.warning("表情预览 HTTP 错误 key={}: {}", key, err)
    await context.finish(message)


async def handle_recommend(context: PluginHandlerContext) -> None:
    query = sanitize_intent_query(command_remainder(context, "牛牛表情推荐"))
    if not query:
        await context.finish(replies.USAGE_RECOMMEND)
        return
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return

    cfg = get_config()
    image_urls, image_bytes, user_texts, _dropped = await collect_make_materials(context, [])
    # 意图里可能夹杂可用作文案的词；整句作为 intent，不提前拆 texts
    n_images = len(image_urls) + len(image_bytes)

    try:
        plan = await plan_recommend(
            client_or_msg,
            query=query,
            n_images=n_images,
            user_texts=user_texts,
            ai_enabled=bool(cfg.meme_ai_enabled),
            gateways=list(cfg.meme_ai_gateways or []),
            top_k=int(cfg.meme_ai_top_k),
            ai_timeout=float(cfg.meme_ai_timeout),
        )
    except MemeClientError as err:
        await finish_backend_error(context, "表情推荐失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情推荐 HTTP 错误", err)
        return

    if plan.fallback_list:
        await context.finish(format_candidate_fallback(plan.candidates))
        return
    if not plan.key or not isinstance(plan.info, dict):
        await context.finish(plan.reason or replies.RECOMMEND_NO_MATCH)
        return

    if not plan_can_make(plan, n_images=n_images):
        await context.finish(
            format_missing_materials(
                plan.info,
                n_images=n_images,
                n_texts=len(plan.texts),
                reason=plan.reason,
            )
        )
        return

    try:
        result = await client_or_msg.make(
            plan.key,
            image_urls=image_urls or None,
            image_bytes=image_bytes or None,
            texts=plan.texts,
        )
    except MemeClientError as err:
        await finish_backend_error(context, "表情推荐制作失败", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "表情推荐制作 HTTP 错误", err)
        return
    await context.finish(MessageSegment.image(result))


async def handle_make(context: PluginHandlerContext) -> None:
    keyword, texts = split_make_args(command_remainder(context, "牛牛表情"))
    keyword = sanitize_intent_query(keyword)
    if not keyword:
        await context.finish(replies.USAGE_MAKE)
        return
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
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

    image_urls, image_bytes, texts, dropped_images = await collect_make_materials(context, texts)
    params = info.get("params") or {}
    min_images = int(params.get("min_images", 0))
    n_images = len(image_urls) + len(image_bytes)
    if not count_params_ok(params, n_images=n_images, n_texts=len(texts)):
        force_hint = dropped_images > 0 and min_images > 0 and n_images == 0
        if get_config().meme_params_mismatch == "silent" and not force_hint:
            return
        await context.finish(format_params_mismatch(params, n_images=n_images, n_texts=len(texts)))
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
bind_alias_handlers(recommend_cmd, handle_recommend)
bind_alias_handlers(make_cmd, handle_make)
