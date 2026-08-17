from __future__ import annotations

from app.config import Settings
from app.models import (
    MustTipOfferRequest,
    MustTipOfferResponse,
    SalesCoachRequest,
    SalesCoachResponse,
    SignupGuideResponse,
)
from app.services.sales_playbook import build_must_tip_offer, coach_reply, find_sales_case
from app.services.signup_playbook import signup_guide_payload
from app.agent.sales_agent import maybe_enrich_sales_reply


def get_signup_guide(settings: Settings) -> SignupGuideResponse:
    payload = signup_guide_payload(settings.data_dir, settings.sales_join_url)
    return SignupGuideResponse(ok=True, **payload)


async def run_sales_coach(settings: Settings, body: SalesCoachRequest) -> SalesCoachResponse:
    result = coach_reply(
        data_dir=settings.data_dir,
        business_type=body.business_type,
        prior_barter_member=body.prior_barter_member,
        their_last_message=body.their_last_message,
        member_need=body.member_need,
        join_url=body.join_url or settings.sales_join_url,
        group_name=body.group_name or settings.sales_group_name,
        stage=body.stage,
        days_since_first_contact=body.days_since_first_contact,
        prospect_name=body.prospect_name or "",
    )
    response = SalesCoachResponse(
        ok=True,
        stage=result["stage"],
        objection=result["objection"],
        inbound_signal=result.get("inbound_signal"),
        suggested_reply=result["suggested_reply"],
        coaching_notes=result["coaching_notes"],
        case_study_id=result.get("case_study_id"),
        do_not=result.get("do_not") or [],
        signup_steps=result.get("signup_steps") or [],
    )
    return await maybe_enrich_sales_reply(settings, response, body)


def build_must_tip_response(settings: Settings, body: MustTipOfferRequest) -> MustTipOfferResponse:
    case = find_sales_case(body.business_type, settings.data_dir)
    anchor = (case or {}).get("pricing_anchor") or {}
    batch = body.batch_pairs or int(anchor.get("batch_pairs") or 5)
    barter = body.barter_per_batch if body.barter_per_batch is not None else float(anchor.get("barter_per_batch") or 100)
    cash = body.cash_tip_per_batch if body.cash_tip_per_batch is not None else float(anchor.get("cash_tip_per_batch") or 20)
    label = body.account_label or "Must-Tip-Account"
    text = build_must_tip_offer(
        batch_pairs=batch,
        barter_per_batch=barter,
        cash_tip_per_batch=cash,
        account_label=label,
    )
    return MustTipOfferResponse(
        ok=True,
        offer_text=text,
        batch_pairs=batch,
        barter_per_batch=barter,
        cash_tip_per_batch=cash,
        account_label=label,
        case_study_id=case.get("id") if case else None,
    )
