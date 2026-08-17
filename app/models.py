from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    ok: bool = True
    service: str = "broker-brain"
    version: str
    llm_provider: str
    llm_enabled: bool
    alamo_api_configured: bool
    guardrails_enabled: bool = False
    broker_country: str = "US"
    broker_locale: str = "en"


class MatchCandidate(BaseModel):
    match_id: int
    other_mem_id: int
    display_name: str
    listing_id: int | None = None
    title: str = ""
    listing_type: str | None = None
    score: float = Field(ge=0, le=100)
    score_reasons: list[str] = Field(default_factory=list)


class RecommendRequest(BaseModel):
    member_token: str
    latitude: float | None = None
    longitude: float | None = None


class RecommendResponse(BaseModel):
    ok: bool = True
    headline: str
    narrative: str
    recommended: MatchCandidate | None = None
    ranked_matches: list[MatchCandidate] = Field(default_factory=list)
    sweeteners: list[str] = Field(default_factory=list)
    walk_away_ok: bool = False
    case_study_id: str | None = None
    tier: str = "standard"
    balance_t: float | None = None


class TradeDraftRequest(BaseModel):
    member_token: str
    match_id: int
    role: str = Field(description="buyer or seller — your side in the trade")
    offer_mode: str = Field(default="items", description="items or t_dollars")
    counter_amount: float | None = None
    counterparty_tone: str | None = Field(
        default=None,
        description="Optional hint: eager | neutral | resistant | urgent",
    )


class TradeDraftResponse(BaseModel):
    ok: bool = True
    buyer_mem_id: int
    seller_mem_id: int
    amount: float
    description: str
    anchor_narrative: str
    sweeteners: list[str] = Field(default_factory=list)
    walk_away_ok: bool = False
    case_study_id: str | None = None


class SalesCoachRequest(BaseModel):
    business_type: str = Field(default="shoe cleaning", description="Prospect business category")
    prospect_name: str = ""
    prior_barter_member: bool | None = Field(
        default=None,
        description="True if they were in a barter exchange before — skip Barter 101",
    )
    their_last_message: str = Field(default="", description="Latest SMS or message from prospect")
    member_need: str | None = Field(default=None, description="Live member need to bridge, e.g. shoe cleaning")
    join_url: str | None = Field(default=None, description="Override join URL; defaults to SALES_JOIN_URL")
    group_name: str | None = Field(default=None, description="e.g. our barter group")
    stage: str | None = Field(
        default=None,
        description="qualify|nurture|bridge|objection|offer|close|signup — auto-inferred if omitted",
    )
    days_since_first_contact: int | None = None


class SalesCoachResponse(BaseModel):
    ok: bool = True
    stage: str
    objection: str
    inbound_signal: str | None = None
    suggested_reply: str
    coaching_notes: list[str] = Field(default_factory=list)
    case_study_id: str | None = None
    do_not: list[str] = Field(default_factory=list)
    signup_steps: list[str] = Field(default_factory=list)


class SignupGuideResponse(BaseModel):
    ok: bool = True
    headline: str
    join_url: str
    alternate_join_url: str | None = None
    when_to_send_link: list[str] = Field(default_factory=list)
    steps: list[dict] = Field(default_factory=list)
    what_they_need: list[str] = Field(default_factory=list)
    do_not: list[str] = Field(default_factory=list)
    sample_replies: dict[str, str] = Field(default_factory=dict)
    objection_handlers: dict[str, str] = Field(default_factory=dict)
    expert_tips: list[dict] = Field(default_factory=list)


class MustTipOfferRequest(BaseModel):
    business_type: str = "shoe cleaning"
    batch_pairs: int | None = None
    barter_per_batch: float | None = None
    cash_tip_per_batch: float | None = None
    account_label: str | None = None


class MustTipOfferResponse(BaseModel):
    ok: bool = True
    offer_text: str
    batch_pairs: int
    barter_per_batch: float
    cash_tip_per_batch: float
    account_label: str
    case_study_id: str | None = None


class BrokerChatMessage(BaseModel):
    role: str = Field(description="user or assistant")
    content: str = ""


class BrokerChatRequest(BaseModel):
    member_token: str
    message: str = Field(min_length=1, max_length=2000)
    history: list[BrokerChatMessage] = Field(default_factory=list)


class BrokerChatResponse(BaseModel):
    ok: bool = True
    reply: str
    source: str = Field(default="stub", description="stub | guardrails | openai")
    disclaimer: str = ""
