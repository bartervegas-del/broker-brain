"""Custom actions for NeMo Guardrails (optional hooks)."""

from __future__ import annotations


async def barter_context(context: dict | None = None) -> dict:
    """Inject read-only policy context into the rails state."""
    ctx = context or {}
    return {
        "country": ctx.get("country", "US"),
        "locale": ctx.get("locale", "en"),
        "can_settle": False,
    }
