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
    description="对接 meme-generator-rs，用口令搜索、制作与 AI 推荐表情包。",
    usage=join_usage(
        usage_line("牛牛表情列表 / 表情包制作", "查看可用表情"),
        usage_line("牛牛表情搜索 <词>", "按关键词搜索模板"),
        usage_line("牛牛表情详情 <词>", "查看参数与预览"),
        usage_line("牛牛表情推荐 <意图>", "AI 选型；材料够则直接出图"),
        usage_line("牛牛表情 <关键词> …", "制作表情；可附文字、图片、@或自己"),
    ),
    type="application",
    homepage=PLUGIN_HOMEPAGE,
    supported_adapters={"~onebot.v11"},
    extra={
        "help_tag": "fun",
        "version": "0.2.3",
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
                description="查看可用表情模板列表。",
                parameters={"type": "object", "properties": {}},
                command_template="牛牛表情列表",
                hints=["表情列表", "有哪些表情", "表情模板"],
            ),
            llm_command_tool_row(
                name="memes.search",
                command_id=f"{PLUGIN_ID}.search",
                description="按关键词搜索表情模板。",
                parameters={
                    "type": "object",
                    "properties": {
                        "keyword": {"type": "string", "description": "搜索词"},
                    },
                    "required": ["keyword"],
                },
                command_template="牛牛表情搜索 {keyword}",
                hints=["表情搜索", "搜表情", "找表情"],
            ),
            llm_command_tool_row(
                name="memes.recommend",
                command_id=f"{PLUGIN_ID}.recommend",
                description=(
                    "按用户意图推荐或制作表情包。用户想做表情、meme、恶搞图、"
                    "把某人做成表情时使用；材料够会直接出图。"
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "intent": {
                            "type": "string",
                            "description": "用户想要的表情意图或关键词，尽量保留原话",
                        },
                    },
                    "required": ["intent"],
                },
                command_template="牛牛表情推荐 {intent}",
                hints=["做表情", "表情包", "meme", "恶搞图", "来个表情"],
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
                            "发送「牛牛表情 <关键词>」并可附图、@ 或「自己」；"
                            "不确定模板时用「牛牛表情推荐 <意图>」，材料够会直接出图。"
                        ),
                        "keywords": "表情,meme,做表情,表情包,牛牛表情",
                    },
                    {
                        "title": "AI 推荐与工具",
                        "content": (
                            "闲聊里想做表情可调用 memes.recommend，并带上 intent；"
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
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情列表 / 表情包制作",
                "command_permission": f"{PLUGIN_ID}.list",
                "brief_des": "查看可用表情",
                "detail_des": "需在插件配置填写 meme-generator-rs 的 API 地址。",
            },
            {
                "func": "表情搜索",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情搜索 <词>",
                "command_permission": f"{PLUGIN_ID}.search",
                "brief_des": "搜索模板",
                "detail_des": "按关键词或标签模糊搜索。",
            },
            {
                "func": "表情详情",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情详情 <词>",
                "command_permission": f"{PLUGIN_ID}.info",
                "brief_des": "参数说明与预览",
                "detail_des": "显示所需图片/文字数量，并尽量附预览图。",
            },
            {
                "func": "表情推荐",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情推荐 <意图>",
                "command_permission": f"{PLUGIN_ID}.recommend",
                "brief_des": "AI 选型并尽量出图",
                "detail_des": "沿用 AI Provider；材料不够时提示缺什么。",
            },
            {
                "func": "制作表情",
                "trigger_method": "on_command",
                "trigger_scene": SCENE_BOTH,
                "trigger_condition": "牛牛表情 <关键词> …",
                "command_permission": f"{PLUGIN_ID}.make",
                "brief_des": "合成表情包",
                "detail_des": "支持文字、发图、回复带图、@某人、自己取头像。",
            },
        ],
        "reload_policy": "metadata",
        "upstream_version": PLUGIN_EXTRA_VERSION,
    },
)
