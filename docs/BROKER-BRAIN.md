# Broker Brain v0.1

Master barter broker layer for Barter of America. Sits **behind** the member app — ranks matches and drafts trade proposals using proprietary playbook heuristics, with optional OpenAI enrichment via pydantic-ai.

## Architecture

```
individual-app  →  broker-brain (8788)  →  IndividualAppApi.asp (Alamo)
                         │
                   playbook + case studies
                   optional pydantic-ai
```

Settlement always flows through Alamo (`trade_propose` / `trade_approve`) — Broker Brain never posts trades directly.

## Quick start

```powershell
cd BoA.NET\broker-brain
copy .env.example .env
# Edit .env: BROKER_BRAIN_API_KEY, INDIVIDUAL_APP_API_KEY
.\run.ps1
```

Health: http://127.0.0.1:8788/v1/health

## API

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| GET | `/v1/health` | — | Status |
| POST | `/v1/recommend` | `X-Boa-Api-Key` | Rank matches + broker narrative |
| POST | `/v1/trade/draft` | `X-Boa-Api-Key` | Draft trade amount + description |

### Recommend

```json
POST /v1/recommend
X-Boa-Api-Key: your-broker-brain-key

{
  "member_token": "from_individual_app_login"
}
```

### Trade draft

```json
POST /v1/trade/draft
{
  "member_token": "...",
  "match_id": 12,
  "role": "buyer",
  "offer_mode": "items"
}
```

## Playbook (rule-based)

Implemented in `app/services/playbook.py`:

1. Anchor high with narrative justification
2. Walk-away when counter &lt; 92% of anchor (or resistant tone)
3. Non-monetary sweeteners when value is stuck
4. Leave ~15% relationship equity + future favor
5. Case-study retrieval from `data/case_studies.json`

Set `LLM_PROVIDER=openai` + `OPENAI_API_KEY` to rewrite copy with pydantic-ai (optional).

## Individual app

Set in `individual-app/.env`:

```
EXPO_PUBLIC_BROKER_BRAIN_URL=http://127.0.0.1:8788
EXPO_PUBLIC_BROKER_BRAIN_KEY=same-as-BROKER_BRAIN_API_KEY
```

Matches screen shows **Broker recommends** card when configured.

## Related

- [INDIVIDUAL-APP-API.md](../docs/INDIVIDUAL-APP-API.md)
- [agent-hub](../agent-hub/) — email/applications (port 8787, separate service)
