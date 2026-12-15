# 更新日志

本文件记录牛牛表情 memes 的版本变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [0.3.0] - 2026-12-15

### Changed

- 精简用法、搜索、推荐与参数不符提示：改为可直接照抄的示例句式，不再使用容易被当成输入的 `+` 占位写法。
- 搜索 / 制作 / 推荐回显关键词；找不到模板时列出相近关键词，推荐无匹配时改列相近模板。
- 参数不符时直接说明还缺几张图、几段字，并给出对应写法示例。
- 表情列表图按「纯文字模板 / 需要图片」分区，补全双图例、数量与底部指令提示；优先展示中文关键词，纯英文标签靠后。
- 表情列表改为 3 列大字版，每页 150 个拆分多页；多页通过合并转发发送，协议端不支持时回退普通图片消息。

### Fixed

- 兼容 `+` / 全角 `＋` 分隔、首尾标点、`牛牛表情包` 前缀与「关键词」占位词，减少照抄文档或随手输入导致的误判。

## [0.2.11] - 2026-09-08

- 帮助菜单中的表情功能按查询与推荐、制作表情分组显示

## [0.2.10] - 2026-08-13

### Fixed

- 表情列表在 Windows / macOS 下因找不到中文字体而渲染乱码：补充 `msyh` / `simhei` / `PingFang` 等系统字体候选；实在无可用字体时回退纯文本列表，不再出乱码图。

## [0.2.9] - 2026-08-11

- feat(logging): 补充表情制作完成业务事件日志

## [0.2.8] - 2026-08-04

### 更新公告

- 闲聊里让牛牛做表情时，会自动使用发言者头像；“摸”等图片模板可直接出图。
- 纯文字模板会把 @某人或“自己”转换为群昵称，自动填入表情文字。

### Fixed

- 工具调用做图片表情时，头像素材会正确参与模板选型，不再误报缺图。
- 纯文字模板可将 @某人和“自己”转换为昵称文案。

## [0.2.7] - 2026-07-30

### Changed

- `memes.list` 补充盘点口语 hints（都会啥/会哪些/有啥表情），便于闲聊问「有哪些表情」时被工具通道命中。
- `memes.list` / `memes.search` 声明 `capabilities=["read_only"]`，配合 Bot 查询类工具分流。

## [0.2.6] - 2026-07-29

### Fixed

- 搜索 / 推荐 / 制作意图清洗「自己」与口令噪声，减少 LLM 误塞参数导致搜空或做不出图。
- `memes.list` / `memes.search` 显式 `source_segments=none`，`memes.recommend` 显式 `media`。
- AI Provider 不可用时推荐退化为 Top-1 直出，避免只甩「AI 暂不可用」列表。

## [0.2.5] - 2026-07-27

### Changed

- 用户可见文案对齐 nonebot-plugin-memes：详情显示「表情名 / 需要图片数目 / 需要文字数目」；参数不符提示「应为 X，实际传入 Y」。
- 用法、帮助菜单、搜索空结果、推荐缺口等提示统一为「发送『…』」句式。

## [0.2.4] - 2026-07-26

### Fixed

- `memes.search` / `memes.list` 改为 deferred，避免「做个…表情」被模型误调成只搜模板不出图。

## [0.2.3] - 2026-07-26

### Fixed

- 制作时从 `original_message` 收集素材，避免 NoneBot 剥掉首尾 `@机器人` 后误报缺图。


## [0.2.2] - 2026-07-26

- feat(llm_tools): 为口令工具补充口语 hints

## [0.2.1] - 2026-07-25

### Added

- 扩展 `memes.list` / `memes.search` LLM 工具，与推荐工具一并可供闲聊调用。

## [0.2.0] - 2026-07-25

### Added

- `牛牛表情推荐`：检索 Top-K 后沿用 LLM Provider 选型；材料够则直接出图，不够则提示缺口。
- 聊天侧 `memes.recommend` 工具与简短 knowledge，便于 @牛牛 触发同一流水线。
- 插件配置「AI 推荐」：启用开关、主备线路（`meme_ai_gateways`）、Top-K、超时。
- WebUI：`ui_widget: provider_gateway`（unified）主线/备线面板；AI 推荐按顺序 failover。

### Changed

- `meme_ai_provider_id` / `meme_ai_model` 迁移进 `meme_ai_gateways`（旧键仍可读）。

## [0.1.4] - 2026-07-25

### Changed

- 表情列表改为自绘 PIL 多列目录图，不再依赖 help markdown 渲染。

## [0.1.3] - 2026-07-25

### Changed

- 参数不符默认改为 `hint`，并提示所需图片/文字数量。
- 制作口令优先级低于列表/搜索/详情，减少抢更长口令。

## [0.1.2] - 2026-07-25

### Fixed

- 制作时由 Bot 下载外链再 `data` 上传，避免 meme-generator-rs 容器缺 CA 拉 QQ 头像失败。

### Changed

- 列表/搜索展示中文关键词；列表优先用 help 的 markdown 成图，失败回退纯文本。

## [0.1.1] - 2026-07-25

### Fixed

- 补全 `command_limits`，控制台「命令冷却」可配置；制作改为框架 `cd_sec`，去掉插件页 `meme_cooldown_seconds`。
- `__init__` 显式导入 `config`，确保热载配置登记。

### Added

- `metadata.extra.help_tag`：帮助图分组为「娱乐」(fun)。

## [0.1.0] - 2026-07-25

### Added

- 社区插件骨架：元数据、cmd_perm 口令声明、WebUI 热载配置。
- 四个口令：`牛牛表情列表`（别名 `表情包制作`）、`牛牛表情搜索`、`牛牛表情详情`、`牛牛表情`。
- `meme_client.py`：对接 meme-generator-rs HTTP API（keys / search / info / preview / upload / make / get_image）。
- `resolve.py`：关键词→模板 key 解析；从消息/回复收集图片、@ 头像与「自己」；`get_image` 回退解析本地 file 段。
- `handlers.py`：列表、搜索、详情（含预览图）、制作（含参数校验与冷却）。
- 配置项：`meme_enabled`、`meme_api_base_url`、`meme_api_timeout`、`meme_cooldown_seconds`、`meme_params_mismatch`（silent / hint）。
- 单元测试：`test_meme_client`、`test_resolve`、`test_handlers_parse`。

[Unreleased]: https://github.com/TogetsuDo/Pallas-Plugin-Memes/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/TogetsuDo/Pallas-Plugin-Memes/compare/v0.2.11...v0.3.0
[0.2.11]: https://github.com/TogetsuDo/Pallas-Plugin-Memes/compare/v0.2.10...v0.2.11
[0.2.10]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.9...v0.2.10
[0.2.9]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.8...v0.2.9
[0.2.8]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.7...v0.2.8
[0.2.7]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.1.1...v0.2.0
[0.1.4]: https://github.com/TogetsuDo/pallas-plugin-memes/releases/tag/v0.1.4
[0.1.3]: https://github.com/TogetsuDo/pallas-plugin-memes/releases/tag/v0.1.3
[0.1.2]: https://github.com/TogetsuDo/pallas-plugin-memes/releases/tag/v0.1.2
[0.1.1]: https://github.com/TogetsuDo/pallas-plugin-memes/releases/tag/v0.1.1
[0.1.0]: https://github.com/TogetsuDo/pallas-plugin-memes/releases/tag/v0.1.0
