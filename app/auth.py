from fastapi import Header, HTTPException, Query

from app.config import get_settings


def require_api_key(
    x_boa_api_key: str | None = Header(default=None, alias="X-Boa-Api-Key"),
    api_key: str | None = Query(default=None),
) -> None:
    settings = get_settings()
    expected = settings.broker_brain_api_key.strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Broker Brain API key is not configured. Set BROKER_BRAIN_API_KEY in .env",
        )

    provided = (x_boa_api_key or api_key or "").strip()
    if not provided or provided != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
