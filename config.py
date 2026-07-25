from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from pallas.api.config import install_hot_reload_config


def _ui(label: str, *, group: str | None = None) -> dict[str, Any]:
    extra: dict[str, Any] = {"label": label}
    if group:
        extra["ui_group"] = group
    return extra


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
    meme_cooldown_seconds: int = Field(
        default=3,
        ge=0,
        le=60,
        description="单用户制作冷却。",
        json_schema_extra=_ui("冷却（秒）", group="基础"),
    )
    meme_params_mismatch: Literal["silent", "hint"] = Field(
        default="silent",
        description="图片/文字数量不符时：silent 不提示，hint 简短提示。",
        json_schema_extra=_ui("参数不符策略", group="基础"),
    )


plugin_webui = install_hot_reload_config(Config, config_module=__name__)
get_config = plugin_webui.get
