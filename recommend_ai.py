"""AI 表情推荐：沿用 LLM Provider，对 Top-K 候选选型。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

try:
    from nonebot import logger
except ImportError:  # pragma: no cover
    logger = None  # type: ignore[assignment]

try:
    from pallas.api.llm import find_provider, resolve_provider_api_key, resolve_provider_base_url
except ImportError:  # pragma: no cover - unit tests without pallas
    find_provider = None  # type: ignore[assignment]
    resolve_provider_api_key = None  # type: ignore[assignment]
    resolve_provider_base_url = None  # type: ignore[assignment]


@dataclass(frozen=True)
class AiCredentials:
    base_url: str
    api_key: str
    model: str
    provider_id: str


@dataclass(frozen=True)
class RecommendPick:
    key: str
    texts: list[str]
    reason: str = ""


def chat_completions_url(base_url: str) -> str:
    base = (base_url or "").strip().rstrip("/")
    if not base:
        return ""
    if base.lower().endswith("/v1"):
        return f"{base}/chat/completions"
    return f"{base}/v1/chat/completions"


def resolve_ai_credentials(
    *,
    provider_id: str,
    model_override: str = "",
) -> AiCredentials | None:
    pid = (provider_id or "").strip()
    if not pid or find_provider is None:
        return None
    row = find_provider(pid)
    if row is None:
        if logger is not None:
            logger.warning("Memes AI: provider [{}] not found or disabled", pid)
        return None
    url = resolve_provider_base_url(row).strip()
    key = resolve_provider_api_key(row).strip()
    if not url or not key:
        if logger is not None:
            logger.warning("Memes AI: provider [{}] is missing base_url or api_key", pid)
        return None
    provider_model = str(row.get("default_model") or "").strip()
    model = (model_override or "").strip() or provider_model
    if not model:
        if logger is not None:
            logger.warning("Memes AI: provider [{}] has no model configured", pid)
        return None
    return AiCredentials(base_url=url, api_key=key, model=model, provider_id=pid)


def resolve_ai_credentials_chain(
    gateways: list[Any],
) -> list[AiCredentials]:
    """按主→备顺序解析可用凭证。"""
    out: list[AiCredentials] = []
    for entry in gateways or []:
        if isinstance(entry, dict):
            pid = str(entry.get("provider_id") or "").strip()
            model = str(entry.get("model") or "").strip()
        else:
            pid = str(getattr(entry, "provider_id", "") or "").strip()
            model = str(getattr(entry, "model", "") or "").strip()
        creds = resolve_ai_credentials(provider_id=pid, model_override=model)
        if creds is not None:
            out.append(creds)
    return out


def candidate_brief(info: dict[str, Any]) -> dict[str, Any]:
    params = info.get("params") or {}
    keywords = [str(item) for item in (info.get("keywords") or []) if item][:6]
    tags = [str(item) for item in (info.get("tags") or []) if item][:6]
    return {
        "key": str(info.get("key") or ""),
        "keywords": keywords,
        "tags": tags,
        "min_images": int(params.get("min_images", 0)),
        "max_images": int(params.get("max_images", 999)),
        "min_texts": int(params.get("min_texts", 0)),
        "max_texts": int(params.get("max_texts", 999)),
    }


def build_recommend_prompt(
    *,
    query: str,
    n_images: int,
    n_avatar_images: int = 0,
    n_texts_hint: int,
    candidates: list[dict[str, Any]],
) -> list[dict[str, str]]:
    system = (
        "你是表情包模板选型助手。只能从给定候选里选一个 key。"
        "根据用户意图与已有图片/文字数量选择最合适模板，并给出要写入表情的文字（可为空数组）。"
        "头像可用于需要图片的模板；只需要文字的模板可将头像转为昵称，不能仅因头像存在排除它。"
        "严格只输出一行 JSON，不要 Markdown，格式："
        '{"key":"...","texts":["..."],"reason":"..."}'
        '若无一合适，输出 {"key":"","texts":[],"reason":"..."}。'
    )
    user = {
        "intent": query,
        "available_images": n_images,
        "available_avatar_images": n_avatar_images,
        "available_plain_texts": n_texts_hint,
        "candidates": candidates,
    }
    return [
        {"role": "system", "content": system},
        {
            "role": "user",
            "content": json.dumps(user, ensure_ascii=False),
        },
    ]


def extract_json_object(text: str) -> dict[str, Any] | None:
    raw = (text or "").strip()
    if not raw:
        return None
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
        raw = re.sub(r"\s*```$", "", raw)
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def parse_recommend_pick(text: str, *, allowed_keys: set[str]) -> RecommendPick | None:
    data = extract_json_object(text)
    if not data:
        return None
    key = str(data.get("key") or "").strip()
    if key and key not in allowed_keys:
        return None
    texts_raw = data.get("texts")
    texts: list[str] = []
    if isinstance(texts_raw, list):
        texts = [str(item).strip() for item in texts_raw if str(item).strip()]
    elif isinstance(texts_raw, str) and texts_raw.strip():
        texts = [texts_raw.strip()]
    reason = str(data.get("reason") or "").strip()
    return RecommendPick(key=key, texts=texts, reason=reason)


async def request_recommend_pick(
    creds: AiCredentials,
    *,
    query: str,
    n_images: int,
    n_avatar_images: int = 0,
    n_texts_hint: int,
    candidates: list[dict[str, Any]],
    timeout_sec: float,
) -> RecommendPick | None:
    url = chat_completions_url(creds.base_url)
    if not url:
        return None
    messages = build_recommend_prompt(
        query=query,
        n_images=n_images,
        n_avatar_images=n_avatar_images,
        n_texts_hint=n_texts_hint,
        candidates=candidates,
    )
    payload = {
        "model": creds.model,
        "messages": messages,
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {creds.api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=timeout_sec) as client:
        resp = await client.post(url, headers=headers, json=payload)
    if resp.status_code >= 400:
        if logger is not None:
            logger.warning(
                "Memes AI: request failed for provider [{}] with status [{}]",
                creds.provider_id,
                resp.status_code,
            )
        return None
    try:
        body = resp.json()
    except json.JSONDecodeError:
        return None
    content = ""
    choices = body.get("choices") if isinstance(body, dict) else None
    if isinstance(choices, list) and choices:
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        if isinstance(message, dict):
            content = str(message.get("content") or "")
    allowed = {str(item.get("key") or "") for item in candidates if item.get("key")}
    return parse_recommend_pick(content, allowed_keys=allowed)
