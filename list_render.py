"""表情列表成图：PIL 多列目录（不依赖 help markdown）。"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from nonebot import logger

_FONT_CANDIDATES = (
    "resource/fonts/SourceHanSerifCN-Regular.otf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
)

_CANVAS_WIDTH = 900
_MARGIN_X = 36
_TITLE_BAR_H = 76
_ROW_H = 40
_SECTION_HEADER_H = 42
_SECTION_GAP = 18
_FOOTER_H = 52
_COLS = 3
_COL_GAP = 24
_DOT_R = 5
_TEXT_PAD = 16
_TITLE_FONT_SIZE = 34
_BODY_FONT_SIZE = 28
_HINT_FONT_SIZE = 16
_COUNT_FONT_SIZE = 18
_SECTION_FONT_SIZE = 23
_SECTION_HINT_FONT_SIZE = 15
PAGE_SIZE = 150
_IMAGE_COLOR = (52, 120, 246)
_TEXT_COLOR = (156, 160, 168)
_FOOTER_HINT = "制作：牛牛表情 关键词 · 搜索：牛牛表情搜索 关键词 · 详情：牛牛表情详情 关键词"


def has_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in str(text or ""))


def resolve_font_path() -> Path | None:
    roots: list[Path] = []
    try:
        from pallas.api.config import repo_root

        roots.append(Path(repo_root()))
    except Exception:
        pass
    roots.append(Path.cwd())

    for candidate in _FONT_CANDIDATES:
        path = Path(candidate)
        if not path.is_absolute():
            for root in roots:
                full = root / candidate
                if full.is_file():
                    return full
            continue
        if path.is_file():
            return path
    return None


def display_keyword(info: dict[str, Any]) -> str:
    """优先展示中文关键词；纯英文模板仍用原主关键词。"""
    keywords = [str(item).strip() for item in (info.get("keywords") or []) if str(item).strip()]
    if not keywords:
        return str(info.get("key") or "?")
    for keyword in keywords:
        if has_cjk(keyword):
            return keyword
    return keywords[0]


def list_entries(infos: list[dict[str, Any]]) -> list[tuple[str, bool]]:
    """(主关键词, 是否需要图片)；中文标签优先，纯 ASCII 标签靠后。"""
    entries: list[tuple[str, bool]] = []
    for info in infos:
        label = display_keyword(info)
        need_image = int((info.get("params") or {}).get("min_images", 0)) > 0
        entries.append((label, need_image))
    entries.sort(
        key=lambda item: (
            not has_cjk(item[0]),
            item[0].casefold() if not has_cjk(item[0]) else item[0],
        )
    )
    return entries


def fit_label(draw: Any, text: str, font: Any, max_width: int) -> str:
    if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
        return text
    trimmed = text
    while len(trimmed) > 1:
        trimmed = trimmed[:-1]
        candidate = f"{trimmed}…"
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            return candidate
    return "…"


def paginate_entries(
    entries: list[tuple[str, bool]],
    *,
    page_size: int = PAGE_SIZE,
) -> list[list[tuple[str, bool]]]:
    if not entries:
        return [[]]
    if page_size <= 0 or len(entries) <= page_size:
        return [list(entries)]
    return [list(entries[start : start + page_size]) for start in range(0, len(entries), page_size)]


def render_catalog_image(
    entries: list[tuple[str, bool]],
    *,
    title: str = "牛牛表情列表",
    hint: str | None = None,
    page: tuple[int, int] | None = None,
    total_count: int | None = None,
) -> bytes | None:
    from PIL import Image, ImageDraw, ImageFont

    total = len(entries) if total_count is None else int(total_count)
    if not entries:
        entries = [("（无）", False)]

    font_path = resolve_font_path()
    if font_path is None:
        return None

    def load_font(size: int) -> ImageFont.ImageFont:
        if font_path is None:
            return ImageFont.load_default()
        try:
            return ImageFont.truetype(str(font_path), size=size)
        except OSError:
            return ImageFont.load_default()

    title_font = load_font(_TITLE_FONT_SIZE)
    body_font = load_font(_BODY_FONT_SIZE)
    hint_font = load_font(_HINT_FONT_SIZE)
    count_font = load_font(_COUNT_FONT_SIZE)
    section_font = load_font(_SECTION_FONT_SIZE)
    section_hint_font = load_font(_SECTION_HINT_FONT_SIZE)

    text_entries = [entry for entry in entries if not entry[1]]
    image_entries = [entry for entry in entries if entry[1]]
    sections = [
        ("纯文字模板", "不用发图，直接写文字", _TEXT_COLOR, text_entries),
        ("需要图片", "发图 / @某人 /「自己」带头像", _IMAGE_COLOR, image_entries),
    ]
    active_sections = [section for section in sections if section[3]]

    cols = _COLS
    col_gap = _COL_GAP
    row_h = _ROW_H
    margin_x = _MARGIN_X
    width = _CANVAS_WIDTH
    header_h = _TITLE_BAR_H
    sections_top = header_h + 58
    usable = width - 2 * margin_x - (cols - 1) * col_gap
    col_w = usable // cols
    footer_text = hint if hint is not None else _FOOTER_HINT

    content_y = sections_top
    layout: list[tuple[tuple[str, str, tuple[int, int, int], list[tuple[str, bool]]], int, int]] = []
    for index, section in enumerate(active_sections):
        entries_count = len(section[3])
        rows = (entries_count + cols - 1) // cols
        layout.append((section, content_y, rows))
        content_y += _SECTION_HEADER_H + rows * row_h
        if index < len(active_sections) - 1:
            content_y += _SECTION_GAP
    footer_top = content_y + 6
    height = footer_top + _FOOTER_H + 28

    image = Image.new("RGB", (width, height), (250, 248, 244))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (16, header_h + 4, width - 16, height - 16),
        radius=16,
        fill=(255, 255, 255),
        outline=(233, 229, 222),
        width=1,
    )
    draw.rectangle((0, 0, width, header_h), fill=(28, 33, 40))
    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_h = title_bbox[3] - title_bbox[1]
    draw.text(
        (margin_x, (header_h - title_h) // 2 - title_bbox[1]),
        title,
        font=title_font,
        fill=(255, 255, 255),
    )
    if page and page[1] > 1:
        count_text = f"第 {page[0]}/{page[1]} 页 · 共 {total} 个"
    else:
        count_text = f"共 {total} 个"
    count_bbox = draw.textbbox((0, 0), count_text, font=count_font)
    count_w = count_bbox[2] - count_bbox[0]
    count_h = count_bbox[3] - count_bbox[1]
    draw.text(
        (width - margin_x - count_w, (header_h - count_h) // 2 - count_bbox[1]),
        count_text,
        font=count_font,
        fill=(190, 196, 204),
    )

    legend_y = header_h + 17
    legend_x = margin_x
    legend_items = [
        ("需要图片", len(image_entries), _IMAGE_COLOR),
        ("纯文字", len(text_entries), _TEXT_COLOR),
    ]
    for label, count, color in legend_items:
        draw.ellipse(
            (legend_x, legend_y + 5, legend_x + 10, legend_y + 15),
            fill=color,
        )
        legend_text = f"{label} {count}"
        draw.text((legend_x + 16, legend_y), legend_text, font=hint_font, fill=(90, 94, 100))
        text_w = draw.textbbox((0, 0), legend_text, font=hint_font)[2]
        legend_x += 16 + text_w + 28

    for section, section_y, rows in layout:
        section_title, section_hint, accent, section_entries = section
        count = len(section_entries)
        draw.rounded_rectangle(
            (margin_x, section_y + 3, margin_x + 7, section_y + 23),
            radius=3,
            fill=accent,
        )
        draw.text(
            (margin_x + 17, section_y + 1),
            f"{section_title} · {count}",
            font=section_font,
            fill=(32, 35, 40),
        )
        hint_w = draw.textbbox((0, 0), section_hint, font=section_hint_font)[2]
        draw.text(
            (width - margin_x - hint_w, section_y + 6),
            section_hint,
            font=section_hint_font,
            fill=(140, 144, 150),
        )

        rows_top = section_y + _SECTION_HEADER_H
        rows_bottom = rows_top + rows * row_h
        for row_index in range(rows):
            if row_index % 2 == 0:
                continue
            band_top = rows_top + row_index * row_h
            draw.rectangle(
                (margin_x - 10, band_top, width - margin_x + 10, band_top + row_h - 1),
                fill=(249, 248, 245),
            )
        for col in range(1, cols):
            x = margin_x + col * (col_w + col_gap) - col_gap // 2
            draw.line((x, rows_top, x, rows_bottom), fill=(236, 232, 224), width=1)

        for index, (label, _need_image) in enumerate(section_entries):
            col = index % cols
            row = index // cols
            x = margin_x + col * (col_w + col_gap)
            y = rows_top + row * row_h
            cx = x + _DOT_R
            cy = y + row_h // 2
            draw.ellipse(
                (cx - _DOT_R, cy - _DOT_R, cx + _DOT_R, cy + _DOT_R),
                fill=accent,
            )
            text = fit_label(draw, label, body_font, col_w - _TEXT_PAD - 4)
            text_bbox = draw.textbbox((0, 0), text, font=body_font)
            text_h = text_bbox[3] - text_bbox[1]
            draw.text(
                (x + _TEXT_PAD, y + (row_h - text_h) // 2 - text_bbox[1]),
                text,
                font=body_font,
                fill=(28, 28, 28),
            )

    draw.line(
        (margin_x, footer_top, width - margin_x, footer_top),
        fill=(233, 229, 222),
        width=1,
    )
    footer_bbox = draw.textbbox((0, 0), footer_text, font=hint_font)
    footer_w = footer_bbox[2] - footer_bbox[0]
    footer_x = max(margin_x, (width - footer_w) // 2)
    draw.text((footer_x, footer_top + 18), footer_text, font=hint_font, fill=(105, 109, 116))

    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render_infos_catalog_pages(
    infos: list[dict[str, Any]],
    *,
    page_size: int = PAGE_SIZE,
) -> list[bytes]:
    try:
        entries = list_entries(infos)
        pages = paginate_entries(entries, page_size=page_size)
        total_pages = len(pages)
        total_count = len(entries)
        rendered: list[bytes] = []
        for index, page_entries in enumerate(pages, start=1):
            data = render_catalog_image(
                page_entries,
                page=(index, total_pages) if total_pages > 1 else None,
                total_count=total_count,
            )
            if data is None:
                return []
            rendered.append(data)
        return rendered
    except Exception as err:
        logger.warning("memes list PIL render failed: {}", err)
        return []


def render_infos_catalog(infos: list[dict[str, Any]]) -> bytes | None:
    try:
        return render_catalog_image(list_entries(infos))
    except Exception as err:
        logger.warning("memes list PIL render failed: {}", err)
        return None


def build_forward_nodes(
    bot_id: int | str,
    images: list[bytes],
    *,
    name: str = "牛牛表情",
) -> list[dict[str, Any]]:
    from nonebot.adapters.onebot.v11 import Message, MessageSegment

    return [
        {
            "type": "node",
            "data": {
                "name": name,
                "uin": str(bot_id),
                "content": str(Message(MessageSegment.image(image))),
            },
        }
        for image in images
    ]
