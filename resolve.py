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
    normalized = str(plain or "").replace("＋", " ").replace("+", " ")
    parts = normalized.split()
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


def is_avatar_url(url: str) -> bool:
    return "q.qlogo.cn/headimg_dl" in str(url or "")


def recommend_material_counts(image_urls: list[str], image_bytes: list[bytes]) -> tuple[int, int]:
    """返回推荐选型可用图片数与其中头像数。"""
    return len(image_urls) + len(image_bytes), sum(is_avatar_url(url) for url in image_urls)


def template_accepts_no_images(params: dict) -> bool:
    """纯文字模板：max_images=0，@/「自己」应作文案而非头像。"""
    return int(params.get("max_images", DEFAULT_MAX_COUNT)) == 0


def collect_subject_ids(
    message: Message,
    *,
    sender_id: int | str,
) -> list[str]:
    """从 @ 与「自己」收集主体 QQ（保序去重）。"""
    ids: list[str] = []
    seen: set[str] = set()

    def add(raw: int | str) -> None:
        key = str(raw).strip()
        if not key or key in {"all", "0"} or key in seen:
            return
        seen.add(key)
        ids.append(key)

    for segment in message:
        if segment.type == "at":
            qq = segment.data.get("qq")
            if qq is not None:
                add(qq)
            continue
        if segment.type == "text":
            text = str(segment.data.get("text", "") or "")
            if "自己" in text:
                add(sender_id)
    return ids


async def resolve_member_display_name(bot: Any, event: Any, user_id: int | str) -> str:
    uid = int(user_id)
    group_id = getattr(event, "group_id", None)
    if group_id is not None and bot is not None:
        try:
            info = await bot.get_group_member_info(group_id=int(group_id), user_id=uid)
            if isinstance(info, dict):
                card = str(info.get("card") or "").strip()
                nick = str(info.get("nickname") or "").strip()
                if card or nick:
                    return card or nick
        except Exception:
            if logger is not None:
                logger.debug("Failed to resolve member display name for user [{}]", uid)
    sender = getattr(event, "sender", None)
    if sender is not None and int(getattr(sender, "user_id", 0) or 0) == uid:
        card = str(getattr(sender, "card", "") or "").strip()
        nick = str(getattr(sender, "nickname", "") or "").strip()
        if card or nick:
            return card or nick
    return str(uid)


async def adapt_materials_for_template(
    params: dict,
    *,
    image_urls: list[str],
    image_bytes: list[bytes],
    texts: list[str],
    subject_ids: list[str],
    bot: Any,
    event: Any,
) -> tuple[list[str], list[bytes], list[str]]:
    """纯文字模板：丢弃图片，把 @/自己 解析成群名片/昵称作文案。"""
    if not template_accepts_no_images(params):
        return image_urls, image_bytes, texts
    out_texts = [str(t).strip() for t in texts if str(t).strip()]
    for uid in subject_ids:
        name = await resolve_member_display_name(bot, event, uid)
        if name and name not in out_texts:
            out_texts.append(name)
    return [], [], out_texts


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
            text = str(segment.data.get("text", "") or "")
            # 「滚自己」等粘连写法也算取发送者头像
            if "自己" in text:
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
                logger.warning("Failed to resolve image segment [{}]", source)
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
