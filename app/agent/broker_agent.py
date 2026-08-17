"""Optional pydantic-ai enrichment when OPENAI_API_KEY is configured."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.config import Settings
from app.models import RecommendResponse, TradeDraftResponse


class _RecommendEnrichment(BaseModel):
    headline: str = Field(description="Short member-facing headline, max 12 words")
    narrative: str = Field(description="2-3 sentences, confident broker tone, no fluff")


class _TradeEnrichment(BaseModel):
    description: str = Field(description="Trade description for settlement, one sentence")
    anchor_narrative: str = Field(description="Why this anchor is fair, one sentence")


async def maybe_enrich_recommendation(
    settings: Settings,
    response: RecommendResponse,
    my_listing: dict | None,
    top_match: dict,
) -> RecommendResponse:
    if not settings.llm_enabled:
        return response
    try:
        from pydantic_ai import Agent

        agent = Agent(
            f"openai:{settings.openai_model}",
            output_type=_RecommendEnrichment,
            system_prompt=(
                "You are a master barter broker for Barter of America. "
                "Rewrite recommendations to be confident, relationship-first, never overly polite. "
                "Anchor high with justification. Mention leaving value on the table for future trades."
            ),
        )
        prompt = (
            f"Draft headline and narrative.\n"
            f"My listing: {my_listing}\n"
            f"Recommended match: {top_match}\n"
            f"Sweeteners: {response.sweeteners}\n"
            f"Draft narrative: {response.narrative}"
        )
        result = await agent.run(prompt)
        out = result.output
        response.headline = out.headline
        response.narrative = out.narrative
    except Exception:
        pass
    return response


async def maybe_enrich_trade_draft(
    settings: Settings,
    draft: TradeDraftResponse,
    match: dict,
    my_listing: dict | None,
    tone: str,
) -> TradeDraftResponse:
    if not settings.llm_enabled:
        return draft
    try:
        from pydantic_ai import Agent

        agent = Agent(
            f"openai:{settings.openai_model}",
            output_type=_TradeEnrichment,
            system_prompt=(
                "You are a master barter broker. Write tight trade copy for a mobile app. "
                "If counterparty tone is resistant, do not sound desperate."
            ),
        )
        prompt = (
            f"Match: {match}\nMy listing: {my_listing}\nTone: {tone}\n"
            f"Amount T${draft.amount:.2f}\nDraft: {draft.description}"
        )
        result = await agent.run(prompt)
        out = result.output
        draft.description = out.description
        draft.anchor_narrative = out.anchor_narrative
    except Exception:
        pass
    return draft
