"""Optional OpenAI polish for sales replies — never overrides Must-Tip numbers."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.config import Settings
from app.models import SalesCoachRequest, SalesCoachResponse


class _SalesPolish(BaseModel):
    suggested_reply: str = Field(description="SMS-ready reply, same intent, under 320 chars if possible")


async def maybe_enrich_sales_reply(
    settings: Settings,
    response: SalesCoachResponse,
    body: SalesCoachRequest,
) -> SalesCoachResponse:
    if not settings.llm_enabled:
        return response
    try:
        from pydantic_ai import Agent

        agent = Agent(
            f"openai:{settings.openai_model}",
            output_type=_SalesPolish,
            system_prompt=(
                "You are a master barter salesperson for Barter of America / Barter Vegas. "
                "Rewrite the suggested SMS to sound natural and confident. "
                "Never remove Must-Tip-Account structure, batch-of-5, or dollar amounts. "
                "Never be pushy on first contact. Never explain barter basics to prior members. "
                "For signup/close: keep waived fee, single join URL, form-only steps."
            ),
        )
        prompt = (
            f"Business: {body.business_type}\n"
            f"Prior barter member: {body.prior_barter_member}\n"
            f"Their message: {body.their_last_message}\n"
            f"Stage: {response.stage}\n"
            f"Draft reply: {response.suggested_reply}\n"
            f"Coaching: {response.coaching_notes}"
        )
        result = await agent.run(prompt)
        response.suggested_reply = result.output.suggested_reply
    except Exception:
        pass
    return response
