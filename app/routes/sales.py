from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.config import get_settings
from app.models import MustTipOfferRequest, MustTipOfferResponse, SalesCoachRequest, SalesCoachResponse, SignupGuideResponse
from app.services.sales_service import build_must_tip_response, get_signup_guide, run_sales_coach

router = APIRouter(prefix="/sales", tags=["sales"])


@router.get("/signup/guide", response_model=SignupGuideResponse, dependencies=[Depends(require_api_key)])
def signup_guide() -> SignupGuideResponse:
    """How to sign up business owners — steps, scripts, and do-not rules for the salesperson agent."""
    settings = get_settings()
    return get_signup_guide(settings)


@router.post("/coach", response_model=SalesCoachResponse, dependencies=[Depends(require_api_key)])
async def sales_coach(body: SalesCoachRequest) -> SalesCoachResponse:
    """Draft the next SMS for recruiting a prospect — uses your sales case studies."""
    settings = get_settings()
    return await run_sales_coach(settings, body)


@router.post("/offer/must-tip", response_model=MustTipOfferResponse, dependencies=[Depends(require_api_key)])
def must_tip_offer(body: MustTipOfferRequest) -> MustTipOfferResponse:
    """Generate Must-Tip-Account batch offer (e.g. 5 pairs = 100 T$ + $20 cash tip)."""
    settings = get_settings()
    return build_must_tip_response(settings, body)
