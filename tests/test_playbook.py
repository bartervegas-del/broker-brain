import pytest
from pathlib import Path

from app.config import Settings
from app.services.playbook import (
    find_similar_case,
    score_match,
    should_walk_away,
    suggest_sweeteners,
    detect_tone,
)


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        broker_brain_api_key="test",
        individual_app_api_key="test-alamo",
    )


def test_score_match_want_have_alignment():
    my_listing = {"listingType": "want", "title": "Need HVAC repair"}
    match = {"listingType": "have", "title": "Licensed HVAC service", "displayName": "Cool Air Co"}
    score, reasons = score_match(my_listing, match, balance=100)
    assert score >= 70
    assert any("have what you want" in r.lower() for r in reasons)


def test_find_similar_case_hvac():
    case = find_similar_case("urgent hvac repair summer", DATA_DIR)
    assert case is not None
    assert case["id"] == "hvac-summer-urgency"


def test_should_walk_away_on_low_counter():
    assert should_walk_away(20, 25, "resistant") is True
    assert should_walk_away(24, 25, "neutral") is False


def test_suggest_sweeteners_from_case():
    case = find_similar_case("restaurant equipment swap", DATA_DIR)
    items = suggest_sweeteners(DATA_DIR, case, count=2)
    assert len(items) >= 1


def test_detect_tone():
    assert detect_tone("I need this ASAP today") == "urgent"
    assert detect_tone("That is my final offer") == "resistant"
