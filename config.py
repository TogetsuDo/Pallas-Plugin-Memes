from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator

from pallas.api.config import field_help, install_hot_reload_config

try:
    from pallas.api.config import ui_provider_gateway
except ImportError:  # 旧版 Bot 尚无该 helper 时仍可加载插件

    def ui_provider_gateway(**_kwargs: Any) -> dict[str, Any]:
        return {}


def _ui(label: str, *, group: str | None = None) -> dict[str, Any]:
    extra: dict[str, Any] = {"label": label}
    if group:
        extra["ui_group"] = group
    return extra


class MemeAiGatewayEntry(BaseModel):
    name: str = Field(default="", description="线路显示名（可选）")
    provider_id: str = Field(default="", description="沿用的 LLM Provider id")
    model: str = Field(default="", description="可选模型覆盖；留空用 Provider 默认")


class Config(BaseModel, extra="ignore"):
    meme_enabled: bool = Field(
        default=True,
        description="关闭后所有表情口令不响应。",
        json_schema_extra=_ui("启用表情制作", group="基础"),
    )
    meme_api_base_url: str = Field(
        default="",
        description="meme-generator-rs 根地址，如 http://127.0.0.1:2233（勿尾斜杠也可）。",
        json_schema_extra=_ui("API 地址", group="基础"),
    )
    meme_api_timeout: float = Field(
        default=30.0,
        ge=5.0,
        le=120.0,
        description="HTTP 超时秒数。",
        json_schema_extra=_ui("超时（秒）", group="基础"),
    )
    meme_params_mismatch: Literal["silent", "hint"] = Field(
        default="hint",
        description="图片/文字数量不符时：silent 不提示，hint 简短提示。",
        json_schema_extra=_ui("参数不符策略", group="基础"),
    )
    meme_ai_enabled: bool = Field(
        default=True,
        description="关闭后「表情推荐」只做关键词搜索，不调用 LLM。",
        json_schema_extra=_ui("启用 AI 推荐", group="AI 推荐"),
    )
    meme_ai_gateways: list[MemeAiGatewayEntry] = Field(
        default_factory=list,
        description=field_help(
            "AI 推荐线路（主线 + 备线）",
            "按顺序尝试；每条沿用「AI 配置 · 接入」中的 Provider，可选覆盖模型",
        ),
        json_schema_extra=ui_provider_gateway(
            mode="unified",
            allow_manual=False,
            capability="chat",
            field="meme_ai_gateways",
            title="AI 推荐线路",
            label="AI 推荐线路",
            group="AI 推荐",
        ),
    )
    # 兼容旧单 Provider 配置；WebUI 隐藏，读入时迁移进 gateways
    meme_ai_provider_id: str = Field(
        default="",
        description="（已弃用）请改用 AI 推荐线路。",
        json_schema_extra={**_ui("沿用 Provider（旧）", group="AI 推荐"), "ui_hidden": True},
    )
    meme_ai_model: str = Field(
        default="",
        description="（已弃用）请改用 AI 推荐线路中的模型。",
        json_schema_extra={**_ui("模型名（旧）", group="AI 推荐"), "ui_hidden": True},
    )
    meme_ai_top_k: int = Field(
        default=12,
        ge=3,
        le=30,
        description="送给 AI 选型的候选模板上限。",
        json_schema_extra=_ui("候选 Top-K", group="AI 推荐"),
    )
    meme_ai_timeout: float = Field(
        default=30.0,
        ge=5.0,
        le=120.0,
        description="AI 推荐请求超时（秒）。",
        json_schema_extra=_ui("AI 超时（秒）", group="AI 推荐"),
    )

    @model_validator(mode="after")
    def migrate_legacy_ai_provider(self) -> Self:
        if self.meme_ai_gateways:
            return self
        pid = (self.meme_ai_provider_id or "").strip()
        if not pid:
            return self
        return self.model_copy(
            update={
                "meme_ai_gateways": [
                    MemeAiGatewayEntry(
                        provider_id=pid,
                        model=(self.meme_ai_model or "").strip(),
                    )
                ]
            }
        )


plugin_webui = install_hot_reload_config(Config, config_module=__name__)
get_config = plugin_webui.get
