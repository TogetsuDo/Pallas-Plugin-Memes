"""表情推荐流水线：检索候选 →（可选）AI 选型 → 直出或提示。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

try:
    from .handlers_format import infos_by_key, keyword_label
    from .recommend_ai import (
        candidate_brief,
        request_recommend_pick,
        resolve_ai_credentials_chain,
    )
    from .replies import format_param_range
    from .resolve import count_params_ok
except ImportError:  # pragma: no cover
    from handlers_format import infos_by_key, keyword_label
    from recommend_ai import (
        candidate_brief,
        request_recommend_pick,
        resolve_ai_credentials_chain,
    )
    from replies import format_param_range
    from resolve import count_params_ok

if TYPE_CHECKING:
    from .meme_client import MemeClient


@dataclass(frozen=True)
class RecommendPlan:
    """选型结果；key 为空表示未选中。"""

    key: str
    info: dict[str, Any] | None
    texts: list[str]
    reason: str
    candidates: list[dict[str, Any]]
    used_ai: bool
    fallback_list: bool


def rank_candidate_keys(
    query: str,
    *,
    search_keys: list[str],
    infos: list[dict[str, Any]],
    top_k: int,
) -> list[str]:
    """合并搜索结果与本地关键词命中，去重后截断。"""
    by_key = infos_by_key(infos)
    ordered: list[str] = []
    seen: set[str] = set()

    def add(key: str) -> None:
        key = (key or "").strip()
        if not key or key in seen or key not in by_key:
            return
        seen.add(key)
        ordered.append(key)

    for key in search_keys:
        add(key)

    q = (query or "").strip().lower()
    if q:
        for info in infos:
            key = str(info.get("key") or "")
            keywords = [str(item).lower() for item in (info.get("keywords") or []) if item]
            tags = [str(item).lower() for item in (info.get("tags") or []) if item]
            hay = " ".join([key.lower(), *keywords, *tags])
            if q in hay or any(q in item or item in q for item in keywords if item):
                add(key)

    return ordered[: max(1, top_k)]


def format_candidate_fallback(candidates: list[dict[str, Any]], *, limit: int = 8) -> str:
    if not candidates:
        return "没有找到合适的表情！可换说法，或发送「牛牛表情搜索 + 关键词」查找。"
    lines: list[str] = []
    for brief in candidates[:limit]:
        key = str(brief.get("key") or "")
        kws = brief.get("keywords") or []
        label = " / ".join(str(item) for item in kws[:3]) if kws else key
        need_img = int(brief.get("min_images", 0))
        need_txt = int(brief.get("min_texts", 0))
        lines.append(f"{label}（需要图片 {need_img}，需要文字 {need_txt}）")
    body = "\n".join(f"{i}. {line}" for i, line in enumerate(lines, start=1))
    return (
        f"AI 暂不可用，相近表情：\n{body}\n"
        "发送「牛牛表情 + 关键词」制作，或「牛牛表情详情 + 关键词」查看参数。"
    )


def format_missing_materials(
    info: dict[str, Any],
    *,
    n_images: int,
    n_texts: int,
    reason: str = "",
) -> str:
    params = info.get("params") or {}
    min_images = int(params.get("min_images", 0))
    max_images = int(params.get("max_images", 999))
    min_texts = int(params.get("min_texts", 0))
    max_texts = int(params.get("max_texts", 999))
    label = keyword_label(info, fallback_key=str(info.get("key") or ""))
    header = f"推荐表情：{label}"
    if reason:
        header += f"（{reason}）"
    lines: list[str] = [header]
    if not (min_images <= n_images <= max_images):
        lines.append(
            f"图片数量不符，应为 {format_param_range(min_images, max_images)}，"
            f"实际传入 {n_images}"
        )
    if not (min_texts <= n_texts <= max_texts):
        lines.append(
            f"文字数量不符，应为 {format_param_range(min_texts, max_texts)}，"
            f"实际传入 {n_texts}"
        )
    if len(lines) == 1:
        lines.append("材料已够，可直接发送「牛牛表情 + 关键词」制作。")
    else:
        lines.append("附图、@某人 或「自己」会作为图片；文字请用空格分成多段。")
    return "\n".join(lines)


async def load_candidate_briefs(
    client: MemeClient,
    query: str,
    *,
    top_k: int,
) -> list[dict[str, Any]]:
    search_keys = await client.search(query) if query else []
    infos = await client.infos()
    keys = rank_candidate_keys(query, search_keys=search_keys, infos=infos, top_k=top_k)
    by_key = infos_by_key(infos)
    return [candidate_brief(by_key[key]) for key in keys if key in by_key]


async def plan_recommend(
    client: MemeClient,
    *,
    query: str,
    n_images: int,
    user_texts: list[str],
    ai_enabled: bool,
    gateways: list[Any],
    top_k: int,
    ai_timeout: float,
) -> RecommendPlan:
    candidates = await load_candidate_briefs(client, query, top_k=top_k)
    if not candidates:
        return RecommendPlan(
            key="",
            info=None,
            texts=[],
            reason="",
            candidates=[],
            used_ai=False,
            fallback_list=False,
        )

    if ai_enabled:
        chain = resolve_ai_credentials_chain(gateways)
        if not chain:
            return RecommendPlan(
                key="",
                info=None,
                texts=[],
                reason="",
                candidates=candidates,
                used_ai=False,
                fallback_list=True,
            )
        pick = None
        for creds in chain:
            pick = await request_recommend_pick(
                creds,
                query=query,
                n_images=n_images,
                n_texts_hint=len(user_texts),
                candidates=candidates,
                timeout_sec=ai_timeout,
            )
            if pick is not None:
                break
        if pick is None:
            return RecommendPlan(
                key="",
                info=None,
                texts=[],
                reason="",
                candidates=candidates,
                used_ai=False,
                fallback_list=True,
            )
    else:
        first = candidates[0]
        key = str(first.get("key") or "")
        info = await client.info(key) if key else None
        return RecommendPlan(
            key=key,
            info=info if isinstance(info, dict) else None,
            texts=list(user_texts),
            reason="",
            candidates=candidates,
            used_ai=False,
            fallback_list=False,
        )

    if not pick.key:
        return RecommendPlan(
            key="",
            info=None,
            texts=[],
            reason=pick.reason,
            candidates=candidates,
            used_ai=True,
            fallback_list=False,
        )

    info = await client.info(pick.key)
    texts = pick.texts or list(user_texts)
    return RecommendPlan(
        key=pick.key,
        info=info if isinstance(info, dict) else None,
        texts=texts,
        reason=pick.reason,
        candidates=candidates,
        used_ai=True,
        fallback_list=False,
    )


def plan_can_make(plan: RecommendPlan, *, n_images: int) -> bool:
    if not plan.key or not isinstance(plan.info, dict):
        return False
    params = plan.info.get("params") or {}
    return count_params_ok(params, n_images=n_images, n_texts=len(plan.texts))
