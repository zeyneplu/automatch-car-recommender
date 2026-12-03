"""Tests for backend.automatch_engine.explain: why a car scored the way it did."""
import pytest

from backend.automatch_engine import explain

PLAIN = {
    "Model": "2026 Test Car", "Trim": "Base", "Price": 40000, "Type": "Sedan",
    "MPG": 30, "HP": 200, "Seats": 5, "Screen": 7.0, "AppleCP": "Wired",
    "Sound": "Standard", "Material": "Cloth", "BlindSpot": "No",
    "HeatedSeats": "No", "Sunroof": "No", "AWD": "No",
    "ParkingSensors": "No", "RemoteStart": "No",
}


def car(**overrides):
    return {**PLAIN, **overrides}


def prefs(priorities=(), budget=40000):
    return {"budget": budget, "min_seats": 5, "priorities": list(priorities)}


def test_price_at_budget_gives_on_budget_reason():
    assert explain(car(), prefs()) == ["Right at your budget"]


def test_savings_are_stated_in_dollars():
    assert explain(car(Price=37750), prefs()) == ["$2,250 under budget"]


def test_overspend_is_stated_in_dollars():
    assert explain(car(Price=41500), prefs()) == ["$1,500 over budget (within the 10% allowance)"]


@pytest.mark.parametrize(
    "priority, features, reasons",
    [
        ("safety", {"BlindSpot": "Yes", "ParkingSensors": "Yes"}, ["Blind-spot monitoring", "Parking sensors"]),
        ("winter", {"HeatedSeats": "Yes", "AWD": "Yes", "RemoteStart": "Yes"}, ["Heated seats", "All-wheel drive", "Remote start"]),
        ("tech", {"Screen": 12.3, "AppleCP": "Wireless"}, ['12.3" touchscreen', "Wireless Apple CarPlay"]),
        ("music", {"Sound": "Bose", "Material": "Leather"}, ["Bose premium audio", "Leather seats"]),
        ("speed", {"HP": 285}, ["285 hp"]),
    ],
)
def test_each_priority_lists_the_features_that_earned_points(priority, features, reasons):
    assert explain(car(**features), prefs([priority]))[1:] == reasons


def test_features_below_the_scoring_threshold_are_not_listed():
    lean = car(Screen=8.0, HP=250, AppleCP="Wired")
    assert explain(lean, prefs(["tech", "speed"])) == ["Right at your budget"]


def test_features_of_unselected_priorities_are_not_listed():
    loaded = car(BlindSpot="Yes", AWD="Yes", Sound="Bose", HP=300, Screen=12.3)
    assert explain(loaded, prefs(["music"])) == ["Right at your budget", "Bose premium audio"]


def test_priorities_ignore_case():
    assert explain(car(BlindSpot="Yes"), prefs(["Safety"])) == ["Right at your budget", "Blind-spot monitoring"]
