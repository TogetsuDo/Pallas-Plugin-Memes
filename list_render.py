"""表情列表成图：PIL 多列目录（不依赖 help markdown）。"""

from __future__ import annotations

import io
import operator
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


def list_entries(infos: list[dict[str, Any]]) -> list[tuple[str, bool]]:
    """(主关键词, 是否需要图片)。"""
    entries: list[tuple[str, bool]] = []
    for info in infos:
        keywords = info.get("keywords") or []
        label = str(keywords[0]) if keywords else str(info.get("key") or "?")
        need_image = int((info.get("params") or {}).get("min_images", 0)) > 0
        entries.append((label, need_image))
    entries.sort(key=operator.itemgetter(0))
    return entries


def render_catalog_image(
    entries: list[tuple[str, bool]],
    *,
    title: str = "牛牛表情列表",
    hint: str | None = None,
) -> bytes | None:
    from PIL import Image, ImageDraw, ImageFont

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

    title_font = load_font(32)
    body_font = load_font(20)
    hint_font = load_font(16)

    width = 980
    margin_x = 36
    header_h = 76
    margin_top = header_h + 40
    margin_bottom = 44
    cols = 4
    col_gap = 20
    row_h = 32
    dot_r = 4
    text_pad = 14
    usable = width - 2 * margin_x - (cols - 1) * col_gap
    col_w = usable // cols
    rows = (len(entries) + cols - 1) // cols
    height = margin_top + rows * row_h + margin_bottom

    if hint is None:
        hint = f"纯文字 · 共 {len(entries)} 个 · 发送「牛牛表情 + 关键词」制作"

    image = Image.new("RGB", (width, height), (250, 248, 244))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (16, header_h + 4, width - 16, height - 16),
        radius=16,
        fill=(255, 255, 255),
    )
    draw.rectangle((0, 0, width, header_h), fill=(28, 33, 40))
    draw.text((margin_x, 20), title, font=title_font, fill=(255, 255, 255))

    legend_y = header_h + 10
    draw.ellipse((margin_x, legend_y + 6, margin_x + 8, legend_y + 14), fill=(52, 120, 246))
    draw.text((margin_x + 14, legend_y), "需要图片", font=hint_font, fill=(90, 90, 90))
    draw.ellipse((margin_x + 110, legend_y + 6, margin_x + 118, legend_y + 14), fill=(180, 180, 180))
    draw.text((margin_x + 124, legend_y), hint, font=hint_font, fill=(90, 90, 90))

    for col in range(1, cols):
        x = margin_x + col * (col_w + col_gap) - col_gap // 2
        draw.line((x, margin_top, x, height - margin_bottom), fill=(236, 232, 224), width=1)

    for index, (label, need_image) in enumerate(entries):
        col = index % cols
        row = index // cols
        x = margin_x + col * (col_w + col_gap)
        y = margin_top + row * row_h
        cx = x + dot_r
        cy = y + 10
        draw.ellipse(
            (cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r),
            fill=(52, 120, 246) if need_image else (190, 190, 190),
        )
        text = label
        max_w = col_w - text_pad - 4
        while draw.textbbox((0, 0), text, font=body_font)[2] > max_w and len(text) > 2:
            text = text[:-2] + "…"
        draw.text((x + text_pad, y), text, font=body_font, fill=(28, 28, 28))

    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render_infos_catalog(infos: list[dict[str, Any]]) -> bytes | None:
    try:
        return render_catalog_image(list_entries(infos))
    except Exception as err:
        logger.warning("memes list PIL render failed: {}", err)
        return None
