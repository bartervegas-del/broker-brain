"""Business owner signup playbook — teach salesperson agent how to close with the join form."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_signup_guide(data_dir: Path) -> dict[str, Any]:
    path = data_dir / "business_owner_signup.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _expert_signup_tips(data_dir: Path) -> list[dict[str, str]]:
    from app.knowledge.store import list_stories

    tips: list[dict[str, str]] = []
    for row in list_stories(data_dir):
        steps = (row.get("sSignupSteps") or "").strip()
        after = (row.get("sAfterSignup") or "").strip()
        if not steps and not after:
            continue
        tips.append(
            {
                "expert_name": row.get("sExpertName") or "",
                "title": row.get("sTitle") or "",
                "signup_steps": steps,
                "after_signup": after,
            }
        )
    return tips


def signup_step_lines(data_dir: Path) -> list[str]:
    guide = load_signup_guide(data_dir)
    lines: list[str] = []
    for step in guide.get("steps") or []:
        title = step.get("title") or ""
        detail = step.get("detail") or ""
        if title:
            lines.append(f"{title}: {detail}" if detail else title)
    for tip in _expert_signup_tips(data_dir):
        if tip.get("signup_steps"):
            prefix = f"({tip['expert_name']}) " if tip.get("expert_name") else ""
            lines.append(f"{prefix}{tip['signup_steps']}")
    return lines


def signup_do_not(data_dir: Path) -> list[str]:
    guide = load_signup_guide(data_dir)
    items = list(guide.get("do_not") or [])
    return items


def detect_signup_signal(text: str) -> str | None:
    lower = text.lower()
    if any(w in lower for w in ("signed up", "filled the form", "submitted", "application sent", "done the form")):
        return "submitted"
    if any(w in lower for w in ("how do i join", "how to join", "sign up", "signup", "register")):
        return "asked_join"
    if any(w in lower for w in ("what's required", "whats required", "what is required", "what do i need")):
        return "whats_required"
    if any(w in lower for w in ("form", "website", "link", "url")):
        return "form_question"
    if any(w in lower for w in ("membership fee", "cost to join", "how much to join", "monthly fee")):
        return "membership_fee"
    return None


def build_signup_reply(
    *,
    data_dir: Path,
    join_url: str,
    signal: str | None,
    prior_barter_member: bool | None,
) -> tuple[str, list[str]]:
    guide = load_signup_guide(data_dir)
    samples = guide.get("sample_replies") or {}
    handlers = guide.get("objection_handlers") or {}
    coaching: list[str] = []

    if prior_barter_member is True and samples.get("prior_member"):
        reply = samples["prior_member"].replace("www.bartervegas.com", join_url.replace("https://", "").replace("http://", ""))
    elif signal == "submitted":
        reply = samples.get("after_submit") or (
            "Got it — once your application comes through I'll make sure your profile is set up."
        )
        coaching.append("They submitted — confirm receipt and set expectation for broker approval.")
    elif signal == "membership_fee":
        reply = handlers.get("membership_fee") or samples.get("send_link") or build_default_close(join_url, guide)
        coaching.append("Lead with waived fee — do not quote standard monthly dues.")
    elif signal in ("asked_join", "whats_required", "form_question"):
        if signal == "form_question":
            reply = samples.get("form_help") or build_default_close(join_url, guide)
        else:
            reply = handlers.get("whats_required") or samples.get("send_link") or build_default_close(join_url, guide)
        coaching.append("Answer with form fields + waived fee + single URL.")
    else:
        reply = samples.get("send_link") or build_default_close(join_url, guide)
        coaching.append("Send link only when warm — form only, fee waived.")

    coaching.extend([f"Step: {line}" for line in signup_step_lines(data_dir)[:3]])
    return reply.strip(), coaching


def build_default_close(join_url: str, guide: dict[str, Any]) -> str:
    url = join_url or guide.get("join_url") or "https://www.bartervegas.com"
    display = url.replace("https://", "").replace("http://", "")
    return f"Just fill the form online — no membership fee to join, it's waived! Join for free today: {display}"


def signup_guide_payload(data_dir: Path, join_url: str | None = None) -> dict[str, Any]:
    guide = load_signup_guide(data_dir)
    url = join_url or guide.get("join_url") or "https://www.bartervegas.com"
    expert = _expert_signup_tips(data_dir)
    return {
        "headline": guide.get("headline") or "Sign up business owners",
        "join_url": url,
        "alternate_join_url": guide.get("alternate_join_url"),
        "when_to_send_link": guide.get("when_to_send_link") or [],
        "steps": guide.get("steps") or [],
        "what_they_need": guide.get("what_they_need") or [],
        "do_not": signup_do_not(data_dir),
        "sample_replies": guide.get("sample_replies") or {},
        "objection_handlers": guide.get("objection_handlers") or {},
        "expert_tips": expert,
    }
