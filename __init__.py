from nonebot.plugin import PluginMetadata

from pallas.api.commands import command_perm_list, command_perm_row
from pallas.api.metadata import (
    PLUGIN_EXTRA_VERSION,
    PLUGIN_HOMEPAGE,
    PLUGIN_MENU_TEMPLATE,
    SCENE_BOTH,
    join_usage,
    usage_line,
)

from . import handlers as _handlers  # noqa: F401

PLUGIN_ID = "memes"

__plugin_meta__ = PluginMetadata(
    name="牛牛表情",
    description="对接 meme-generator-rs，用口令搜索与制作表情包。",
    usage=join_usage(
        usage_line("牛牛表情列表 / 表情包制作", "查看可用表情"),
        usage_line("牛牛表情搜索 <词>", "按关键词搜索模板"),
        usage_line("牛牛表情详情 <词>", "查看参数与预览"),
        usage_line("牛牛表情 <关键词> …", "制作表情；可附文字、图片、@或自己"),
    ),
    type="application",
    homepage=PLUGIN_HOMEPAGE,
    supported_adapters={"~onebot.v11"},
    extra={
        "help_tag": "fun",
        "version": "0.1.1",
        "menu_template": PLUGIN_MENU_TEMPLATE,
        "command_permissions": command_perm_list(
            command_perm_row(f"{PLUGIN_ID}.list", "牛牛表情列表", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.search", "牛牛表情搜索", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.info", "牛牛表情详情", "everyone"),
            command_perm_row(f"{PLUGIN_ID}.make", "牛牛表情", "everyone"),
        ),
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
