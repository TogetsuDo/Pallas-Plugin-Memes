<p align="center">
  <img src="./assets/brand-avatar.png" width="220" height="220" alt="牛牛表情">
</p>

<h1 align="center">牛牛表情 memes</h1>

<p align="center">对接 meme-generator-rs，制作各种沙雕表情包。</p>

<p align="center">
  <img alt="社区插件" src="https://img.shields.io/badge/%E7%A4%BE%E5%8C%BA%E6%8F%92%E4%BB%B6-4B5563">
  <img alt="版本" src="https://img.shields.io/github/v/tag/TogetsuDo/Pallas-Plugin-Memes?label=%E7%89%88%E6%9C%AC&color=2563EB">
  <img alt="Pallas" src="https://img.shields.io/badge/Pallas-%3E%3D4.0-2563EB">
</p>

## 安装

**最低要求**：Pallas-Bot **4.0** 及以上。

任选其一：

### 方式 A：本地目录

将本仓库内容放入 Bot 的 **`local/plugins/memes/`**（目录名必须是 **`memes`**，与插件 ID 一致，不要用 git 仓名 `Pallas-Plugin-Memes`）。

```bash
git clone https://github.com/TogetsuDo/Pallas-Plugin-Memes.git local/plugins/memes
```

重启 Bot 或触发热载后，控制台「插件」页应出现「牛牛表情」。

### 方式 B：控制台社区商店 / Git 安装

在 WebUI 插件商店安装社区条目，或 Git 直装仓库地址与分支；安装后以插件 ID `memes` 加载。

## 部署 meme-generator-rs

