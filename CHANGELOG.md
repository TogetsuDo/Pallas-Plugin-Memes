# 更新日志

## 0.1.1

- `metadata.extra.help_tag`：帮助图分组为「娱乐」(fun)。

本文件记录牛牛表情 memes 的版本变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [0.1.0] - 2026-07-25

### Added

- 社区插件骨架：元数据、cmd_perm 口令声明、WebUI 热载配置。
- 四个口令：`牛牛表情列表`（别名 `表情包制作`）、`牛牛表情搜索`、`牛牛表情详情`、`牛牛表情`。
- `meme_client.py`：对接 meme-generator-rs HTTP API（keys / search / info / preview / upload / make / get_image）。
- `resolve.py`：关键词→模板 key 解析；从消息/回复收集图片、@ 头像与「自己」；`get_image` 回退解析本地 file 段。
- `handlers.py`：列表、搜索、详情（含预览图）、制作（含参数校验与冷却）。
- 配置项：`meme_enabled`、`meme_api_base_url`、`meme_api_timeout`、`meme_cooldown_seconds`、`meme_params_mismatch`（silent / hint）。
- 单元测试：`test_meme_client`、`test_resolve`、`test_handlers_parse`。

[Unreleased]: https://github.com/TogetsuDo/pallas-plugin-memes/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/TogetsuDo/pallas-plugin-memes/releases/tag/v0.1.0
