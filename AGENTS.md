# AGENTS.md

## 项目

- **名称**：牛牛表情 memes
- **类型**：Pallas-Bot 4.0 社区插件（NoneBot 插件包）
- **插件 ID**：`memes`（与安装目录 `local/plugins/memes/` 一致）
- **依赖**：运行时依赖 [Pallas-Bot](https://github.com/PallasBot/Pallas-Bot) `>=4.0`；需自备 [meme-generator-rs](https://github.com/MemeCrafters/meme-generator-rs) HTTP 服务

## 目录

扁平 NoneBot 插件包（克隆到 `local/plugins/memes/` 即可加载）：

```text
memes/
├── __init__.py          # PluginMetadata + 口令注册
├── config.py            # 插件配置
├── meme_client.py       # meme-generator-rs HTTP 客户端
├── resolve.py           # 关键词与素材解析
├── handlers.py          # 列表 / 搜索 / 详情 / 推荐 / 制作
├── handlers_format.py   # 列表/搜索/详情文本格式化
├── recommend.py         # 推荐流水线（候选 → AI → 直出/提示）
├── recommend_ai.py      # 沿用 LLM Provider 的 chat 选型
├── replies.py           # 短文案常量
├── list_render.py       # 表情列表 PIL 成图
├── README.md            # 商店详情页展示
├── CHANGELOG.md         # 更新日志（商店「更新日志」分栏展示）
├── community-index.entry.json  # 社区索引条目
└── assets/
    ├── icon.png         # 商店卡片图标
    ├── cover.png        # 商店封面
    └── brand-avatar.png # README / 品牌头像
```

## 约定

- **仅允许 `pallas.api.*`**（社区插件 L1 规则）：勿 import `pallas.core.*` / `pallas.console.*` / `pallas.product.*` / `src.*`。
- 命令权限走 [cmd_perm](https://github.com/PallasBot/Pallas-Bot/blob/dev/docs/common/cmd_perm/README.md) 的 `command_permissions`；`usage` 不写死权限角色，帮助图自动展示「何人可用」。
- 在本体仓校验：`uv run python tools/community_plugin_author.py check <本仓路径> --profile L1`。
- **版本与更新日志**：遵循[语义化版本](https://semver.org/lang/zh-CN/)；维护 `CHANGELOG.md`（[Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)），日常改动记入 `## [Unreleased]`，发版时归档到 `## [X.Y.Z]` 并随本次功能/修复提交（不单独创建 `chore(release)` 提交）；同步 `__init__.py` 的 `extra["version"]`、`community-index.entry.json` 的 `version` 与 CHANGELOG 顶部版本。
- **发版**：无 PyPI；在 `main` 上打签名 annotated tag `vX.Y.Z`（message 用提交标题）并 push `main` + tag。商店展示版本由官方版本快照（`results/latest-releases.json`）自动发现，无需为版本展示逐次提交索引 PR；仅快照未通过/不可用、私有索引或修改条目元数据时，才手工更新 [community-plugin-index](https://github.com/PallasBot/community-plugin-index) 并提 PR。
- 本地手动副本（如 `local/plugins/memes/`）发版后用 `git archive --format=tar HEAD | tar -x -C local/plugins/memes/` 覆盖源码，确认 diff 后重启 Bot；只改源码不重启不生效。

详见 [社区插件开发者指南](https://github.com/PallasBot/Pallas-Bot/blob/dev/docs/guide/community-plugin-author.md)。
