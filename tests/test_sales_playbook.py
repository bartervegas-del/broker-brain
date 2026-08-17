from pathlib import Path

from app.services.sales_playbook import coach_reply, build_must_tip_offer, detect_objection


DATA = Path(__file__).resolve().parent.parent / "data"


def test_shoe_clean_objection_gets_must_tip_offer():
    result = coach_reply(
        data_dir=DATA,
        business_type="shoe cleaning",
        prior_barter_member=True,
        their_last_message=(
            "My services are such low cost unless your member has something in mind for a direct trade"
        ),
        member_need="shoe cleaning",
        join_url="https://www.bartervegas.com",
        group_name="our barter group",
        stage=None,
        days_since_first_contact=21,
    )
    assert result["stage"] == "offer"
    assert "Must-Tip-Account" in result["suggested_reply"]
    assert "100" in result["suggested_reply"]
    assert "20" in result["suggested_reply"]
    assert result["case_study_id"] == "vegas-shoe-clean-must-tip-2026"


def test_whats_required_closes():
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
    assert "bartervegas.com" in result["suggested_reply"].lower()


def test_free_offer_bridges_to_member_need():
    result = coach_reply(
        data_dir=DATA,
        business_type="shoe cleaning",
        prior_barter_member=True,
        their_last_message="Hey got some free tickets for you if you want",
        member_need="shoe cleaning",
        join_url="https://www.bartervegas.com",
        group_name="our barter group",
        stage=None,
        days_since_first_contact=21,
    )
    assert result["stage"] == "bridge"
    assert "shoe cleaning" in result["suggested_reply"].lower()


def test_must_tip_builder():
    text = build_must_tip_offer(batch_pairs=5, barter_per_batch=100, cash_tip_per_batch=20)
    assert "5 pairs" in text
    assert detect_objection("low cost direct trade") == "low_cost"
