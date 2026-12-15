from nonebot.plugin import PluginMetadata

from pallas.api.commands import (
    command_limit_list,
    command_limit_row,
    command_perm_list,
    command_perm_row,
)
from pallas.api.metadata import (
    PLUGIN_EXTRA_VERSION,
    PLUGIN_HOMEPAGE,
    PLUGIN_MENU_TEMPLATE,
    SCENE_BOTH,
    join_usage,
    knowledge_source_row,
    usage_line,
)
from pallas.api.platform import llm_command_tool_row

from . import config as _config  # noqa: F401
from . import handlers as _handlers  # noqa: F401

PLUGIN_ID = "memes"

__plugin_meta__ = PluginMetadata(
    name="牛牛表情",
    description="对接 meme-generator-rs，制作各种沙雕表情包。",
    usage=join_usage(
        usage_line("牛牛表情列表 / 表情包制作", "查看表情列表"),
        usage_line("牛牛表情搜索 关键词", "查找相关表情"),
        usage_line("牛牛表情详情 关键词", "查看参数和预览"),
        usage_line("牛牛表情推荐 想要的画面", "选模板，材料够则直接出图"),
        usage_line("牛牛表情 关键词 图片/文字", "制作表情；可用自己 / @某人取头像"),
    ),
    type="application",
    homepage=PLUGIN_HOMEPAGE,
    supported_adapters={"~onebot.v11"},
    extra={
        "help_tag": "fun",
        "version": "0.3.0",
        "menu_template": PLUGIN_MENU_TEMPLATE,
        "command_permissions": command_perm_list(
            command_perm_row(f"{PLUGIN_ID}.list", "牛牛表情列表", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.search", "牛牛表情搜索", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.info", "牛牛表情详情", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.recommend", "牛牛表情推荐", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.make", "牛牛表情", "everyone"),
        ),
        "command_limits": command_limit_list(
            command_limit_row(f"{PLUGIN_ID}.list", 5),
            command_limit_row(f"{PLUGIN_ID}.search", 3),
            command_limit_row(f"{PLUGIN_ID}.info", 3),
            command_limit_row(f"{PLUGIN_ID}.recommend", 5),
            command_limit_row(f"{PLUGIN_ID}.make", 3),
        ),
        "llm_tools": [
            llm_command_tool_row(
                name="memes.list",
                command_id=f"{PLUGIN_ID}.list",
                description="查看可用表情模板列表。只列名称，不制作图片。用户问「有哪些/都会啥表情」时用。",
                parameters={"type": "object", "properties": {}},
                command_template="牛牛表情列表",
                hints=["表情列表", "有哪些表情", "表情模板", "都会啥表情", "会哪些表情", "有啥表情"],
                visibility="deferred",
                source_segments="none",
                capabilities=["read_only"],
            ),
            llm_command_tool_row(
                name="memes.search",
                command_id=f"{PLUGIN_ID}.search",
                description=(
                    "仅按关键词查找模板名称，不会出图。"
                    "用户问「有没有…表情/模板」「有哪些××」或明确要搜索/查找时必须用本工具；"
                    "不要用推荐工具直接出图。"
                    "keyword 只填模板相关词，不要带「自己」「牛牛」「表情」。"
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "搜索词（如摸、吃）；不要写「自己」或口令前缀",
                        },
                    },
                    "required": ["keyword"],
                },
                command_template="牛牛表情搜索 {keyword}",
                hints=[
                    "表情搜索",
                    "搜表情",
                    "找表情",
                    "有没有这个表情",
                    "有没有表情",
                    "之类的表情",
                ],
                visibility="deferred",
                source_segments="none",
                capabilities=["read_only"],
            ),
            llm_command_tool_row(
                name="memes.recommend",
                command_id=f"{PLUGIN_ID}.recommend",
                description=(
                    "按用户意图推荐并制作表情包，材料够会直接出图。"
                    "用户说做个…、来个…、做成表情、meme、恶搞图时必须用本工具；"
                    "用户只是问有没有/有哪些模板时不要用，改用搜索或列表；"
                    "只是讨论表情、问表情来源/含义/看图内容时也不要调用。"
                    "intent 只写意图关键词；需要头像时由系统附带，不要把「自己」写进 intent。"
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "intent": {
                            "type": "string",
                            "description": "表情意图或关键词（如摸、滚），不要写「自己」或口令前缀",
                        },
                    },
                    "required": ["intent"],
                },
                command_template="牛牛表情推荐 {intent}",
                hints=[
                    "做表情",
                    "做个表情",
                    "牛牛做个",
                    "牛牛来个",
                    "表情包",
                    "meme",
                    "恶搞图",
                    "来个表情",
                    "摸表情",
                    "滚表情",
                ],
                source_segments="media",
            ),
        ],
        "knowledge_sources": [
            knowledge_source_row(
                source_id="memes.faq",
                title="牛牛表情说明",
                description="表情列表、搜索、制作与 AI 推荐",
                chunks=[
                    {
                        "title": "怎么做表情",
                        "content": (
                            "发送「牛牛表情 关键词」制作表情，例：牛牛表情 摸 @某人；"
                            "可使用「自己」「@某人」取头像，也可附图或回复带图；"
                            "纯文字模板（如举牌）会取昵称当文字。"
                            "不确定模板时发送「牛牛表情推荐 想要的画面」，材料够会直接出图。"
                        ),
                        "keywords": "表情,meme,做表情,表情包,牛牛表情",
                    },
                    {
                        "title": "AI 推荐与工具",
                        "content": (
                            "只有用户明确要做或推荐表情时才调用 memes.recommend，并带上 intent；"
                            "只是讨论表情、问来源/含义/看图内容时不要调用。"
                            "需要头像时请让用户在「牛牛表情推荐」口令消息里附图或 @，"
                            "工具派发目前不附带原消息图片。"
                        ),
                        "keywords": "推荐,AI,工具,memes.recommend",
                    },
                ],
            ),
        ],
        "menu_data": [
            {
                "func": "表情列表",
                "group": "查询与推荐",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情列表 / 表情包制作",
                "command_permission": f"{PLUGIN_ID}.list",
                "brief_des": "查看表情列表",
                "detail_des": "需在插件配置填写 meme-generator-rs 的 API 地址。",
            },
            {
                "func": "表情搜索",
                "group": "查询与推荐",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情搜索 关键词",
                "command_permission": f"{PLUGIN_ID}.search",
                "brief_des": "查找相关表情",
                "detail_des": "按关键词或标签模糊搜索。",
            },
            {
                "func": "表情详情",
                "group": "查询与推荐",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情详情 关键词",
                "command_permission": f"{PLUGIN_ID}.info",
                "brief_des": "查看参数和预览",
                "detail_des": "显示需要图片/文字数目，并尽量附预览图。",
            },
            {
                "func": "表情推荐",
                "group": "查询与推荐",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情推荐 意图",
                "command_permission": f"{PLUGIN_ID}.recommend",
                "brief_des": "选模板并尽量出图",
                "detail_des": "按描述选模板；材料不够时提示还缺什么。",
            },
            {
                "func": "制作表情",
                "group": "制作表情",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情 关键词 图片/文字",
                "command_permission": f"{PLUGIN_ID}.make",
                "brief_des": "制作表情包",
                "detail_des": "支持文字、图片、回复带图；「自己」「@某人」取头像，纯文字模板取昵称。",
            },
        ],
        "reload_policy": "metadata",
        "upstream_version": PLUGIN_EXTRA_VERSION,
    },
)
