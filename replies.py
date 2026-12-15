"""用户可见短文案与提示格式化，供 handlers / recommend 复用。"""

NEED_API = "表情功能还没配置：请在插件设置里填写 meme-generator-rs 的 API 地址。"
DISABLED = "表情功能已关闭，可在插件设置里重新启用。"
USAGE_SEARCH = "发「牛牛表情搜索 摸」查找模板"
USAGE_INFO = "发「牛牛表情详情 摸」查看需要几张图、几段字"
USAGE_MAKE = (
    "发「牛牛表情 关键词」，例：牛牛表情 摸 @某人\n"
    "可附图片、回复带图或用「自己」/@某人 带头像；纯文字模板会取昵称当文字"
)
USAGE_RECOMMEND = (
    "发「牛牛表情推荐 想要的画面」，例：牛牛表情推荐 嘲讽摸头\n"
    "可附图片、@某人 或「自己」；材料够就直接出图"
)
BACKEND_ERROR = "表情服务暂时不可用，稍后再试试。"
PARAMS_MISMATCH = "图片或文字数量不符，发「牛牛表情详情 关键词」查看要求。"
INFO_PREVIEW_LABEL = "预览："


def short_query(query: str, *, limit: int = 20) -> str:
    text = " ".join(str(query or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def format_unknown_template(
    query: str,
    *,
    suggestions: list[str] | tuple[str, ...] = (),
) -> str:
    name = short_query(query)
    head = f"没找到「{name}」这个表情" if name else "没找到这个表情"
    labels = [str(item).strip() for item in suggestions if str(item).strip()]
    if labels:
        return (
            f"{head}。\n"
            f"相近的：{'、'.join(labels[:4])}\n"
            f"发「牛牛表情 {labels[0]}」试试"
        )
    return f"{head}。\n发「牛牛表情列表」看全部关键词，例：牛牛表情 摸 @某人"


def format_search_no_result(query: str = "") -> str:
    name = short_query(query)
    if name:
        return f"没找到和「{name}」相关的表情，换个词试试，或发「牛牛表情列表」看全部。"
    return "没找到相关表情，换个词试试，或发「牛牛表情列表」看全部。"


def format_recommend_no_match(query: str = "") -> str:
    name = short_query(query)
    if name:
        return f"没找到和「{name}」比较搭的表情，换个说法试试；也可以发「牛牛表情列表」看看全部。"
    return "没找到合适的表情，换个说法试试；也可以发「牛牛表情列表」看看全部。"


def format_param_range(lo: int, hi: int) -> str:
    if hi >= 999:
        return f"{lo}+" if lo else "不限"
    if lo == hi:
        return str(lo)
    return f"{lo} ~ {hi}"


def format_params_mismatch(
    params: dict,
    *,
    n_images: int,
    n_texts: int,
    label: str = "",
) -> str:
    min_images = int(params.get("min_images", 0))
    max_images = int(params.get("max_images", 999))
    min_texts = int(params.get("min_texts", 0))
    max_texts = int(params.get("max_texts", 999))

    img_ok = min_images <= n_images <= max_images
    txt_ok = min_texts <= n_texts <= max_texts
    if img_ok and txt_ok:
        return PARAMS_MISMATCH

    if not img_ok and not txt_ok:
        need = (
            f"需要图片 {format_param_range(min_images, max_images)} 张、"
            f"文字 {format_param_range(min_texts, max_texts)} 段"
        )
        actual = f"现在有 {n_images} 张图、{n_texts} 段文字"
    elif not img_ok:
        need = f"需要图片 {format_param_range(min_images, max_images)} 张"
        actual = f"现在有 {n_images} 张图"
    else:
        need = f"需要文字 {format_param_range(min_texts, max_texts)} 段"
        actual = f"现在有 {n_texts} 段文字"

    lines = [f"{need}，{actual}。"]
    name = str(label or "").strip()
    if max_images == 0:
        if name:
            lines.append(
                f"纯文字模板：发「牛牛表情 {name} 要写的字」，多个词用空格分开；"
                "@某人 /「自己」会取昵称当文字。"
            )
        else:
            lines.append(
                "纯文字模板：发「牛牛表情 关键词 要写的字」，多个词用空格分开；"
                "@某人 /「自己」会取昵称当文字。"
            )
    else:
        example_parts = [f"牛牛表情 {name}" if name else "牛牛表情 关键词"]
        example_parts.extend("@某人" for _ in range(min(min_images, 3)))
        if min_texts > 0:
            example_parts.append("要写的字")
        example = " ".join(example_parts)
        lines.append(f"发图、@某人 或「自己」都会当图片；文字用空格分开，例：{example}")
    return "\n".join(lines)
