from __future__ import annotations

import httpx
from nonebot import logger
from nonebot.adapters.onebot.v11 import Message, MessageSegment

from pallas.api.commands import (
    PluginHandlerContext,
    bind_alias_handlers,
    message_command,
)
from pallas.api.logging import format_plugin_event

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
        suggest_keyword_labels,
    )
    from .list_render import build_forward_nodes, render_infos_catalog_pages
    from .meme_client import MemeClient, MemeClientError
    from .recommend import (
        format_candidate_fallback,
        format_missing_materials,
        plan_can_make,
        plan_recommend,
    )
    from .replies import format_params_mismatch
    from .resolve import (
        adapt_materials_for_template,
        avatar_url,
        collect_image_sources,
        collect_subject_ids,
        count_params_ok,
        event_message_for_images,
        recommend_material_counts,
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
        suggest_keyword_labels,
    )
    from list_render import build_forward_nodes, render_infos_catalog_pages
    from meme_client import MemeClient, MemeClientError
    from recommend import (
        format_candidate_fallback,
        format_missing_materials,
        plan_can_make,
        plan_recommend,
    )
    from replies import format_params_mismatch
    from resolve import (
        adapt_materials_for_template,
        avatar_url,
        collect_image_sources,
        collect_subject_ids,
        count_params_ok,
        event_message_for_images,
        recommend_material_counts,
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


def command_remainder(context: PluginHandlerContext, *commands: str) -> str:
    text = context.plain_text.strip()
    for command in sorted((item for item in commands if item), key=len, reverse=True):
        if text.startswith(command):
            return text[len(command) :].strip()
    return text.strip()


async def unknown_template_reply(client: MemeClient, query: str) -> str:
    suggestions: list[str] = []
    try:
        suggestions = suggest_keyword_labels(await client.infos(), query)
    except (MemeClientError, httpx.HTTPError):
        suggestions = []
    return replies.format_unknown_template(query, suggestions=suggestions)


async def finish_backend_error(context: PluginHandlerContext, action: str, err: Exception) -> None:
    logger.warning("Backend error during [{}]: [{}]", action, err)
    await context.finish(replies.BACKEND_ERROR)


async def collect_make_materials(
    context: PluginHandlerContext,
    texts: list[str],
) -> tuple[list[str], list[bytes], list[str], int, list[str]]:
    source_message = event_message_for_images(context.event)
    sources, dropped_images = await collect_image_sources(context.event, context.bot)
    subject_ids = collect_subject_ids(
        source_message,
        sender_id=context.event.user_id,
    )
    out_texts = list(texts)
    wants_self = any("自己" in str(t) for t in out_texts)
    if wants_self:
        sender_key = str(context.event.user_id)
        if sender_key not in subject_ids:
            subject_ids.append(sender_key)
        sender_avatar = avatar_url(context.event.user_id)
        if not any(isinstance(source, str) and source == sender_avatar for _name, source in sources):
            sources.append((f"img{len(sources)}", sender_avatar))
        out_texts = strip_avatar_tokens(out_texts)
    image_urls, image_bytes = split_image_sources(sources)
    return image_urls, image_bytes, out_texts, dropped_images, subject_ids


async def send_list_forward(context: PluginHandlerContext, pages: list[bytes]) -> bool:
    if len(pages) <= 1:
        return False
    messages = build_forward_nodes(context.bot.self_id, pages)
    try:
        if context.group_id is not None:
            await context.bot.call_api(
                "send_group_forward_msg",
                group_id=int(context.group_id),
                messages=messages,
            )
        else:
            await context.bot.call_api(
                "send_private_forward_msg",
                user_id=int(context.user_id),
                messages=messages,
            )
        return True
    except Exception as err:
        logger.warning(
            "Bot [{}] failed to forward meme list pages, falling back to images: [{}]",
            context.bot.self_id,
            err,
        )
        return False


async def handle_list(context: PluginHandlerContext) -> None:
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        infos = await client_or_msg.infos()
    except MemeClientError as err:
        await finish_backend_error(context, "meme list request failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme list HTTP error", err)
        return

    pages = render_infos_catalog_pages(infos)
    if not pages:
        await context.finish(format_infos_list_text(infos))
        return
    if len(pages) == 1:
        await context.finish(MessageSegment.image(pages[0]))
        return
    if await send_list_forward(context, pages):
        await context.finish()
        return
    await context.finish(Message([MessageSegment.image(page) for page in pages]))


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
        await finish_backend_error(context, "meme search request failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme search HTTP error", err)
        return
    labels = labels_for_keys(keys, infos_by_key(infos))
    await context.finish(format_search_labels(labels, total=len(keys), query=query))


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
        await finish_backend_error(context, "meme info resolution failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme info HTTP error", err)
        return
    if key is None:
        await context.finish(await unknown_template_reply(client_or_msg, query))
        return
    try:
        info = await client_or_msg.info(key)
    except MemeClientError as err:
        await finish_backend_error(context, "meme info request failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme info HTTP error", err)
        return

    message = Message(format_info_text(key, info))
    try:
        preview = await client_or_msg.preview_bytes(key)
        message += MessageSegment.text(f"\n{replies.INFO_PREVIEW_LABEL}\n")
        message += MessageSegment.image(preview)
    except MemeClientError as err:
        logger.warning("Failed to render template preview for key [{}]: [{}]", key, err)
    except httpx.HTTPError as err:
        logger.warning("HTTP error while rendering template preview for key [{}]: [{}]", key, err)
    await context.finish(message)


async def handle_recommend(context: PluginHandlerContext) -> None:
    query = sanitize_intent_query(command_remainder(context, "牛牛表情推荐"))
    if not query:
        await context.finish(replies.USAGE_RECOMMEND)
        return
    logger.info(
        f"Bot [{context.bot.self_id}] received a meme recommend request from user "
        f"[{context.event.user_id}] in group [{context.group_id or '-'}], intent [{query}]"
    )
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return

    cfg = get_config()
    image_urls, image_bytes, user_texts, _dropped, subject_ids = await collect_make_materials(context, [])
    planning_n_images, planning_n_avatar_images = recommend_material_counts(image_urls, image_bytes)
    planning_texts = list(user_texts)
    if subject_ids and not planning_texts:
        # 预留主体作文案：真实昵称在选型后再解析
        planning_texts = ["（昵称）"] * len(subject_ids)

    try:
        plan = await plan_recommend(
            client_or_msg,
            query=query,
            n_images=planning_n_images,
            n_avatar_images=planning_n_avatar_images,
            user_texts=planning_texts,
            ai_enabled=bool(cfg.meme_ai_enabled),
            gateways=list(cfg.meme_ai_gateways or []),
            top_k=int(cfg.meme_ai_top_k),
            ai_timeout=float(cfg.meme_ai_timeout),
        )
    except MemeClientError as err:
        await finish_backend_error(context, "meme recommend failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme recommend HTTP error", err)
        return

    if plan.fallback_list:
        await context.finish(format_candidate_fallback(plan.candidates, query=query))
        return
    if not plan.key or not isinstance(plan.info, dict):
        await context.finish(replies.format_recommend_no_match(query))
        return

    params = plan.info.get("params") or {}
    seed_texts = [t for t in plan.texts if str(t).strip() and str(t).strip() != "（昵称）"]
    image_urls, image_bytes, make_texts = await adapt_materials_for_template(
        params if isinstance(params, dict) else {},
        image_urls=image_urls,
        image_bytes=image_bytes,
        texts=seed_texts,
        subject_ids=subject_ids,
        bot=context.bot,
        event=context.event,
    )
    n_images = len(image_urls) + len(image_bytes)
    # 纯文字适配后重算；plan_can_make 用适配后的数量
    from dataclasses import replace

    adapted_plan = replace(plan, texts=make_texts)
    if not plan_can_make(adapted_plan, n_images=n_images):
        await context.finish(
            format_missing_materials(
                plan.info,
                n_images=n_images,
                n_texts=len(make_texts),
                reason=plan.reason,
            )
        )
        return

    try:
        result = await client_or_msg.make(
            plan.key,
            image_urls=image_urls or None,
            image_bytes=image_bytes or None,
            texts=make_texts,
        )
    except MemeClientError as err:
        await finish_backend_error(context, "meme recommend make failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme recommend make HTTP error", err)
        return
    logger.info(
        format_plugin_event(
            "memes_make",
            f"Bot [{context.bot.self_id}] made a meme [{plan.key}] for user [{context.event.user_id}] "
            f"in group [{context.group_id or '-'}]",
        )
    )
    await context.finish(MessageSegment.image(result))


async def handle_make(context: PluginHandlerContext) -> None:
    keyword, texts = split_make_args(command_remainder(context, "牛牛表情包", "牛牛表情"))
    keyword = sanitize_intent_query(keyword)
    if not keyword:
        await context.finish(replies.USAGE_MAKE)
        return
    logger.info(
        f"Bot [{context.bot.self_id}] received a meme make request from user "
        f"[{context.event.user_id}] in group [{context.group_id or '-'}], keyword [{keyword}]"
    )
    client_or_msg = require_client()
    if isinstance(client_or_msg, str):
        await context.finish(client_or_msg)
        return
    try:
        key = await resolve_template_key(client_or_msg, keyword)
    except MemeClientError as err:
        await finish_backend_error(context, "meme make resolution failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme make HTTP error", err)
        return
    if key is None:
        await context.finish(await unknown_template_reply(client_or_msg, keyword))
        return

    try:
        info = await client_or_msg.info(key)
    except MemeClientError as err:
        await finish_backend_error(context, "meme make detail failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme make HTTP error", err)
        return

    image_urls, image_bytes, texts, dropped_images, subject_ids = await collect_make_materials(context, texts)
    params = info.get("params") or {}
    image_urls, image_bytes, texts = await adapt_materials_for_template(
        params if isinstance(params, dict) else {},
        image_urls=image_urls,
        image_bytes=image_bytes,
        texts=texts,
        subject_ids=subject_ids,
        bot=context.bot,
        event=context.event,
    )
    min_images = int(params.get("min_images", 0))
    n_images = len(image_urls) + len(image_bytes)
    if not count_params_ok(params, n_images=n_images, n_texts=len(texts)):
        force_hint = dropped_images > 0 and min_images > 0 and n_images == 0
        if get_config().meme_params_mismatch == "silent" and not force_hint:
            return
        await context.finish(format_params_mismatch(params, n_images=n_images, n_texts=len(texts), label=keyword))
        return

    try:
        result = await client_or_msg.make(
            key,
            image_urls=image_urls or None,
            image_bytes=image_bytes or None,
            texts=texts,
        )
    except MemeClientError as err:
        await finish_backend_error(context, "meme make request failed", err)
        return
    except httpx.HTTPError as err:
        await finish_backend_error(context, "meme make HTTP error", err)
        return
    logger.info(
        format_plugin_event(
            "memes_make",
            f"Bot [{context.bot.self_id}] made a meme [{key}] for user [{context.event.user_id}] "
            f"in group [{context.group_id or '-'}]",
        )
    )
    await context.finish(MessageSegment.image(result))


bind_alias_handlers(list_cmd, handle_list)
bind_alias_handlers(search_cmd, handle_search)
bind_alias_handlers(info_cmd, handle_info)
bind_alias_handlers(recommend_cmd, handle_recommend)
bind_alias_handlers(make_cmd, handle_make)