本插件通过 HTTP 调用 [meme-generator-rs](https://github.com/MemeCrafters/meme-generator-rs)，**需自行部署** meme 服务。官方默认监听 **2233** 端口。

### 官方文档（推荐先读）

| 文档 | 说明 |
| --- | --- |
| [Wiki 首页](https://github.com/MemeCrafters/meme-generator-rs/wiki) | 总览与各部署方式入口 |
| [Docker 部署](https://github.com/MemeCrafters/meme-generator-rs/wiki/Docker-%E9%83%A8%E7%BD%B2) | 官方容器一键启动 |
| [本地安装](https://github.com/MemeCrafters/meme-generator-rs/wiki/%E6%9C%AC%E5%9C%B0%E5%AE%89%E8%A3%85) | Releases / wheel / 源码运行 |
| [配置文件](https://github.com/MemeCrafters/meme-generator-rs/wiki/%E9%85%8D%E7%BD%AE%E6%96%87%E4%BB%B6) | `config.toml`（监听地址、端口等） |
| [通过 API 方式调用](https://github.com/MemeCrafters/meme-generator-rs/wiki/%E9%80%9A%E8%BF%87-api-%E6%96%B9%E5%BC%8F%E8%B0%83%E7%94%A8) | HTTP 接口说明（本插件走这条路径） |

更细的安装选项、资源下载、接入其他机器人等以官方 Wiki 为准；下文是对接 **Pallas 牛牛表情** 的最短路径。

### 本插件对接教程（最短路径）

#### 1. 启动 meme 服务（Docker，可复制）

与[官方 Docker 部署](https://github.com/MemeCrafters/meme-generator-rs/wiki/Docker-%E9%83%A8%E7%BD%B2)一致：

```bash
docker run -d \
  --name=meme-generator \
  -p 2233:2233 \
  --restart always \
  meetwq/meme-generator-rs:main
```

不用 Docker、或要改监听地址/端口时，见官方[本地安装](https://github.com/MemeCrafters/meme-generator-rs/wiki/%E6%9C%AC%E5%9C%B0%E5%AE%89%E8%A3%85)与[配置文件](https://github.com/MemeCrafters/meme-generator-rs/wiki/%E9%85%8D%E7%BD%AE%E6%96%87%E4%BB%B6)。

#### 2. 探活

在 **能访问 meme 服务的那台机器 / 那个网络** 上执行：

```bash
curl http://127.0.0.1:2233/meme/version
```

正常会返回版本号字符串（例如 `0.2.0-beta.6`）。若这里已是 **404 / 连不上**，先别填 Bot 配置——说明服务未起来、端口未映射，或访问的不是 meme 的根地址。

#### 3. 在 WebUI 填写地址

控制台 → 插件「牛牛表情」→ `meme_api_base_url` 填 **根地址**（不要多写 `/meme`、`/api` 等路径）：

```text
http://127.0.0.1:2233
```

| Bot 与 meme 的关系 | `meme_api_base_url` 怎么填 |
| --- | --- |
| 都在同一台宿主机（Bot 非容器，或容器用 host 网络） | `http://127.0.0.1:2233` |
| Bot 在 Docker，meme 在宿主机 | 常见为 `http://host.docker.internal:2233`（Linux 也可能要用宿主机局域网 IP / `172.17.0.1`） |
| Bot 与 meme 同一 Compose 网络 | 用服务名，如 `http://meme-generator:2233` |

保存后热载即可。再在群里发 `牛牛表情列表`：未填地址会提示配置；填对且服务正常应返回列表图。

#### 4. 常见翻车

| 现象 | 常见原因 |
| --- | --- |
| `curl …/meme/version` 404 | 端口映射错、镜像未起来，或 URL 多写了路径 |
| 探活成功，口令无反应 | `meme_enabled` 关闭；命令权限/冷却；插件未加载 |
| 探活成功，提示服务不可用 / 请求失败 | Bot 进程访问不到该地址（容器网络）；地址写成了带路径的完整 API |
| 制作失败、拉图失败 | 多半是网络或超时；本插件会由 Bot 侧下载再上传，仍失败时看 Bot 日志 |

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
| `牛牛表情列表` / `表情包制作` | 查看表情列表（3 列大字、按纯文字/需图分区，每页 150 个；多页以合并转发发送） |
| `牛牛表情搜索 关键词` | 查找相关表情 |
| `牛牛表情详情 关键词` | 查看需要图片/文字数目，并尽量附预览 |
| `牛牛表情推荐 想要的画面` | 选模板；材料够则直接出图，不够则提示还缺什么 |
| `牛牛表情 关键词 图片/文字` | 制作表情；可附图、回复带图、「自己」或 @某人取头像 |

制作示例：

```text
牛牛表情 摸
牛牛表情 摸 你好
牛牛表情 摸 @123456789
牛牛表情 摸 自己
牛牛表情包 摸 @123456789
（附图或回复带图消息）
```

推荐示例：

```text
牛牛表情推荐 嘲讽摸头
牛牛表情推荐 把群友做成表情
```

找不到模板时会把相近关键词列出来；图片/文字数量不符时会说明还缺什么。也兼容 `牛牛表情 摸 + 自己` 这种带 `+` 的写法。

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
- **合并转发回退**：模板较多时列表图会以 `send_group_forward_msg` / `send_private_forward_msg` 合并转发；协议端不支持时自动回退为普通图片消息。
- **@ 对话工具**：`memes.recommend` 只接收文本意图，不能把用户原消息里的图一并交给流水线；需要带头像/附图时请用口令 `牛牛表情推荐` 或 `牛牛表情` 并附素材。

## 排障

部署与连通性问题优先看上文「本插件对接教程 · 常见翻车」。其余：

| 现象 | 处理 |
| --- | --- |
| 口令无反应 | 检查 `meme_enabled` 是否开启；确认插件已加载 |
| 提示未配置 API | 填写 `meme_api_base_url`，并确认 meme-generator-rs 已启动 |
| 搜索/制作失败 | 先 `curl …/meme/version` 探活；再核对 Bot 能否访问同一地址；查看 Bot 日志 |
| AI 推荐失败 | 在插件页配置 AI 推荐线路（沿用已测通的对话 Provider）；确认 `meme_ai_enabled` 开启 |
| 制作无图或参数不对 | 按提示补图/@ 或补齐文字；或用 `牛牛表情详情 关键词` 查看所需数量 |
| 提示没找到模板 | 看提示里的相近关键词，或发 `牛牛表情列表`；也可用单个核心词搜索 |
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

- [meme-generator-rs](https://github.com/MemeCrafters/meme-generator-rs) · [官方 Wiki](https://github.com/MemeCrafters/meme-generator-rs/wiki)
- [社区插件索引](https://github.com/PallasBot/community-plugin-index)
- [社区插件商店说明](https://github.com/PallasBot/Pallas-Bot/blob/main/docs/guide/community-plugin-store.md)
