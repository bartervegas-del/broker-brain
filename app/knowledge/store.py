"""Expert stories — SQLite store + merge with seed JSON for broker/sales playbooks."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

StoryType = Literal["trade", "sales"]


def _db_path(data_dir: Path) -> Path:
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "knowledge.db"


def ensure_schema(data_dir: Path) -> None:
    conn = sqlite3.connect(_db_path(data_dir))
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tblExpertStory (
                iStoryId INTEGER PRIMARY KEY AUTOINCREMENT,
                sStoryType TEXT NOT NULL,
                sExpertName TEXT NOT NULL,
                sTitle TEXT NOT NULL,
                sBusinessType TEXT,
                sSituation TEXT NOT NULL,
                sObjection TEXT,
                sWinningMove TEXT NOT NULL,
                sSampleReply TEXT,
                sTags TEXT,
                sPricingNotes TEXT,
                iPriorBarterMember INTEGER,
                sSignupSteps TEXT,
                sAfterSignup TEXT,
                dCreatedUtc TEXT NOT NULL,
                bActive INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        for col, ddl in (
            ("sSignupSteps", "ALTER TABLE tblExpertStory ADD COLUMN sSignupSteps TEXT"),
            ("sAfterSignup", "ALTER TABLE tblExpertStory ADD COLUMN sAfterSignup TEXT"),
        ):
            try:
                conn.execute(f"SELECT {col} FROM tblExpertStory LIMIT 1")
            except sqlite3.OperationalError:
                conn.execute(ddl)
        conn.commit()
    finally:
        conn.close()


def _slug(text: str, max_len: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:max_len] or "story").strip("-")


def insert_story(
    data_dir: Path,
    *,
    story_type: StoryType,
    expert_name: str,
    title: str,
    business_type: str,
    situation: str,
    winning_move: str,
    objection: str = "",
    sample_reply: str = "",
    tags: str = "",
    pricing_notes: str = "",
    prior_barter_member: int | None = None,
    signup_steps: str = "",
    after_signup: str = "",
) -> int:
    ensure_schema(data_dir)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn = sqlite3.connect(_db_path(data_dir))
    try:
        cur = conn.execute(
            """
            INSERT INTO tblExpertStory (
                sStoryType, sExpertName, sTitle, sBusinessType, sSituation,
                sObjection, sWinningMove, sSampleReply, sTags, sPricingNotes,
                iPriorBarterMember, sSignupSteps, sAfterSignup, dCreatedUtc, bActive
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                story_type,
                expert_name.strip(),
                title.strip(),
                business_type.strip(),
                situation.strip(),
                objection.strip(),
                winning_move.strip(),
                sample_reply.strip(),
                tags.strip(),
                pricing_notes.strip(),
                prior_barter_member,
                signup_steps.strip(),
                after_signup.strip(),
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_stories(data_dir: Path, *, active_only: bool = True, limit: int = 200) -> list[dict[str, Any]]:
    ensure_schema(data_dir)
    conn = sqlite3.connect(_db_path(data_dir))
    conn.row_factory = sqlite3.Row
    try:
        sql = "SELECT * FROM tblExpertStory"
        if active_only:
            sql += " WHERE bActive = 1"
        sql += " ORDER BY iStoryId DESC LIMIT ?"
        rows = conn.execute(sql, (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _parse_tags(raw: str) -> list[str]:
    if not raw:
        return []
    return [t.strip().lower() for t in raw.replace(";", ",").split(",") if t.strip()]


def _row_to_trade_case(row: dict[str, Any]) -> dict[str, Any]:
    tags = _parse_tags(row.get("sTags") or "")
    if row.get("sBusinessType"):
        tags.append(row["sBusinessType"].strip().lower())
    tags.append("expert")
    sweeteners: list[str] = []
    wm = row.get("sWinningMove") or ""
    if "sweetener" in wm.lower() or "tip" in wm.lower():
        sweeteners.append(wm[:200])
    return {
        "id": f"expert-trade-{row['iStoryId']}",
        "tags": list(dict.fromkeys(tags)),
        "situation": row.get("sSituation") or "",
        "winning_move": wm,
        "objection": row.get("sObjection") or "",
        "sweeteners": sweeteners,
        "sample_reply": row.get("sSampleReply") or "",
        "expert_name": row.get("sExpertName") or "",
        "title": row.get("sTitle") or "",
        "source": "expert_db",
    }


def _row_to_sales_case(row: dict[str, Any]) -> dict[str, Any]:
    tags = _parse_tags(row.get("sTags") or "")
    if row.get("sBusinessType"):
        tags.extend([row["sBusinessType"].strip().lower(), "sales"])
    tags.append("expert")
    sample = row.get("sSampleReply") or ""
    replies: dict[str, str] = {}
    if sample:
        replies["coach"] = sample
    return {
        "id": f"expert-sales-{row['iStoryId']}",
        "tags": list(dict.fromkeys(tags)),
        "business_type": row.get("sBusinessType") or "",
        "situation": row.get("sSituation") or "",
        "objection": row.get("sObjection") or "",
        "winning_move": row.get("sWinningMove") or "",
        "sample_replies": replies,
        "do_not": [],
        "expert_name": row.get("sExpertName") or "",
        "title": row.get("sTitle") or "",
        "source": "expert_db",
        "prior_barter_member": row.get("iPriorBarterMember"),
    }


def load_json_trade_cases(data_dir: Path) -> list[dict[str, Any]]:
    path = data_dir / "case_studies.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_json_sales_cases(data_dir: Path) -> list[dict[str, Any]]:
    path = data_dir / "sales_case_studies.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_trade_cases_merged(data_dir: Path) -> list[dict[str, Any]]:
    cases = load_json_trade_cases(data_dir)
    for row in list_stories(data_dir):
        if (row.get("sStoryType") or "").lower() == "trade":
            cases.append(_row_to_trade_case(row))
    return cases


def load_sales_cases_merged(data_dir: Path) -> list[dict[str, Any]]:
    cases = load_json_sales_cases(data_dir)
    for row in list_stories(data_dir):
        if (row.get("sStoryType") or "").lower() == "sales":
            cases.append(_row_to_sales_case(row))
    return cases


def story_public_id(story_id: int, story_type: StoryType) -> str:
    return f"expert-{story_type}-{story_id}"
