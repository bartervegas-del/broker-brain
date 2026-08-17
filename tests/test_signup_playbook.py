from pathlib import Path

from app.services.signup_playbook import (
    build_signup_reply,
    detect_signup_signal,
    signup_guide_payload,
    signup_step_lines,
)
from app.services.sales_playbook import coach_reply


DATA = Path(__file__).resolve().parent.parent / "data"


def test_signup_guide_loads():
    guide = signup_guide_payload(DATA)
    assert guide["join_url"]
    assert len(guide["steps"]) >= 4
    assert "waived" in guide["sample_replies"]["send_link"].lower()


def test_detect_signup_signals():
    assert detect_signup_signal("how do I join?") == "asked_join"
    assert detect_signup_signal("I filled the form") == "submitted"
    assert detect_signup_signal("what's required of me") == "whats_required"


def test_close_includes_signup_steps():
    result = coach_reply(
        data_dir=DATA,
        business_type="shoe cleaning",
        prior_barter_member=True,
        their_last_message="and whats required of me?",
        member_need="shoe cleaning",
        join_url="https://www.bartervegas.com",
        group_name="our barter group",
        stage=None,
        days_since_first_contact=21,
    )
    assert result["stage"] == "close"
    assert len(result["signup_steps"]) >= 3
    assert any("waived" in n.lower() for n in result["coaching_notes"])


def test_submitted_goes_to_signup_stage():
    result = coach_reply(
        data_dir=DATA,
        business_type="restaurant",
        prior_barter_member=False,
        their_last_message="Ok I submitted the application",
        member_need=None,
        join_url="https://www.bartervegas.com",
        group_name="our barter group",
        stage=None,
        days_since_first_contact=3,
    )
    assert result["stage"] == "signup"
    assert "application" in result["suggested_reply"].lower()


def test_build_signup_reply_prior_member():
    reply, notes = build_signup_reply(
        data_dir=DATA,
        join_url="https://www.bartervegas.com",
        signal="asked_join",
        prior_barter_member=True,
    )
    assert "bartervegas.com" in reply.lower()
    assert notes
