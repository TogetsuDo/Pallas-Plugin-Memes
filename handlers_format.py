from __future__ import annotations

from typing import Any

LIST_LIMIT = 30
SEARCH_LIMIT = 40
UNLIMITED_COUNT = 999
KEYWORDS_PER_ROW = 8


def format_count(value: int) -> str | int:
    if value >= UNLIMITED_COUNT:
        return "不限"
    return value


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
    return [
        keyword_label(by_key.get(key), fallback_key=key, max_keywords=max_keywords) for key in keys
    ]


def format_keyword_lines(labels: list[str], *, per_row: int = KEYWORDS_PER_ROW) -> str:
    if not labels:
        return "（无）"
    rows: list[str] = []
    for index in range(0, len(labels), per_row):
        rows.append("、".join(labels[index : index + per_row]))
    return "\n".join(rows)


def format_keys_list(keys: list[str], *, limit: int = LIST_LIMIT) -> str:
    """兼容旧调用：仅有 key 列表时的纯文本。"""
    total = len(keys)
    shown = keys[:limit]
    body = "、".join(shown) if shown else "（无）"
    if total > limit:
        return f"{body}\n共 {total} 个，请用「牛牛表情搜索」查找更多。"
    return f"{body}\n共 {total} 个。"


def format_infos_list_text(infos: list[dict[str, Any]]) -> str:
    labels = [primary_keyword(info) for info in infos]
    body = format_keyword_lines(labels)
    return (
        f"{body}\n共 {len(infos)} 个。"
        "发送「牛牛表情 <关键词>」制作；「牛牛表情搜索 <词>」查找。"
    )


def format_search_result(keys: list[str], *, limit: int = SEARCH_LIMIT) -> str:
    if not keys:
        return "未找到匹配模板。"
    shown = keys[:limit]
    text = "、".join(shown)
    if len(keys) > limit:
        text += f"\n（仅显示前 {limit} 个，共 {len(keys)} 个）"
    return text


def format_search_labels(labels: list[str], *, total: int, limit: int = SEARCH_LIMIT) -> str:
    if not labels:
        return "未找到匹配模板。"
    shown = labels[:limit]
    text = format_keyword_lines(shown)
    if total > limit:
        text += f"\n（仅显示前 {limit} 个，共 {total} 个）"
    return text


def format_info_text(key: str, info: dict) -> str:
    params = info.get("params") or {}
    min_images = int(params.get("min_images", 0))
    max_images = format_count(int(params.get("max_images", UNLIMITED_COUNT)))
    min_texts = int(params.get("min_texts", 0))
    max_texts = format_count(int(params.get("max_texts", UNLIMITED_COUNT)))
    keywords = info.get("keywords") or []
    kw_text = "、".join(str(item) for item in keywords) if keywords else "（无）"
    return (
        f"模板：{key}\n"
        f"图片：{min_images}–{max_images}\n"
        f"文字：{min_texts}–{max_texts}\n"
        f"关键词：{kw_text}"
    )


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
    return [t for t in texts if t != "自己"]
