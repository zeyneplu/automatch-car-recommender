"""Characterization tests for backend.automatch_engine.calculate_score.

These pin down what the scoring function does today, so later bug fixes and
refactors can be made safely. They do not assert that the weights are "right".
"""
from pathlib import Path

import pandas as pd
import pytest

from backend.automatch_engine import calculate_score

DATA_FILE = Path(__file__).resolve().parent.parent / "backend" / "honda_data.xlsx"
DISQUALIFIED = -500


def make_car(**overrides):
    """A plain car with no scoring features; priced exactly at the default budget."""
    car = {
        "Model": "2026 Test Car", "Trim": "Base", "Price": 40000, "Type": "Sedan",
        "MPG": 30, "HP": 200, "Seats": 5, "Screen": 7.0, "AppleCP": "Wired",
        "Sound": "Standard", "Material": "Cloth", "BlindSpot": "No",
        "HeatedSeats": "No", "Sunroof": "No", "AWD": "No",
        "ParkingSensors": "No", "RemoteStart": "No",
    }
    car.update(overrides)
    return car


def prefs(budget=40000, min_seats=5, priorities=()):
    return {"budget": budget, "min_seats": min_seats, "priorities": list(priorities)}


# --- hard constraints -------------------------------------------------------

def test_too_few_seats_is_disqualified():
    assert calculate_score(make_car(Seats=5), prefs(min_seats=7)) == DISQUALIFIED


def test_more_than_ten_percent_over_budget_is_disqualified():
    assert calculate_score(make_car(Price=44001), prefs()) == DISQUALIFIED


def test_exactly_ten_percent_over_budget_is_penalised_not_disqualified():
    # $4000 over -> 8 steps of $500 -> -40
    assert calculate_score(make_car(Price=44000), prefs()) == pytest.approx(-40)


# --- budget scoring ---------------------------------------------------------

def test_price_equal_to_budget_scores_zero():
    assert calculate_score(make_car(), prefs()) == 0


def test_savings_earn_two_points_per_thousand():
    assert calculate_score(make_car(Price=35000), prefs()) == pytest.approx(10)


def test_savings_reward_is_capped_at_twenty():
    assert calculate_score(make_car(Price=20000), prefs()) == 20


def test_slightly_over_budget_loses_five_points_per_500():
    assert calculate_score(make_car(Price=40500), prefs()) == pytest.approx(-5)


# --- priority weights -------------------------------------------------------

@pytest.mark.parametrize(
    "priority, features, expected",
    [
        ("safety", {"BlindSpot": "Yes", "ParkingSensors": "Yes"}, 45),
        ("safety", {"BlindSpot": "Yes"}, 30),
        ("safety", {}, -40),  # no blind-spot monitoring is penalised
        ("winter", {"HeatedSeats": "Yes", "AWD": "Yes", "RemoteStart": "Yes"}, 50),
        ("winter", {}, -20),  # no AWD is penalised
        ("tech", {"Screen": 9.0, "AppleCP": "Wireless"}, 30),
        ("tech", {"Screen": 8.0}, 0),
        ("music", {"Sound": "Bose", "Material": "Leather"}, 35),
        ("music", {}, 0),
        ("speed", {"HP": 251}, 20),
        ("speed", {"HP": 250}, 0),
        ("speed", {"HP": 189}, -20),
    ],
)
def test_priority_weights(priority, features, expected):
    assert calculate_score(make_car(**features), prefs(priorities=[priority])) == expected


def test_features_are_ignored_when_priority_not_selected():
    loaded = make_car(BlindSpot="Yes", AWD="Yes", Sound="Bose", HP=300, Screen=12.3)
    assert calculate_score(loaded, prefs()) == 0


def test_priorities_add_up():
    car = make_car(BlindSpot="Yes", ParkingSensors="Yes", Screen=9.0, AppleCP="Wireless")
    assert calculate_score(car, prefs(priorities=["safety", "tech"])) == 75


def test_unknown_priority_is_ignored():
    assert calculate_score(make_car(), prefs(priorities=["towing"])) == 0


# --- against the real inventory file ----------------------------------------

@pytest.fixture(scope="module")
def inventory():
    return pd.read_excel(DATA_FILE).fillna("No")


def test_inventory_has_the_columns_scoring_needs(inventory):
    needed = {"Price", "Seats", "HP", "Screen", "AppleCP", "Sound", "Material",
              "BlindSpot", "HeatedSeats", "AWD", "ParkingSensors", "RemoteStart"}
    assert needed <= set(inventory.columns)
    assert len(inventory) == 32


def test_top_three_for_safety_and_tech_on_real_inventory(inventory):
    user = prefs(budget=40000, priorities=["safety", "tech"])
    scored = inventory.assign(
        Match_Score=inventory.apply(lambda row: calculate_score(row, user), axis=1)
    )
    top = scored[scored["Match_Score"] > -100].sort_values("Match_Score", ascending=False).head(3)
    assert [m.strip() for m in top["Model"]] == [
        "2026 HR-V EX-L", "2025 Accord Hybrid Sport-L", "2025 Accord Hybrid EX-L",
    ]
    assert top["Match_Score"].iloc[0] == pytest.approx(95.0)


def test_seven_seat_request_only_returns_seven_plus_seaters(inventory):
    user = prefs(budget=50000, min_seats=7)
    scores = inventory.apply(lambda row: calculate_score(row, user), axis=1)
    assert (inventory.loc[scores > -100, "Seats"] >= 7).all()
    assert (scores > -100).sum() > 0
