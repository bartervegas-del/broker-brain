"""Barter salesperson playbook — recruitment, nurture, Must-Tip-Account offers."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal

SalesStage = Literal[
    "qualify",
    "nurture",
    "bridge",
    "objection",
    "offer",
    "close",
    "signup",
    "follow_up",
]

ObjectionType = Literal[
    "none",
    "low_cost",
    "direct_trade_only",
    "membership_fee",
    "skeptical",
    "whats_required",
    "unknown",
]


def load_sales_cases(data_dir: Path) -> list[dict[str, Any]]:
    from app.knowledge.store import load_sales_cases_merged

    return load_sales_cases_merged(data_dir)


def find_sales_case(business_type: str, data_dir: Path) -> dict[str, Any] | None:
    bt = business_type.strip().lower()
    for case in load_sales_cases(data_dir):
        if bt and bt in (case.get("business_type") or "").lower():
            return case
    for case in load_sales_cases(data_dir):
        if case.get("id") == "vegas-shoe-clean-must-tip-2026":
            return case
    return load_sales_cases(data_dir)[0] if load_sales_cases(data_dir) else None


def detect_inbound_signal(text: str) -> str | None:
    lower = text.lower()
    if any(w in lower for w in ("free ticket", "free tickets", "complimentary", "on the house")):
        return "free_offer"
    if any(w in lower for w in ("what's required", "whats required", "what is required", "what do i need")):
        return "whats_required"
    if any(w in lower for w in ("price", "$", "dlls", "dollars", "menu", "boot")):
        return "pricing_shared"
    if any(w in lower for w in ("low cost", "direct trade", "something in mind")):
        return "low_cost_objection"
    return None


def detect_objection(text: str) -> ObjectionType:
    lower = text.lower()
    if any(w in lower for w in ("what's required", "whats required", "what is required")):
        return "whats_required"
    if any(w in lower for w in ("low cost", "too cheap", "small amount", "unless your member", "direct trade")):
        return "low_cost"
    if any(w in lower for w in ("membership fee", "monthly fee", "cost to join", "how much to join")):
        return "membership_fee"
    if any(w in lower for w in ("not sure", "think about", "maybe later", "reluctant")):
        return "skeptical"
    return "unknown"


def infer_stage(
    *,
    prior_barter_member: bool | None,
    their_last_message: str,
    days_since_first_contact: int | None,
    member_need: str | None,
    explicit_stage: str | None,
) -> SalesStage:
    if explicit_stage and explicit_stage in (
        "qualify",
        "nurture",
        "bridge",
        "objection",
        "offer",
        "close",
        "signup",
        "follow_up",
    ):
        return explicit_stage  # type: ignore[return-value]

    from app.services.signup_playbook import detect_signup_signal

    signal = detect_inbound_signal(their_last_message)
    objection = detect_objection(their_last_message)
    signup_signal = detect_signup_signal(their_last_message)

    if signup_signal == "submitted":
        return "signup"
    if signup_signal in ("asked_join", "whats_required", "form_question", "membership_fee"):
        return "close"
    if objection == "whats_required":
        return "close"
    if objection in ("low_cost", "direct_trade_only"):
        return "offer"
    if signal == "free_offer" and member_need:
        return "bridge"
    if prior_barter_member is None:
        return "qualify"
    if prior_barter_member and days_since_first_contact and days_since_first_contact > 7:
        return "nurture"
    return "follow_up"


def qualify_question() -> str:
    return "Have you been a barter member before?"


def qualify_guidance(prior_barter_member: bool | None) -> str:
    if prior_barter_member is True:
        return "They know barter has value — skip Barter 101. Go straight to group fit and a concrete member need."
    if prior_barter_member is False:
        return "Briefly confirm value, then one concrete example from your group. Do not lecture."
    return "Open with: Have you been a barter member before?"


def build_must_tip_offer(
    *,
    batch_pairs: int = 5,
    barter_per_batch: float = 100,
    cash_tip_per_batch: float = 20,
    account_label: str = "Must-Tip-Account",
) -> str:
    pairs_word = "pair" if batch_pairs == 1 else "pairs"
    return (
        f"I understand. I can set you up as a \"{account_label}\" at cash tip and barter tip enforced "
        f"on sets of {batch_pairs} {pairs_word} only. So if someone brings {batch_pairs} {pairs_word}, "
        f"total payment is {barter_per_batch:.0f} barter dollars, plus {cash_tip_per_batch:.0f} cash tip."
    )


def build_bridge_message(member_need: str, group_name: str = "our barter group") -> str:
    need = member_need.strip() or "a service your business offers"
    return (
        f"Thank you! One of our barter members asked for {need} — "
        f"would you be interested in bartering with {group_name}?"
    )


def build_close_message(join_url: str, waived_fee: bool = True) -> str:
    fee_line = "no membership fee to join, it's waived! " if waived_fee else ""
    return f"Just fill the form online — {fee_line}Join for free today: {join_url}"


def coach_reply(
    *,
    data_dir: Path,
    business_type: str,
    prior_barter_member: bool | None,
    their_last_message: str,
    member_need: str | None,
    join_url: str,
    group_name: str,
    stage: SalesStage | None = None,
    days_since_first_contact: int | None = None,
    prospect_name: str = "",
) -> dict[str, Any]:
    case = find_sales_case(business_type, data_dir)
    resolved_stage = infer_stage(
        prior_barter_member=prior_barter_member,
        their_last_message=their_last_message,
        days_since_first_contact=days_since_first_contact,
        member_need=member_need,
        explicit_stage=stage,
    )
    objection = detect_objection(their_last_message)
    signal = detect_inbound_signal(their_last_message)
    coaching: list[str] = []
    reply = ""

    if resolved_stage == "qualify":
        reply = qualify_question()
        coaching.append(qualify_guidance(None))
    elif resolved_stage == "nurture":
        reply = "Thank you — I'll keep you posted when a member need matches your services. No pressure."
        coaching.append("Do not re-pitch yet. Wait for an inbound signal like a free offer or question.")
    elif resolved_stage == "bridge":
        need = member_need or "shoe cleaning"
        reply = build_bridge_message(need, group_name)
        coaching.append("They re-engaged on their own — this is the warm moment. Tie a live member need to their service.")
    elif resolved_stage == "offer":
        anchor = (case or {}).get("pricing_anchor") or {}
        reply = build_must_tip_offer(
            batch_pairs=int(anchor.get("batch_pairs") or 5),
            barter_per_batch=float(anchor.get("barter_per_batch") or 100),
            cash_tip_per_batch=float(anchor.get("cash_tip_per_batch") or 20),
        )
        coaching.append(
            "Low-ticket services need batch + tip structure — never single-pair at menu price in barter alone."
        )
    elif resolved_stage == "close":
        from app.services.signup_playbook import build_signup_reply, detect_signup_signal

        signup_signal = detect_signup_signal(their_last_message)
        reply, signup_coaching = build_signup_reply(
            data_dir=data_dir,
            join_url=join_url,
            signal=signup_signal or "whats_required",
            prior_barter_member=prior_barter_member,
        )
        coaching.extend(signup_coaching)
    elif resolved_stage == "signup":
        from app.services.signup_playbook import build_signup_reply, detect_signup_signal

        reply, signup_coaching = build_signup_reply(
            data_dir=data_dir,
            join_url=join_url,
            signal=detect_signup_signal(their_last_message) or "submitted",
            prior_barter_member=prior_barter_member,
        )
        coaching.extend(signup_coaching)
    else:
        reply = build_bridge_message(member_need or "services", group_name)
        coaching.append("Stay relationship-first. One clear ask per message.")

    if prior_barter_member is True:
        coaching.append("Prior exchange member — skip explaining how barter works.")

    if signal == "pricing_shared":
        coaching.append("They sent pricing — good sign. Move to Must-Tip batch offer, not line-item barter.")

    from app.services.signup_playbook import signup_do_not, signup_step_lines

    do_not = list((case or {}).get("do_not") or [])
    for item in signup_do_not(data_dir):
        if item not in do_not:
            do_not.append(item)

    return {
        "stage": resolved_stage,
        "objection": objection,
        "inbound_signal": signal,
        "suggested_reply": reply.strip(),
        "coaching_notes": coaching,
        "case_study_id": case.get("id") if case else None,
        "do_not": do_not,
        "prospect_name": prospect_name,
        "signup_steps": signup_step_lines(data_dir),
    }


def parse_price_menu(text: str) -> dict[str, float | None]:
    """Extract simple USD prices from ad text (e.g. boots 15, exotic 11)."""
    boots = re.search(r"boot[s]?[^\d]*(\d+(?:\.\d+)?)", text, re.I)
    exotic = re.search(r"(?:exotic|suede)[^\d]*(\d+(?:\.\d+)?)", text, re.I)
    return {
        "boot_clean_usd": float(boots.group(1)) if boots else None,
        "exotic_suede_usd": float(exotic.group(1)) if exotic else None,
    }
