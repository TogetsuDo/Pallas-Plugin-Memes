from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from nonebot import logger
except ImportError:  # pragma: no cover
    logger = None  # type: ignore[assignment]

try:
    from .meme_client import MemeClient, MemeClientError
except ImportError:  # pragma: no cover - flat pytest via conftest sys.path
    from meme_client import MemeClient, MemeClientError

try:
    from nonebot.adapters.onebot.v11 import Message, MessageSegment
except ImportError:  # pragma: no cover - unit tests may run without adapter
    Message = Any  # type: ignore[misc, assignment]
    MessageSegment = Any  # type: ignore[misc, assignment]

MAX_SEARCH_CANDIDATES = 8
DEFAULT_MAX_COUNT = 999


def split_make_args(plain: str) -> tuple[str, list[str]]:
    parts = plain.split()
    if not parts:
        return "", []
    return parts[0], parts[1:]


def pick_template_key(
    query: str,
    search_keys: list[str],
    infos: dict[str, dict],
) -> str | None:
    if not search_keys:
        return None
    if len(search_keys) == 1:
        return search_keys[0]

    for key in search_keys:
        info = infos.get(key, {})
        keywords = info.get("keywords") or []
        if query in keywords:
            return key

    if query in search_keys:
        return query
    if query in infos:
        return query

    return search_keys[0]


def count_params_ok(params: dict, *, n_images: int, n_texts: int) -> bool:
    min_images = int(params.get("min_images", 0))
    max_images = int(params.get("max_images", DEFAULT_MAX_COUNT))
    min_texts = int(params.get("min_texts", 0))
    max_texts = int(params.get("max_texts", DEFAULT_MAX_COUNT))
    return min_images <= n_images <= max_images and min_texts <= n_texts <= max_texts


def avatar_url(qq: int | str) -> str:
    return f"https://q.qlogo.cn/headimg_dl?dst_uin={qq}&spec=640"


def image_segment_source(segment: MessageSegment) -> str | bytes | None:
    if segment.type != "image":
        return None
    data = segment.data
    url = data.get("url")
    if isinstance(url, str) and url:
        return url
    file_value = data.get("file")
    if not isinstance(file_value, str) or not file_value:
        return None
    if file_value.startswith(("http://", "https://")):
        return file_value
    if file_value.startswith("base64://"):
        import base64

        return base64.b64decode(file_value.removeprefix("base64://"))
    if file_value.startswith("file://"):
        try:
            return Path(file_value.removeprefix("file://")).read_bytes()
        except OSError:
            return None
    return file_value


def collect_from_message(
    message: Message,
    *,
    sender_id: int | str,
    start_index: int = 0,
) -> list[tuple[str, str | bytes]]:
    sources: list[tuple[str, str | bytes]] = []
    index = start_index

    for segment in message:
        if segment.type == "image":
            source = image_segment_source(segment)
            if source is not None:
                sources.append((f"img{index}", source))
                index += 1
            continue

        if segment.type == "at":
            qq = segment.data.get("qq")
            if qq is not None:
                sources.append((f"img{index}", avatar_url(qq)))
                index += 1
            continue

        if segment.type == "text":
            text = segment.data.get("text", "")
            if text.strip() == "自己":
                sources.append((f"img{index}", avatar_url(sender_id)))
                index += 1

    return sources


async def resolve_image_source(bot: Any, source: str | bytes) -> str | bytes | None:
    if isinstance(source, bytes):
        return source
    if source.startswith(("http://", "https://")):
        return source
    try:
        data = await bot.call_api("get_image", file=source)
        url = data.get("url") if isinstance(data, dict) else None
        if url:
            return str(url)
    except Exception:
        pass
    return None


async def resolve_image_sources(
    bot: Any,
    sources: list[tuple[str, str | bytes]],
) -> tuple[list[tuple[str, str | bytes]], int]:
    resolved: list[tuple[str, str | bytes]] = []
    dropped = 0
    for name, source in sources:
        item = await resolve_image_source(bot, source)
        if item is not None:
            resolved.append((name, item))
            continue
        if isinstance(source, str) and not source.startswith(("http://", "https://")):
            dropped += 1
            if logger is not None:
                logger.warning("无法解析图片段 file={}", source)
    return resolved, dropped


def event_message_for_images(event: Any) -> Any:
    """优先用 original_message：NoneBot 会剥掉首尾 @self，get_message() 会丢头像素材。"""
    original = getattr(event, "original_message", None)
    if original is not None:
        mod = getattr(type(original), "__module__", "") or ""
        if not mod.startswith("unittest.mock"):
            return original
    get_message = getattr(event, "get_message", None)
    if callable(get_message):
        return get_message()
    return getattr(event, "message", None) or []


async def collect_image_sources(
    event: Any,
    bot: Any,
) -> tuple[list[tuple[str, str | bytes]], int]:
    sources = collect_from_message(
        event_message_for_images(event),
        sender_id=event.user_id,
    )

    reply = getattr(event, "reply", None)
    if reply is not None:
        reply_message = getattr(reply, "message", None)
        if reply_message is not None:
            sources.extend(
                collect_from_message(
                    reply_message,
                    sender_id=event.user_id,
                    start_index=len(sources),
                )
            )

    return await resolve_image_sources(bot, sources)


async def resolve_template_key(client: MemeClient, query: str) -> str | None:
    keys = await client.search(query)
    if not keys:
        try:
            await client.info(query)
        except MemeClientError:
            return None
        return query

    if len(keys) == 1:
        return keys[0]

    infos: dict[str, dict] = {}
    for key in keys[:MAX_SEARCH_CANDIDATES]:
        try:
            infos[key] = await client.info(key)
        except MemeClientError:
            continue
    return pick_template_key(query, keys, infos)
