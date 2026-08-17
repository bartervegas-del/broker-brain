from __future__ import annotations

from typing import Any

import httpx

from app.config import Settings


class AlamoApiError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class AlamoClient:
    def __init__(self, settings: Settings):
        self.base = settings.individual_app_api_base.strip()
        self.api_key = settings.individual_app_api_key.strip()

    def _ensure_configured(self) -> None:
        if not self.api_key or self.api_key.startswith("REPLACE_WITH"):
            raise AlamoApiError("not_configured", "INDIVIDUAL_APP_API_KEY is not set in broker-brain .env")

    async def call(
        self,
        action: str,
        *,
        member_token: str | None = None,
        extra: dict[str, Any] | None = None,
        timeout: float = 20.0,
    ) -> dict[str, Any]:
        self._ensure_configured()
        form: dict[str, str] = {
            "action": action,
            "apiKey": self.api_key,
        }
        if member_token:
            form["memberToken"] = member_token
        if extra:
            for key, val in extra.items():
                if val is not None:
                    form[key] = str(val)

        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(self.base, data=form)
            resp.raise_for_status()
            payload = resp.json()

        if not isinstance(payload, dict):
            raise AlamoApiError("bad_response", "Alamo API returned non-JSON object")
        if not payload.get("ok"):
            raise AlamoApiError(
                str(payload.get("code") or "alamo_error"),
                str(payload.get("message") or "Alamo API error"),
            )
        return payload

    async def health(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = self.base
            if "?" in url:
                url = f"{url}&action=health&apiKey={self.api_key}"
            else:
                url = f"{url}?action=health&apiKey={self.api_key}"
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.json()

    async def profile_get(self, member_token: str) -> dict[str, Any]:
        return await self.call("profile_get", member_token=member_token)

    async def match_list(self, member_token: str) -> list[dict[str, Any]]:
        payload = await self.call("match_list", member_token=member_token)
        data = payload.get("data") or {}
        return list(data.get("matches") or [])

    async def listing_mine(self, member_token: str) -> list[dict[str, Any]]:
        payload = await self.call("listing_mine", member_token=member_token)
        data = payload.get("data") or {}
        return list(data.get("listings") or [])

    async def balance(self, member_token: str) -> float:
        payload = await self.call("balance", member_token=member_token)
        data = payload.get("data") or {}
        try:
            return float(data.get("balance") or data.get("tradeBalance") or 0)
        except (TypeError, ValueError):
            return 0.0

    async def entitlements(self, member_token: str) -> dict[str, Any]:
        payload = await self.call("entitlements", member_token=member_token)
        return dict(payload.get("data") or {})
