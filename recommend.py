"""表情推荐流水线：检索候选 →（可选）AI 选型 → 直出或提示。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

try:
    from .handlers_format import infos_by_key, keyword_label, primary_keyword
    from .recommend_ai import (
        candidate_brief,
        request_recommend_pick,
        resolve_ai_credentials_chain,
    )
    from .replies import format_params_mismatch, format_recommend_no_match, short_query
    from .resolve import count_params_ok
except ImportError:  # pragma: no cover
    from handlers_format import infos_by_key, keyword_label, primary_keyword
    from recommend_ai import (
        candidate_brief,
        request_recommend_pick,
        resolve_ai_credentials_chain,
    )
    from replies import format_params_mismatch, format_recommend_no_match, short_query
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


def format_candidate_fallback(
    candidates: list[dict[str, Any]],
    *,
    query: str = "",
    limit: int = 5,
) -> str:
    if not candidates:
        return format_recommend_no_match(query)
    lines: list[str] = []
    for brief in candidates[:limit]:
        key = str(brief.get("key") or "")
        kws = brief.get("keywords") or []
        label = " / ".join(str(item) for item in kws[:2]) if kws else key
        need_img = int(brief.get("min_images", 0))
        need_txt = int(brief.get("min_texts", 0))
        needs: list[str] = []
        if need_img:
            needs.append(f"需 {need_img} 张图")
        if need_txt:
            needs.append(f"需 {need_txt} 段字")
        suffix = f"（{'、'.join(needs)}）" if needs else ""
        lines.append(f"{label}{suffix}")
    body = "\n".join(f"{i}. {line}" for i, line in enumerate(lines, start=1))
    name = short_query(query)
    header = f"没找到和「{name}」特别搭的，相近的有：" if name else "没找到特别搭的，相近的有："
    first_keywords = candidates[0].get("keywords") or []
    first_label = str(first_keywords[0]).strip() if first_keywords else str(candidates[0].get("key") or "")
    example = f"发「牛牛表情 {first_label}」制作" if first_label else "发「牛牛表情 关键词」制作"
    return f"{header}\n{body}\n{example}，或换个说法再推荐。"


def format_missing_materials(
    info: dict[str, Any],
    *,
    n_images: int,
    n_texts: int,
    reason: str = "",
) -> str:
    key = str(info.get("key") or "")
    label = keyword_label(info, fallback_key=key)
    command_label = primary_keyword(info, fallback_key=key)
    params = info.get("params") or {}
    gap = format_params_mismatch(
        params if isinstance(params, dict) else {},
        n_images=n_images,
        n_texts=n_texts,
        label=command_label,
    )
    return f"推荐「{label}」\n{gap}"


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
    n_avatar_images: int,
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

    async def top1_plan(*, used_ai: bool) -> RecommendPlan:
        first = candidates[0]
        key = str(first.get("key") or "")
        info = await client.info(key) if key else None
        return RecommendPlan(
            key=key,
            info=info if isinstance(info, dict) else None,
            texts=list(user_texts),
            reason="",
            candidates=candidates,
            used_ai=used_ai,
            fallback_list=False,
        )

    if ai_enabled:
        chain = resolve_ai_credentials_chain(gateways)
        if not chain:
            # Provider 不可用时退化为 Top-1，避免只甩「AI 暂不可用」列表
            return await top1_plan(used_ai=False)
        pick = None
        for creds in chain:
            pick = await request_recommend_pick(
                creds,
                query=query,
                n_images=n_images,
                n_avatar_images=n_avatar_images,
                n_texts_hint=len(user_texts),
                candidates=candidates,
                timeout_sec=ai_timeout,
            )
            if pick is not None:
                break
        if pick is None:
            return await top1_plan(used_ai=False)
    else:
        return await top1_plan(used_ai=False)

    if not pick.key:
        return RecommendPlan(
            key="",
            info=None,
            texts=[],
            reason=pick.reason,
            candidates=candidates,
            used_ai=True,
            fallback_list=bool(candidates),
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
