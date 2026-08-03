"""短文案常量，供 handlers 复用。语气贴近 nonebot-plugin-memes。"""

NEED_API = "请先在插件配置填写 meme-generator-rs 的 API 地址（如 http://127.0.0.1:2233）。"
DISABLED = "表情制作已关闭，可在插件配置中重新启用。"
USAGE_SEARCH = "发送「牛牛表情搜索 + 关键词」查找相关表情"
USAGE_INFO = "发送「牛牛表情详情 + 关键词」查看表情参数和预览"
USAGE_MAKE = (
    "发送「牛牛表情 + 关键词 + 图片/文字」制作表情\n"
    "可使用「自己」「@某人」获取头像作为图片，也可附图或回复带图\n"
    "纯文字模板（如举牌）里，「自己」/@某人 会取昵称当牌子上的字"
)
USAGE_RECOMMEND = (
    "发送「牛牛表情推荐 + 意图描述」选型并尽量出图\n"
    "可附图、@某人 或「自己」提供头像；纯文字模板则取昵称作文案"
)
BACKEND_ERROR = "表情服务暂时不可用，请稍后再试。"
UNKNOWN_TEMPLATE = "没有找到相关表情！可换关键词，或发送「牛牛表情搜索 + 关键词」查找。"
PARAMS_MISMATCH = "图片或文字数量不符，请发送「牛牛表情详情 + 关键词」查看要求。"
RECOMMEND_NO_MATCH = "没有找到合适的表情！可换说法，或发送「牛牛表情搜索 + 关键词」查找。"
INFO_PREVIEW_LABEL = "表情预览："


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
) -> str:
    min_images = int(params.get("min_images", 0))
    max_images = int(params.get("max_images", 999))
    min_texts = int(params.get("min_texts", 0))
    max_texts = int(params.get("max_texts", 999))

    lines: list[str] = []
    if not (min_images <= n_images <= max_images):
        lines.append(
            f"图片数量不符，应为 {format_param_range(min_images, max_images)}，"
            f"实际传入 {n_images}"
        )
    if not (min_texts <= n_texts <= max_texts):
        lines.append(
            f"文字数量不符，应为 {format_param_range(min_texts, max_texts)}，"
            f"实际传入 {n_texts}"
        )
    if not lines:
        return PARAMS_MISMATCH
    if max_images == 0:
        lines.append("本模板只要文字：@某人 /「自己」会取昵称作文案；请用空格把文字分成多段。")
    else:
        lines.append("附图、@某人 或「自己」会作为图片；文字请用空格分成多段。")
    return "\n".join(lines)
