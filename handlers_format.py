from __future__ import annotations

from typing import Any

try:
    from .replies import format_search_no_result
except ImportError:  # pragma: no cover - flat pytest via conftest sys.path
    from replies import format_search_no_result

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
        return f"{body}\n共 {total} 个，发「牛牛表情搜索 关键词」查找更多。"
    return f"{body}\n共 {total} 个。"


def format_infos_list_text(infos: list[dict[str, Any]]) -> str:
    labels = [primary_keyword(info) for info in infos]
    body = format_keyword_lines(labels)
    return f"{body}\n共 {len(infos)} 个 · 发「牛牛表情 关键词」制作"


def format_search_result(keys: list[str], *, limit: int = SEARCH_LIMIT) -> str:
    if not keys:
        return format_search_no_result()
    shown = keys[:limit]
    text = "、".join(shown)
    if len(keys) > limit:
        text += f"\n（仅显示前 {limit} 个，共 {len(keys)} 个）"
    return text


def format_search_labels(
    labels: list[str],
    *,
    total: int,
    limit: int = SEARCH_LIMIT,
    query: str = "",
) -> str:
    if not labels:
        return format_search_no_result(query)
    shown = labels[:limit]
    text = f"找到 {max(total, len(labels))} 个：\n{format_keyword_lines(shown)}"
    if total > limit:
        text += f"\n（仅展示前 {limit} 个）"
    text += "\n发「牛牛表情 关键词」制作"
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


def suggest_keyword_labels(
    infos: list[dict[str, Any]],
    query: str,
    *,
    limit: int = 3,
) -> list[str]:
    """按包含关系与共同字找相近模板关键词，失败时给用户下一步提示。"""
    target = "".join(str(query or "").split()).lower()
    if not target:
        return []
    target_chars = set(target)
    scored: list[tuple[int, str]] = []
    seen: set[str] = set()
    for info in infos:
        keywords = [str(item).strip() for item in (info.get("keywords") or []) if str(item).strip()]
        if not keywords:
            continue
        best = 0
        for keyword in keywords:
            lowered = keyword.lower()
            if not lowered:
                continue
            if lowered in target:
                score = 1000 + len(lowered) * 10 - abs(len(target) - len(lowered))
            elif target in lowered:
                score = 900 + len(target) * 10 - (len(lowered) - len(target))
            else:
                shared = len(set(lowered) & target_chars)
                score = shared * 10
                if shared >= 2 and shared * 4 >= len(lowered) * 3:
                    score += 20
            best = max(best, score)
        label = keywords[0]
        if best >= 30 and label not in seen:
            seen.add(label)
            scored.append((best, label))
    scored.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
    return [label for _score, label in scored[:limit]]


_INTENT_NOISE_PHRASES = (
    "牛牛表情推荐",
    "牛牛表情搜索",
    "牛牛表情列表",
    "牛牛表情包",
    "牛牛表情",
    "表情包制作",
    "表情包",
    "表情模板",
)
_INTENT_NOISE_TOKENS = frozenset({
    "牛牛",
    "表情",
    "模板",
    "推荐",
    "搜索",
    "制作",
    "自己",
    "关键词",
})
_EDGE_PUNCTUATION = "+＋,，、。.;；:：!！?？~～…\"'“”‘’()（）[]【】<>《》"


def strip_edge_punctuation(token: str) -> str:
    return str(token or "").strip(_EDGE_PUNCTUATION).strip()


def sanitize_intent_query(query: str) -> str:
    """清洗推荐/搜索意图：去掉口令噪声、分隔符与占位词，保留真正关键词。"""
    text = str(query or "").strip().replace("＋", "+")
    if not text:
        return ""
    for phrase in _INTENT_NOISE_PHRASES:
        text = text.replace(phrase, " ")
    text = text.replace("自己", " ").replace("+", " ")
    tokens = [
        cleaned
        for tok in text.split()
        if (cleaned := strip_edge_punctuation(tok)) and cleaned not in _INTENT_NOISE_TOKENS
    ]
    return " ".join(tokens).strip()
