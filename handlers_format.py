from __future__ import annotations

LIST_LIMIT = 30
SEARCH_LIMIT = 40
UNLIMITED_COUNT = 999


def format_count(value: int) -> str | int:
    if value >= UNLIMITED_COUNT:
        return "不限"
    return value


def format_keys_list(keys: list[str], *, limit: int = LIST_LIMIT) -> str:
    total = len(keys)
    shown = keys[:limit]
    body = "、".join(shown) if shown else "（无）"
    if total > limit:
        return f"{body}\n共 {total} 个，请用「牛牛表情搜索」查找更多。"
    return f"{body}\n共 {total} 个。"


def format_search_result(keys: list[str], *, limit: int = SEARCH_LIMIT) -> str:
    if not keys:
        return "未找到匹配模板。"
    shown = keys[:limit]
    text = "、".join(shown)
    if len(keys) > limit:
        text += f"\n（仅显示前 {limit} 个，共 {len(keys)} 个）"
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
