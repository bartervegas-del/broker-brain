# Expert Knowledge Admin — for barter experts (no tech)

Experts paste real stories in a simple web form. Stories are saved automatically and **teach the broker** — no JSON, no git, no code.

---

## For you (administrator)

### 1. Set a team password

In `broker-brain\.env`:

```env
KNOWLEDGE_ADMIN_PASSWORD=Pick-A-Team-Password-Share-With-Experts
SESSION_SECRET=any-long-random-string
```

Restart broker-brain (`.\run.ps1`) or redeploy on Render.

### 2. Give experts this link + password

**Local:** http://127.0.0.1:8788/knowledge/login  

**Live (after Render deploy):** `https://YOUR-BROKER-BRAIN-URL/knowledge/login`

Share the **team password** by phone or text — one password for all trusted experts.

---

## For your barter experts (copy/paste instructions)

1. Open the link your team lead sent you.  
2. Enter the **team password**.  
3. Click **Share a new story**.  
4. Fill in:
   - **Your name**
   - **Trade deal** or **Recruiting / sales**
   - **Short title**
   - **What happened** (tell it like you’d teach a new broker)
   - **What they said** (paste their text if you have it)
   - **What you did that worked**
   - **Exact message you sent** (optional but best for training)
   - **Signing up business owners** (recruiting stories only) — your signup script and what to do after they submit the form
5. Click **Save story**.

Done. You never touch files or code.

---

## Where stories are stored

- Database: `broker-brain/data/knowledge.db` (created automatically)
- Seed examples remain in `data/case_studies.json`, `data/sales_case_studies.json`, and `data/business_owner_signup.json`
- Broker reads **both** seed files + all expert stories on every recommend/coach call

---

## Live deploy note

On Render, mount a **persistent disk** on `/app/data` so `knowledge.db` survives redeploys — or stories reset when the container rebuilds. In Render dashboard: **Disk** → mount path `/app/data`.

---

## Security

- One shared team password (simple for experts). Change it if someone leaves the team.
- Do not expose the knowledge URL publicly without password.
- For stricter control later: per-expert passwords or Alamo admin SSO.
