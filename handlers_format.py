from __future__ import annotations

from typing import Any

LIST_LIMIT = 30
SEARCH_LIMIT = 40
UNLIMITED_COUNT = 999
KEYWORDS_PER_ROW = 8


def primary_keyword(info: dict[str, Any] | None, *, fallback_key: str = "") -> str:
    if info:
        keywords = info.get("keywords") or []
        if keywords:
            return str(keywords[0])
        key = info.get("key")
        if key:
            return str(key)
    return fallback_key or "?"


def keyword_label(info: dict[str, Any] | None, *, fallback_key: str = "", max_keywords: int = 3) -> str:
    if not info:
        return fallback_key or "?"
    keywords = [str(item) for item in (info.get("keywords") or []) if item]
    if not keywords:
        return str(info.get("key") or fallback_key or "?")
    return " / ".join(keywords[:max_keywords])


def infos_by_key(infos: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for info in infos:
        key = info.get("key")
        if isinstance(key, str) and key:
            out[key] = info
    return out


def labels_for_keys(
    keys: list[str],
    by_key: dict[str, dict[str, Any]],
    *,
    max_keywords: int = 2,
) -> list[str]:
    return [keyword_label(by_key.get(key), fallback_key=key, max_keywords=max_keywords) for key in keys]


def format_keyword_lines(labels: list[str], *, per_row: int = KEYWORDS_PER_ROW) -> str:
    if not labels:
        return "（无）"
    rows: list[str] = []
    for index in range(0, len(labels), per_row):
        rows.append("、".join(labels[index : index + per_row]))
    return "\n".join(rows)


def format_need_count(min_count: int, max_count: int) -> str:
    if max_count >= UNLIMITED_COUNT:
        return f"{min_count}+" if min_count else "不限"
    if min_count == max_count:
        return str(min_count)
    return f"{min_count} ~ {max_count}"


def format_quoted_join(items: list[Any]) -> str:
    quoted = [f'"{item}"' for item in items if item is not None and str(item)]
    return "、".join(quoted) if quoted else "（无）"


def format_keys_list(keys: list[str], *, limit: int = LIST_LIMIT) -> str:
    """兼容旧调用：仅有 key 列表时的纯文本。"""
    total = len(keys)
    shown = keys[:limit]
    body = "、".join(shown) if shown else "（无）"
    if total > limit:
        return f"{body}\n共 {total} 个，发送「牛牛表情搜索 + 关键词」查找更多。"
    return f"{body}\n共 {total} 个。"


def format_infos_list_text(infos: list[dict[str, Any]]) -> str:
    labels = [primary_keyword(info) for info in infos]
    body = format_keyword_lines(labels)
    return f"{body}\n共 {len(infos)} 个。\n发送「牛牛表情 + 关键词」制作；发送「牛牛表情搜索 + 关键词」查找。"


def format_search_result(keys: list[str], *, limit: int = SEARCH_LIMIT) -> str:
    if not keys:
        return "没有找到相关表情！"
    shown = keys[:limit]
    text = "、".join(shown)
    if len(keys) > limit:
        text += f"\n（仅显示前 {limit} 个，共 {len(keys)} 个）"
    return text


def format_search_labels(labels: list[str], *, total: int, limit: int = SEARCH_LIMIT) -> str:
    if not labels:
        return "没有找到相关表情！"
    shown = labels[:limit]
    text = format_keyword_lines(shown)
    if total > limit:
        text += f"\n（仅显示前 {limit} 个，共 {total} 个）"
    return text


def format_info_text(key: str, info: dict) -> str:
    params = info.get("params") or {}
    min_images = int(params.get("min_images", 0))
    max_images = int(params.get("max_images", UNLIMITED_COUNT))
    min_texts = int(params.get("min_texts", 0))
    max_texts = int(params.get("max_texts", UNLIMITED_COUNT))
    keywords = info.get("keywords") or []
    tags = info.get("tags") or []
    default_texts = params.get("default_texts") or []

    lines = [
        f"表情名：{key}",
        f"关键词：{format_quoted_join(list(keywords))}",
    ]
    if tags:
        lines.append(f"标签：{format_quoted_join(list(tags))}")
    lines.append(f"需要图片数目：{format_need_count(min_images, max_images)}")
    lines.append(f"需要文字数目：{format_need_count(min_texts, max_texts)}")
    if default_texts:
        lines.append(f"默认文字：[{format_quoted_join(list(default_texts))}]")
    return "\n".join(lines)


def split_image_sources(
    sources: list[tuple[str, str | bytes]],
) -> tuple[list[str], list[bytes]]:
    urls: list[str] = []
    blobs: list[bytes] = []
    for _name, source in sources:
        if isinstance(source, bytes):
            blobs.append(source)
        elif isinstance(source, str) and source.startswith(("http://", "https://")):
            urls.append(source)
    return urls, blobs


def strip_avatar_tokens(texts: list[str]) -> list[str]:
    """去掉「自己」等取头像口令，避免计入模板文字数量。"""
    out: list[str] = []
    for raw in texts:
        text = str(raw or "").replace("自己", " ").strip()
        if text:
            out.append(text)
    return out


_INTENT_NOISE_PHRASES = (
    "牛牛表情推荐",
    "牛牛表情搜索",
    "牛牛表情列表",
    "牛牛表情",
    "表情包",
    "表情模板",
)
_INTENT_NOISE_TOKENS = frozenset({"牛牛", "表情", "模板", "推荐", "搜索", "制作", "自己"})


def sanitize_intent_query(query: str) -> str:
    """清洗推荐/搜索意图：去掉「自己」与口令噪声，保留真正关键词。"""
    text = str(query or "").strip()
    if not text:
        return ""
    for phrase in _INTENT_NOISE_PHRASES:
        text = text.replace(phrase, " ")
    text = text.replace("自己", " ")
    tokens = [tok for tok in text.split() if tok and tok not in _INTENT_NOISE_TOKENS]
    return " ".join(tokens).strip()
