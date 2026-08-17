from __future__ import annotations

from app.config import Settings
from app.models import MatchCandidate, RecommendResponse, TradeDraftResponse
from app.services.alamo_client import AlamoApiError, AlamoClient
from app.services.playbook import (
    anchor_narrative,
    build_recommendation_narrative,
    find_similar_case,
    score_match,
    should_walk_away,
    suggest_sweeteners,
    suggest_trade_amount,
    detect_tone,
)
from app.agent.broker_agent import maybe_enrich_recommendation, maybe_enrich_trade_draft


def _primary_listing(listings: list[dict]) -> dict | None:
    active = [l for l in listings if (l.get("status") or "active").lower() == "active"]
    if not active:
        return listings[0] if listings else None
    wants = [l for l in active if (l.get("listingType") or "").lower() == "want"]
    return wants[0] if wants else active[0]


def _to_candidate(raw: dict, score: float, reasons: list[str]) -> MatchCandidate:
    return MatchCandidate(
        match_id=int(raw.get("matchId") or raw.get("match_id") or 0),
        other_mem_id=int(raw.get("otherMemId") or raw.get("other_mem_id") or 0),
        display_name=str(raw.get("displayName") or raw.get("display_name") or ""),
        listing_id=int(raw["listingId"]) if raw.get("listingId") else None,
        title=str(raw.get("title") or ""),
        listing_type=raw.get("listingType") or raw.get("listing_type"),
        score=round(score, 1),
        score_reasons=reasons,
    )


async def build_recommendation(
    settings: Settings,
    member_token: str,
    latitude: float | None = None,
    longitude: float | None = None,
) -> RecommendResponse:
    client = AlamoClient(settings)
    entitlements: dict = {}
    try:
        matches = await client.match_list(member_token)
        listings = await client.listing_mine(member_token)
        balance = await client.balance(member_token)
        entitlements = await client.entitlements(member_token)
    except AlamoApiError as exc:
        return RecommendResponse(
            ok=False,
            headline="Broker unavailable",
            narrative=f"Could not reach member data: {exc.message}",
            tier="standard",
        )

    my_listing = _primary_listing(listings)
    ranked: list[MatchCandidate] = []
    for raw in matches:
        score, reasons = score_match(my_listing, raw, balance)
        ranked.append(_to_candidate(raw, score, reasons))
    ranked.sort(key=lambda c: c.score, reverse=True)

    if not ranked:
        return RecommendResponse(
            ok=True,
            headline="No matches yet",
            narrative="Post a clear have/want listing and keep swiping — I'll rank deals as connections form.",
            ranked_matches=[],
            balance_t=balance,
            tier=str(entitlements.get("tier") or "free"),
        )

    top = ranked[0]
    context_text = " ".join(
        filter(
            None,
            [
                my_listing.get("title") if my_listing else "",
                my_listing.get("description") if my_listing else "",
                top.title,
            ],
        )
    )
    case = find_similar_case(context_text, settings.data_dir)
    sweeteners = suggest_sweeteners(settings.data_dir, case)
    narrative = build_recommendation_narrative(top.model_dump(), sweeteners, case)
    headline = f"Best next trade: {top.display_name or 'connection'}"
    case_id = str(case["id"]) if case else None

    response = RecommendResponse(
        ok=True,
        headline=headline,
        narrative=narrative,
        recommended=top,
        ranked_matches=ranked[:5],
        sweeteners=sweeteners,
        walk_away_ok=False,
        case_study_id=case_id,
        tier=str(entitlements.get("tier") or "free"),
        balance_t=balance,
    )
    return await maybe_enrich_recommendation(settings, response, my_listing, top.model_dump())


async def build_trade_draft(
    settings: Settings,
    member_token: str,
    match_id: int,
    role: str,
    offer_mode: str,
    counter_amount: float | None,
    counterparty_tone: str | None,
) -> TradeDraftResponse:
    client = AlamoClient(settings)
    profile_payload = await client.profile_get(member_token)
    profile = profile_payload.get("data") or {}
    my_mem_id = int(profile.get("memId") or 0)

    matches = await client.match_list(member_token)
    match = next((m for m in matches if int(m.get("matchId") or 0) == match_id), None)
    if not match:
        raise AlamoApiError("match_not_found", f"No active match #{match_id}")

    listings = await client.listing_mine(member_token)
    my_listing = _primary_listing(listings)
    balance = await client.balance(member_token)

    other_id = int(match.get("otherMemId") or 0)
    role_norm = role.strip().lower()
    if role_norm not in ("buyer", "seller"):
        role_norm = "buyer" if (my_listing or {}).get("listingType") == "want" else "seller"

    buyer_mem_id = my_mem_id if role_norm == "buyer" else other_id
    seller_mem_id = other_id if role_norm == "buyer" else my_mem_id

    fair_hint = None
    if my_listing:
        try:
            fair_hint = float(my_listing.get("fairValueHint") or 0) or None
        except (TypeError, ValueError):
            fair_hint = None

    tone = counterparty_tone or detect_tone(match.get("title") or "")
    amount = 0.0
    if offer_mode.strip().lower() == "t_dollars":
        amount = suggest_trade_amount(fair_hint, match.get("listingType"), balance)
        if counter_amount is not None and counter_amount > 0:
            amount = counter_amount

    title = match.get("title") or "connected trade"
    listing_type = match.get("listingType")
    description = (
        f"Straight barter — {title} as described."
        if amount <= 0
        else f"T${amount:.2f} trade — {title}."
    )
    anchor = anchor_narrative(title, listing_type, fair_hint)
    context = f"{title} {match.get('listingType') or ''} {my_listing.get('title') if my_listing else ''}"
    case = find_similar_case(context, settings.data_dir)
    sweeteners = suggest_sweeteners(settings.data_dir, case)
    walk = should_walk_away(counter_amount, amount or (fair_hint or 25), tone)

    draft = TradeDraftResponse(
        ok=True,
        buyer_mem_id=buyer_mem_id,
        seller_mem_id=seller_mem_id,
        amount=round(amount, 2),
        description=description,
        anchor_narrative=anchor,
        sweeteners=sweeteners,
        walk_away_ok=walk,
        case_study_id=str(case["id"]) if case else None,
    )
    return await maybe_enrich_trade_draft(settings, draft, match, my_listing, tone)
