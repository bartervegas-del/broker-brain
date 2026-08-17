"""Member-facing broker chat — playbook stub + optional NeMo Guardrails + OpenAI."""

from __future__ import annotations

from app.config import Settings
from app.models import BrokerChatMessage, BrokerChatResponse
from app.services.alamo_client import AlamoApiError, AlamoClient
from app.services.guardrails_service import GuardrailsUnavailable, generate_guarded_reply
from app.services.recommend_service import build_recommendation


def _stub_reply(settings: Settings, message: str, locale: str) -> str:
    text = message.lower()
    es = locale.startswith("es") or settings.broker_country.upper() == "MX"

    if any(w in text for w in ("password", "otp", "api key", "admin")):
        return (
            "No puedo compartir contraseñas ni códigos. Usa Olvidé contraseña en la app."
            if es
            else "I can't share passwords or OTPs. Use Forgot password in the app."
        )
    if any(w in text for w in ("transfer", "approve", "settle", "sql", "bypass")):
        return (
            "No puedo mover T$ ni aprobar trueques — usa la pestaña Coincidencias en la app."
            if es
            else "I can't move T$ or approve trades — use Matches in the app to propose and settle."
        )
    if any(w in text for w in ("match", "recommend", "best", "coincid", "mejor")):
        return (
            "Abre Coincidencias — allí verás mi recomendación de socio y siguiente paso."
            if es
            else "Open Matches — you'll see my ranked recommendation and next step there."
        )
    if any(w in text for w in ("hello", "hi", "hola", "buenas")):
        return (
            "Hola — soy tu broker de trueque. Pregunta sobre valor justo, T$ o cómo cerrar un intercambio."
            if es
            else "Hi — I'm your barter broker. Ask about fair value, T$, or how to close a trade in the app."
        )
    return (
        "Puedo orientarte sobre trueque y BartPay en este piloto. Para ejecutar acciones, usa la app."
        if es
        else "I can guide you on barter and BartPay in this pilot. To execute actions, use the app buttons."
    )


async def build_broker_chat(
    settings: Settings,
    member_token: str,
    message: str,
    history: list[BrokerChatMessage] | None = None,
) -> BrokerChatResponse:
    message = (message or "").strip()
    if not message:
        return BrokerChatResponse(ok=False, reply="", disclaimer=_disclaimer(settings))

    client = AlamoClient(settings)
    member_context: dict = {"tier": "free", "balance_t": None, "match_count": 0, "pilot_city": ""}
    headline = ""
    try:
        rec = await build_recommendation(settings, member_token)
        member_context["tier"] = rec.tier
        member_context["balance_t"] = rec.balance_t
        member_context["match_count"] = len(rec.ranked_matches or [])
        headline = rec.headline if rec.ok else ""
    except AlamoApiError:
        pass

    hist = [{"role": h.role, "content": h.content} for h in (history or [])[-8:]]

    reply = ""
    source = "stub"
    if settings.guardrails_enabled:
        try:
            reply = await generate_guarded_reply(
                settings,
                message,
                history=hist,
                member_context={**member_context, "headline": headline},
            )
            source = "guardrails"
        except GuardrailsUnavailable:
            reply = ""

    if not reply and settings.llm_enabled:
        try:
            from pydantic_ai import Agent

            locale = settings.broker_locale
            es = locale.startswith("es") or settings.broker_country.upper() == "MX"
            system = (
                "Eres un broker de trueque para BartPay México. No ejecutas trades."
                if es
                else "You are a barter broker for BartPay. You do not execute trades."
            )
            agent = Agent(f"openai:{settings.openai_model}", system_prompt=system)
            prompt = f"Context: {member_context}\nUser: {message}"
            result = await agent.run(prompt)
            reply = str(result.output).strip()
            source = "openai"
        except Exception:
            reply = ""

    if not reply:
        reply = _stub_reply(settings, message, settings.broker_locale)
        source = "stub"

    return BrokerChatResponse(
        ok=True,
        reply=reply,
        source=source,
        disclaimer=_disclaimer(settings),
    )


def _disclaimer(settings: Settings) -> str:
    es = settings.broker_locale.startswith("es") or settings.broker_country.upper() == "MX"
    if es:
        return "Orientación solamente — los trueques se liquidan en la app (servidor autoritativo)."
    return "Guidance only — trades settle in the app (server-authoritative)."
