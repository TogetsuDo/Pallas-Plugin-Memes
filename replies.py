"""短文案常量，供 handlers 复用。"""

NEED_API = "请先在插件配置填写 meme-generator-rs 的 API 地址（如 http://127.0.0.1:2233）。"
DISABLED = "表情制作已关闭，可在插件配置中重新启用。"
USAGE_SEARCH = "用法：牛牛表情搜索 <关键词>"
USAGE_INFO = "用法：牛牛表情详情 <关键词或模板名>"
USAGE_MAKE = "用法：牛牛表情 <关键词> [文字…]（可附图、@或回复带图）"
USAGE_RECOMMEND = "用法：牛牛表情推荐 <意图描述>（可附图、@或「自己」）"
BACKEND_ERROR = "表情服务暂时不可用，请稍后再试。"
UNKNOWN_TEMPLATE = "未找到匹配的表情模板，请换关键词或用「牛牛表情搜索」查找。"
PARAMS_MISMATCH = "图片或文字数量与模板要求不符，请查看「牛牛表情详情」。"
RECOMMEND_NO_MATCH = "没有合适的表情模板，可换说法或用「牛牛表情搜索」。"


def format_params_mismatch(params: dict) -> str:
    min_images = int(params.get("min_images", 0))
    max_images = int(params.get("max_images", 999))
    min_texts = int(params.get("min_texts", 0))
    max_texts = int(params.get("max_texts", 999))

    def _range(lo: int, hi: int) -> str:
        if hi >= 999:
            return f"{lo}+" if lo else "不限"
        if lo == hi:
            return str(lo)
        return f"{lo}–{hi}"

    return (
        f"参数不符：需要图片 {_range(min_images, max_images)} 张、"
        f"文字 {_range(min_texts, max_texts)} 段。"
        "可附图、@ 或「自己」；详情用「牛牛表情详情 <关键词>」。"
    )
