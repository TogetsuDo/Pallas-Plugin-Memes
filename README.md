<p align="center">
  <img src="./assets/brand-avatar.png" width="220" height="220" alt="牛牛表情">
</p>

<h1 align="center">牛牛表情 memes</h1>

<p align="center">对接 meme-generator-rs，用口令搜索与制作表情包。</p>

<p align="center">
  <img alt="社区插件" src="https://img.shields.io/badge/%E7%A4%BE%E5%8C%BA%E6%8F%92%E4%BB%B6-4B5563">
  <img alt="版本" src="https://img.shields.io/badge/%E7%89%88%E6%9C%AC-v0.1.0-2563EB">
  <img alt="Pallas" src="https://img.shields.io/badge/Pallas-%3E%3D4.0-2563EB">
</p>

## 安装

**最低要求**：Pallas-Bot **4.0** 及以上。

任选其一：

### 方式 A：本地目录

将本仓库内容放入 Bot 的 **`local/plugins/memes/`**（目录名必须是 **`memes`**，与插件 ID 一致，不要用 git 仓名 `pallas-plugin-memes`）。

```bash
git clone https://github.com/TogetsuDo/pallas-plugin-memes.git local/plugins/memes
```

重启 Bot 或触发热载后，控制台「插件」页应出现「牛牛表情」。

### 方式 B：控制台 Git 安装

在 WebUI 插件商店选择 Git 直装，填入仓库地址与分支；安装后同样以插件 ID `memes` 加载。

## 部署 meme-generator-rs

本插件通过 HTTP 调用 [meme-generator-rs](https://github.com/MemeCrafters/meme-generator-rs)，**需自行部署** meme 服务。官方默认监听 **2233** 端口。

- 部署与 API 说明：[通过 API 方式调用（Wiki）](https://github.com/MemeCrafters/meme-generator-rs/wiki/通过-api-方式调用)
- 示例 API 根地址：

```text
http://127.0.0.1:2233
```

服务就绪后，在插件配置中填写 `meme_api_base_url`（见下文）。可用以下命令探活：

```bash
curl http://127.0.0.1:2233/meme/version
```

## WebUI 配置

在控制台对应插件页修改（支持热载）：

| 配置项 | 说明 | 默认 |
| --- | --- | --- |
| `meme_enabled` | 关闭后所有表情口令不响应 | 开启 |
| `meme_api_base_url` | meme-generator-rs 根地址，如 `http://127.0.0.1:2233` | 空 |
| `meme_api_timeout` | HTTP 超时秒数（5–120） | 30 |
| `meme_cooldown_seconds` | 单用户「制作」冷却（秒，0 表示不限） | 3 |
| `meme_params_mismatch` | 图片/文字数量不符时：`silent` 不提示，`hint` 简短提示 | `silent` |

## 怎么使用

| 口令 | 说明 |
| --- | --- |
| `牛牛表情列表` / `表情包制作` | 列出可用模板（最多显示 30 个，超出提示用搜索） |
| `牛牛表情搜索 <词>` | 按关键词或标签搜索模板 |
| `牛牛表情详情 <词>` | 查看参数说明，并尽量附预览图 |
| `牛牛表情 <关键词> [文字…]` | 制作表情；可附图、回复带图、@某人头像或文字「自己」 |

制作示例：

```text
牛牛表情 摸
牛牛表情 摸 你好
牛牛表情 摸 @123456789
牛牛表情 摸 自己
（附图或回复带图消息）
```

> 详细用法与可用范围以帮助图为准；权限可在控制台「命令权限」覆盖。

## 命令权限

| 功能 | 默认等级 |
| --- | --- |
| `牛牛表情列表` | 所有人 |
| `牛牛表情搜索` | 所有人 |
| `牛牛表情详情` | 所有人 |
| `牛牛表情` | 所有人 |

## 已知限制

- **依赖 meme 服务**：未部署 meme-generator-rs 或未填 `meme_api_base_url` 时，口令会提示配置或服务不可用。
- **图片解析**：消息中的图片段优先取 `url`；否则通过 OneBot `get_image` 取 URL，再上传至 meme 服务；无法解析的本地 file 段会被丢弃（参数不符时可能按 `meme_params_mismatch` 静默或提示）。
- **非 @ 触发**：仅响应上述口令，**不会**因 `@机器人` 或智能对话触发；`@某人` 仅在「牛牛表情」制作时用作头像素材。
- **无 AI**：v1 不接 LLM，纯模板制作。

## 排障

| 现象 | 处理 |
| --- | --- |
| 口令无反应 | 检查 `meme_enabled` 是否开启 |
| 提示未配置 API | 填写 `meme_api_base_url`，并确认 meme-generator-rs 已启动 |
| 搜索/制作失败 | 检查 API 地址、端口与网络；查看 Bot 日志 |
| 制作无图或参数不对 | 用 `牛牛表情详情` 查看所需图片/文字数量；必要时将 `meme_params_mismatch` 设为 `hint` |
| 冷却中 | 调小 `meme_cooldown_seconds` 或设为 0 |

## 手工验收清单

部署后建议维护者逐项确认：

1. 插件装到 `local/plugins/memes/` 或 Git 直装，重启/热载后 WebUI 可见「牛牛表情」及配置项。
2. 未填 `meme_api_base_url` 时，发送 `牛牛表情列表` 应提示填写 API 地址。
3. 填好 API 且 meme 服务正常时，`牛牛表情列表` / `牛牛表情搜索 摸` 应返回模板列表。
4. `牛牛表情 摸` 配合「自己」、@ 或附图，应返回 GIF/图片。
5. `@牛牛 今天天气` 仍走智能对话（或其它插件），**不被**本插件口令抢走。

## 实现

源码位置：

- 插件入口：[`__init__.py`](./__init__.py)
- 配置：[`config.py`](./config.py)
- HTTP 客户端：[`meme_client.py`](./meme_client.py)
- 关键词与素材解析：[`resolve.py`](./resolve.py)
- 口令 handlers：[`handlers.py`](./handlers.py)
- 列表/详情格式化：[`handlers_format.py`](./handlers_format.py)
- 短文案：[`replies.py`](./replies.py)

## 更新日志

版本变更见 [`CHANGELOG.md`](./CHANGELOG.md)；也可在控制台插件商店弹窗的「更新日志」分栏查看。

## 致谢

表情合成能力来自 [meme-generator-rs](https://github.com/MemeCrafters/meme-generator-rs)（MemeCrafters）。

## 相关链接

- [社区插件索引](https://github.com/PallasBot/Pallas-Bot-Community-Plugin-Index)
- [社区插件商店说明](https://github.com/PallasBot/Pallas-Bot/blob/dev/docs/guide/community-plugin-store.md)
