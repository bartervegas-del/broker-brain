from pathlib import Path

from app.knowledge.store import insert_story, list_stories, load_sales_cases_merged, load_trade_cases_merged


def test_expert_story_appears_in_merged_cases(tmp_path: Path):
    insert_story(
        tmp_path,
        story_type="sales",
        expert_name="Test Expert",
        title="Test HVAC recruit",
        business_type="hvac",
        situation="Prospect was reluctant then came back.",
        winning_move="Offered Must-Tip batch structure.",
        objection="Too busy",
        sample_reply="Thank you — a member needs HVAC.",
        tags="hvac, vegas, recruit",
        prior_barter_member=1,
    )
    sales = load_sales_cases_merged(tmp_path)
    assert any(c.get("expert_name") == "Test Expert" for c in sales)
    assert len(list_stories(tmp_path)) == 1


def test_trade_story_merged(tmp_path: Path):
    insert_story(
        tmp_path,
        story_type="trade",
        expert_name="Broker A",
        title="Guitar for tickets",
        business_type="entertainment",
        situation="Swapped guitars for show tickets.",
        winning_move="Anchored on scarcity of tickets.",
        tags="guitars, tickets",
    )
    trade = load_trade_cases_merged(tmp_path)
    assert any("guitars" in c.get("tags", []) for c in trade)
