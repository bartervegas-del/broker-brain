# Barter Broker Brain — dual country deploy

Run **one broker-brain process per country** (US and Mexico point at different IndividualAppApi hosts).

## US

```powershell
cd broker-brain
copy .env.example .env
# Set INDIVIDUAL_APP_API_BASE=http://boa.runasp.net/admin/IndividualAppApi.asp
# Set BROKER_COUNTRY=US  BROKER_LOCALE=en  BROKER_BRAIN_PORT=8788
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8788
```

App `.env`:

```env
EXPO_PUBLIC_BROKER_BRAIN_URL=http://192.168.0.29:8788
EXPO_PUBLIC_BROKER_BRAIN_KEY=same-as-BROKER_BRAIN_API_KEY
```

## Mexico

Second terminal — copy `.env.mexico.example` → `.env` (or duplicate `.env` with MX values):

```env
INDIVIDUAL_APP_API_BASE=http://barterdemexico.runasp.net/admin/IndividualAppApi.asp
BROKER_COUNTRY=MX
BROKER_LOCALE=es
BROKER_BRAIN_PORT=8789
```

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8789
```

Mexico mobile `.env`:

```env
EXPO_PUBLIC_BROKER_BRAIN_URL=http://192.168.0.29:8789
EXPO_PUBLIC_BROKER_BRAIN_KEY=your_mx_broker_key
```

## NeMo Guardrails (optional)

```powershell
pip install nemoguardrails
# .env: LLM_PROVIDER=openai  OPENAI_API_KEY=sk-...  GUARDRAILS_ENABLED=true
```

Config: `broker-brain/guardrails_config/` (`config.yml`, `rails.co`).

## API

| Endpoint | Purpose |
|----------|---------|
| `GET /v1/health` | Status + country |
| `POST /v1/recommend` | Ranked match advice |
| `POST /v1/trade/draft` | Trade copy draft |
| `POST /v1/chat` | Broker assistant chat |

All POST routes require header `X-Boa-Api-Key: BROKER_BRAIN_API_KEY` and body `member_token`.
