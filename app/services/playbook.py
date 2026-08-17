"""Master barter broker playbook — rule-based heuristics (BoA proprietary layer)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

LEAVE_ON_TABLE_PCT = 15.0
WALK_AWAY_FLOOR_RATIO = 0.92


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2}


def load_case_studies(data_dir: Path) -> list[dict[str, Any]]:
    from app.knowledge.store import load_trade_cases_merged

    return load_trade_cases_merged(data_dir)


def load_sweetener_pool(data_dir: Path) -> list[str]:
    path = data_dir / "sweeteners.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def find_similar_case(text: str, data_dir: Path) -> dict[str, Any] | None:
    tokens = _tokenize(text)
    if not tokens:
        return None
    best: dict[str, Any] | None = None
    best_score = 0
    for case in load_case_studies(data_dir):
        case_tokens = set(case.get("tags", []))
        case_tokens |= _tokenize(case.get("situation", ""))
        overlap = len(tokens & case_tokens)
        if overlap > best_score:
            best_score = overlap
            best = case
    return best if best_score >= 1 else None


def detect_tone(text: str) -> str:
    lower = text.lower()
    urgent = ("asap", "urgent", "today", "need now", "deadline", "running out")
    resistant = ("too much", "can't", "no way", "final offer", "take it or leave")
    eager = ("sounds good", "let's do it", "when can", "interested", "yes")
    if any(w in lower for w in urgent):
        return "urgent"
    if any(w in lower for w in resistant):
        return "resistant"
    if any(w in lower for w in eager):
        return "eager"
    return "neutral"


def anchor_narrative(title: str, listing_type: str | None, fair_hint: float | None = None) -> str:
    kind = "need" if listing_type == "want" else "offer"
    base = f"I'm positioning this {kind} around {title.strip() or 'this trade'}"
    if fair_hint and fair_hint > 0:
        base += f" at roughly T${fair_hint:.0f} fair value"
    base += " — based on timing and scarcity, not sticker price alone."
    return base


def suggest_sweeteners(
    data_dir: Path,
    case: dict[str, Any] | None,
    count: int = 2,
) -> list[str]:
    pool: list[str] = []
    if case and case.get("sweeteners"):
        pool.extend(case["sweeteners"])
    pool.extend(load_sweetener_pool(data_dir))
    seen: set[str] = set()
    out: list[str] = []
    for item in pool:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
        if len(out) >= count:
            break
    return out


def should_walk_away(
    counter_amount: float | None,
    anchor_amount: float,
    tone: str | None = None,
) -> bool:
    if counter_amount is None or anchor_amount <= 0:
        return False
    ratio = counter_amount / anchor_amount
    if ratio < WALK_AWAY_FLOOR_RATIO:
        return True
    if tone == "resistant" and ratio < 0.97:
        return True
    return False


def suggest_trade_amount(fair_hint: float | None, listing_type: str | None, balance: float) -> float:
    if fair_hint and fair_hint > 0:
        anchored = fair_hint * 1.08
        if balance > 0:
            return min(anchored, balance)
        return anchored
    if listing_type == "want":
        return min(25.0, max(balance, 0))
    return 0.0


def score_match(
    my_listing: dict[str, Any] | None,
    match: dict[str, Any],
    balance: float,
) -> tuple[float, list[str]]:
    score = 50.0
    reasons: list[str] = []

    their_type = (match.get("listingType") or match.get("listing_type") or "").lower()
    my_type = (my_listing.get("listingType") if my_listing else "") or ""
    my_type = my_type.lower() if my_type else ""

    if my_type == "want" and their_type == "have":
        score += 25
        reasons.append("They have what you want")
    elif my_type == "have" and their_type == "want":
        score += 25
        reasons.append("They want what you have")
    elif their_type:
        score += 8
        reasons.append("Listing type alignment partial")

    title = (match.get("title") or "").strip()
    if my_listing:
        my_title = (my_listing.get("title") or "").strip()
        if my_title and title:
            overlap = _tokenize(my_title) & _tokenize(title)
            if len(overlap) >= 2:
                score += 12
                reasons.append("Strong keyword overlap")

    if balance >= 25:
        score += 5
        reasons.append("T$ balance supports a topped-up trade")
    elif balance <= 0:
        score += 3
        reasons.append("Straight barter fits — no T$ needed")

    if match.get("displayName"):
        score += 2
        reasons.append("Active connected member")

    return min(100.0, score), reasons


def build_recommendation_narrative(
    candidate: dict[str, Any],
    sweeteners: list[str],
    case: dict[str, Any] | None,
) -> str:
    name = candidate.get("displayName") or "this member"
    title = candidate.get("title") or "their listing"
    parts = [
        f"I recommend opening with {name} on \"{title}\".",
        anchor_narrative(title, candidate.get("listingType")),
    ]
    if sweeteners:
        parts.append(f"If value feels stuck, lead with: {sweeteners[0]}.")
    if case:
        parts.append(f"Similar win: {case.get('winning_move', '')}")
    parts.append(f"Leave ~{LEAVE_ON_TABLE_PCT:.0f}% relationship equity — ask for a future favor.")
    return " ".join(p for p in parts if p)
