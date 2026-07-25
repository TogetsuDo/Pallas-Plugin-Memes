<p align="center">
  <img src="./assets/brand-avatar.png" width="220" height="220" alt="牛牛表情">
</p>

<h1 align="center">牛牛表情 memes</h1>

<p align="center">对接 meme-generator-rs，用口令搜索、制作与 AI 推荐表情包。</p>

<p align="center">
  <img alt="社区插件" src="https://img.shields.io/badge/%E7%A4%BE%E5%8C%BA%E6%8F%92%E4%BB%B6-4B5563">
  <img alt="版本" src="https://img.shields.io/badge/%E7%89%88%E6%9C%AC-v0.2.0-2563EB">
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

### 方式 B：控制台社区商店 / Git 安装

在 WebUI 插件商店安装社区条目，或 Git 直装仓库地址与分支；安装后以插件 ID `memes` 加载。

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

### 基础

| 配置项 | 说明 | 默认 |
| --- | --- | --- |
| `meme_enabled` | 关闭后所有表情口令不响应 | 开启 |
| `meme_api_base_url` | meme-generator-rs 根地址，如 `http://127.0.0.1:2233` | 空 |
| `meme_api_timeout` | HTTP 超时秒数（5–120） | 30 |
| `meme_params_mismatch` | 图片/文字数量不符时：`silent` 不提示，`hint` 简短提示 | `hint` |

### AI 推荐

| 配置项 | 说明 | 默认 |
| --- | --- | --- |
| `meme_ai_enabled` | 关闭后「表情推荐」只做关键词搜索，不调用 LLM | 开启 |
| AI 推荐线路 | 主线 + 备线面板（`meme_ai_gateways`）；沿用 **AI 配置 · 接入** 中的对话 Provider，可覆盖模型 | 空 |
| `meme_ai_top_k` | 送给 AI 选型的候选模板上限（3–30） | 12 |
| `meme_ai_timeout` | AI 推荐请求超时（秒） | 30 |

口令冷却默认：列表 / 推荐 5 秒，搜索 / 详情 / 制作各 3 秒；在控制台「命令冷却」可覆盖。

> 旧配置 `meme_ai_provider_id` / `meme_ai_model` 仍可读，会迁移进线路列表。

## 怎么使用

| 口令 | 说明 |
| --- | --- |
| `牛牛表情列表` / `表情包制作` | 查看可用表情（中文关键词多列目录图） |
| `牛牛表情搜索 <词>` | 按关键词或标签搜索模板 |
| `牛牛表情详情 <词>` | 查看参数说明，并尽量附预览图 |
| `牛牛表情推荐 <意图>` | AI 选型；材料够则直接出图，不够则提示缺口 |
| `牛牛表情 <关键词> [文字…]` | 制作表情；可附图、回复带图、@某人头像或文字「自己」 |

制作示例：

```text
牛牛表情 摸
牛牛表情 摸 你好
牛牛表情 摸 @123456789
牛牛表情 摸 自己
（附图或回复带图消息）
```

推荐示例：

```text
牛牛表情推荐 嘲讽摸头
牛牛表情推荐 把群友做成表情
```

也可在开启智能对话时 `@牛牛` 用自然语言要表情（插件注册了 `memes.recommend` 工具与简短 knowledge）；工具侧目前按文本意图推荐，**不会**带上原消息里的图片。

> 详细用法与可用范围以帮助图为准；权限可在控制台「命令权限」覆盖。

## 命令权限

| 功能 | 默认等级 |
| --- | --- |
| `牛牛表情列表` | 所有人 |
| `牛牛表情搜索` | 所有人 |
| `牛牛表情详情` | 所有人 |
| `牛牛表情推荐` | 所有人 |
| `牛牛表情` | 所有人 |

## 已知限制

- **依赖 meme 服务**：未部署 meme-generator-rs 或未填 `meme_api_base_url` 时，口令会提示配置或服务不可用。
- **AI 推荐依赖 Provider**：未配置「AI 推荐线路」或 Provider 不可用时，推荐会失败或退化为关键词搜索（取决于是否关闭 `meme_ai_enabled`）。
- **图片解析**：消息中的图片段优先取 `url`；否则通过 OneBot `get_image` 取 URL，再上传至 meme 服务；无法解析的本地 file 段会被丢弃（参数不符时可能按 `meme_params_mismatch` 静默或提示）。
- **@ 对话工具**：`memes.recommend` 只接收文本意图，不能把用户原消息里的图一并交给流水线；需要带头像/附图时请用口令 `牛牛表情推荐` 或 `牛牛表情` 并附素材。

## 排障

| 现象 | 处理 |
| --- | --- |
| 口令无反应 | 检查 `meme_enabled` 是否开启 |
| 提示未配置 API | 填写 `meme_api_base_url`，并确认 meme-generator-rs 已启动 |
| 搜索/制作失败 | 检查 API 地址、端口与网络；查看 Bot 日志 |
| AI 推荐失败 | 在插件页配置 AI 推荐线路（沿用已测通的对话 Provider）；确认 `meme_ai_enabled` 开启 |
| 制作无图或参数不对 | 按提示补图/@；或用 `牛牛表情详情` 查看所需数量 |
| 冷却过长 | 在控制台「命令冷却」调小对应命令秒数 |

## 手工验收清单

部署后建议维护者逐项确认：

1. 插件装到 `local/plugins/memes/` 或商店安装，重启/热载后 WebUI 可见「牛牛表情」及配置项（含 AI 推荐线路）。
2. 未填 `meme_api_base_url` 时，发送 `牛牛表情列表` 应提示填写 API 地址。
3. 填好 API 且 meme 服务正常时，`牛牛表情列表` / `牛牛表情搜索 摸` 应返回模板列表。
4. `牛牛表情 摸` 配合「自己」、@ 或附图，应返回 GIF/图片。
5. 配置好 AI 线路后，`牛牛表情推荐 摸头` 能选型；材料够则出图，不够则提示缺口。
6. `@牛牛 做个嘲讽表情` 在开启对话时可走工具推荐（仅文本意图）。

## 实现

源码位置：

- 插件入口：[`__init__.py`](./__init__.py)
- 配置：[`config.py`](./config.py)
- HTTP 客户端：[`meme_client.py`](./meme_client.py)
- 关键词与素材解析：[`resolve.py`](./resolve.py)
- 口令 handlers：[`handlers.py`](./handlers.py)
- 列表/详情格式化：[`handlers_format.py`](./handlers_format.py)
- 推荐流水线：[`recommend.py`](./recommend.py)、[`recommend_ai.py`](./recommend_ai.py)
- 列表成图：[`list_render.py`](./list_render.py)
- 短文案：[`replies.py`](./replies.py)

## 更新日志

版本变更见 [`CHANGELOG.md`](./CHANGELOG.md)；也可在控制台插件商店弹窗的「更新日志」分栏查看。

## 致谢

表情合成能力来自 [meme-generator-rs](https://github.com/MemeCrafters/meme-generator-rs)（MemeCrafters）。

## 相关链接

- [社区插件索引](https://github.com/PallasBot/community-plugin-index)
- [社区插件商店说明](https://github.com/PallasBot/Pallas-Bot/blob/main/docs/guide/community-plugin-store.md)
