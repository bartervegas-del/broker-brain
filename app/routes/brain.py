from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_api_key
from app.config import get_settings
from app.models import (
    BrokerChatRequest,
    BrokerChatResponse,
    HealthResponse,
    RecommendRequest,
    RecommendResponse,
    TradeDraftRequest,
    TradeDraftResponse,
)
from app.services.alamo_client import AlamoApiError
from app.services.chat_service import build_broker_chat
from app.services.recommend_service import build_recommendation, build_trade_draft

router = APIRouter()
VERSION = "0.2.0"


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        ok=True,
        version=VERSION,
        llm_provider=settings.llm_provider,
        llm_enabled=settings.llm_enabled,
        alamo_api_configured=bool(
            settings.individual_app_api_key.strip()
            and not settings.individual_app_api_key.startswith("REPLACE_WITH")
        ),
        guardrails_enabled=settings.guardrails_enabled,
        broker_country=settings.broker_country,
        broker_locale=settings.broker_locale,
    )


@router.post(
    "/recommend",
    response_model=RecommendResponse,
    dependencies=[Depends(require_api_key)],
)
async def recommend(body: RecommendRequest) -> RecommendResponse:
    settings = get_settings()
    token = body.member_token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="member_token is required")
    return await build_recommendation(
        settings,
        token,
        latitude=body.latitude,
        longitude=body.longitude,
    )


@router.post(
    "/trade/draft",
    response_model=TradeDraftResponse,
    dependencies=[Depends(require_api_key)],
)
async def trade_draft(body: TradeDraftRequest) -> TradeDraftResponse:
    settings = get_settings()
    token = body.member_token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="member_token is required")
    try:
        return await build_trade_draft(
            settings,
            token,
            match_id=body.match_id,
            role=body.role,
            offer_mode=body.offer_mode,
            counter_amount=body.counter_amount,
            counterparty_tone=body.counterparty_tone,
        )
    except AlamoApiError as exc:
        raise HTTPException(status_code=400, detail=exc.message) from exc


@router.post(
    "/chat",
    response_model=BrokerChatResponse,
    dependencies=[Depends(require_api_key)],
)
async def broker_chat(body: BrokerChatRequest) -> BrokerChatResponse:
    settings = get_settings()
    token = body.member_token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="member_token is required")
    return await build_broker_chat(settings, token, body.message, body.history)
