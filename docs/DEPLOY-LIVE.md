# Deploy Broker Brain live (Render.com — recommended)

MonsterASP hosts Classic ASP only. Broker Brain is **Python FastAPI** — deploy to **Render**, **Railway**, or **Fly.io** (free/low-cost tiers work).

---

## 1. Push broker-brain to GitHub

Create a repo (or subfolder deploy) with:

```
broker-brain/
  Dockerfile
  requirements.txt
  app/
  data/
```

Do **not** commit `.env`.

---

## 2. Render.com (easiest)

1. https://render.com → **New +** → **Web Service**
2. Connect GitHub repo, root directory `broker-brain` (or repo root if only broker-brain)
3. **Environment:** Docker (uses `Dockerfile`)
4. **Instance:** Free or Starter ($7/mo for always-on)
5. Add **Environment variables:**

| Key | Value |
|-----|--------|
| `BROKER_BRAIN_API_KEY` | long random secret |
| `INDIVIDUAL_APP_API_KEY` | from boa.runasp.net Individual App API |
| `INDIVIDUAL_APP_API_BASE` | `http://boa.runasp.net/admin/IndividualAppApi.asp` |
| `SALES_JOIN_URL` | `https://www.bartervegas.com` |
| `SALES_GROUP_NAME` | `our barter group` |
| `LLM_PROVIDER` | `stub` (or `openai` + `OPENAI_API_KEY`) |

6. Deploy → note URL e.g. `https://broker-brain-xxxx.onrender.com`

**Health:** `https://YOUR-URL/v1/health` → `alamo_api_configured: true`

---

## 3. Point the individual app at live broker

In production / EAS env:

```env
EXPO_PUBLIC_BROKER_BRAIN_URL=https://broker-brain-xxxx.onrender.com
EXPO_PUBLIC_BROKER_BRAIN_KEY=same-as-BROKER_BRAIN_API_KEY
```

Rebuild app or restart Expo with new `.env`.

---

## 4. Test salesperson agent (your shoe-cleaning flow)

PowerShell (replace URL and key):

```powershell
$base = "https://broker-brain-xxxx.onrender.com"
$key = "your-broker-brain-api-key"
$headers = @{ "X-Boa-Api-Key" = $key; "Content-Type" = "application/json" }

# Step A — they texted free tickets; you bridge to member need
$body = @{
  business_type = "shoe cleaning"
  prior_barter_member = $true
  their_last_message = "Hey got some free tickets for you"
  member_need = "shoe cleaning"
  days_since_first_contact = 21
} | ConvertTo-Json
Invoke-RestMethod -Uri "$base/v1/sales/coach" -Method POST -Headers $headers -Body $body

# Step B — low cost objection → Must-Tip offer
$body = @{
  business_type = "shoe cleaning"
  prior_barter_member = $true
  their_last_message = "My services are such low cost unless your member has something in mind for a direct trade"
  member_need = "shoe cleaning"
} | ConvertTo-Json
Invoke-RestMethod -Uri "$base/v1/sales/coach" -Method POST -Headers $headers -Body $body

# Step C — what's required → close with waived fee + URL
$body = @{
  business_type = "shoe cleaning"
  prior_barter_member = $true
  their_last_message = "and whats required of me?"
} | ConvertTo-Json
Invoke-RestMethod -Uri "$base/v1/sales/coach" -Method POST -Headers $headers -Body $body
```

---

## 5. Teach the agent (add your deals)

Edit **`data/sales_case_studies.json`** — copy the shoe-cleaning entry as a template:

- `situation` — what happened
- `objection` — what they said
- `winning_move` — your exact strategy
- `sample_replies` — SMS text you actually send
- `pricing_anchor` — numbers for Must-Tip batches

Redeploy (Render auto-deploys on git push).

Optional: set `LLM_PROVIDER=openai` so pydantic-ai polishes tone **without changing your numbers**.

---

## 6. Keep secrets out of git

- `BROKER_BRAIN_API_KEY` — who calls the API (app, Zapier, your phone scripts)
- `INDIVIDUAL_APP_API_KEY` — broker → Alamo only

Never expose `INDIVIDUAL_APP_API_KEY` in the mobile app — only `BROKER_BRAIN_API_KEY` on client if needed, or call broker from a backend proxy later.

---

## Local vs live

| | Local | Live |
|---|--------|------|
| Broker URL | http://127.0.0.1:8788 | https://broker-brain-xxxx.onrender.com |
| Alamo | boa.runasp.net | same |
| Sales coach | /v1/sales/coach | same path on live URL |
