"""Optional NeMo Guardrails wrapper — falls back to stub if package or key missing."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import Settings

logger = logging.getLogger(__name__)

GUARDRAILS_DIR = Path(__file__).resolve().parent.parent.parent / "guardrails_config"


class GuardrailsUnavailable(Exception):
    pass


@lru_cache(maxsize=1)
def _rails_instance(settings_key: str):
    """Cached LLMRails — settings_key busts cache when env changes."""
    del settings_key
    try:
        from nemoguardrails import LLMRails, RailsConfig
    except ImportError as exc:
        raise GuardrailsUnavailable("nemoguardrails not installed") from exc

    if not GUARDRAILS_DIR.is_dir():
        raise GuardrailsUnavailable(f"guardrails config missing: {GUARDRAILS_DIR}")

    config = RailsConfig.from_path(str(GUARDRAILS_DIR))
    return LLMRails(config)


def guardrails_ready(settings: Settings) -> bool:
    return settings.guardrails_enabled and settings.llm_enabled


async def generate_guarded_reply(
    settings: Settings,
    user_message: str,
    history: list[dict[str, str]] | None = None,
    member_context: dict[str, Any] | None = None,
) -> str:
    if not guardrails_ready(settings):
        raise GuardrailsUnavailable("guardrails disabled or LLM not configured")

    os.environ.setdefault("BROKER_COUNTRY", settings.broker_country)
    os.environ.setdefault("BROKER_LOCALE", settings.broker_locale)

    rails = _rails_instance(f"{settings.openai_api_key}:{settings.broker_country}")

    messages: list[dict[str, str]] = []
    if member_context:
        summary = (
            f"[Member context: tier={member_context.get('tier', 'free')}, "
            f"balance_t={member_context.get('balance_t')}, "
            f"matches={member_context.get('match_count', 0)}, "
            f"pilot_city={member_context.get('pilot_city', '')}]"
        )
        messages.append({"role": "system", "content": summary})
    for item in history or []:
        role = item.get("role", "user")
        content = str(item.get("content", "")).strip()
        if content and role in ("user", "assistant"):
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_message.strip()})

    try:
        result = await rails.generate_async(messages=messages)
    except Exception as exc:
        logger.warning("guardrails generate failed: %s", exc)
        raise GuardrailsUnavailable(str(exc)) from exc

    if isinstance(result, dict):
        return str(result.get("content") or result.get("response") or "").strip()
    return str(result).strip()
