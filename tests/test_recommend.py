"""Tests for backend.automatch_engine.recommend (score -> filter -> sort -> top N)."""
import pandas as pd
import pytest

from backend import automatch_engine as engine
from backend.automatch_engine import recommend

PLAIN = {
    "Model": "", "Trim": "Base", "Price": 40000, "Type": "Sedan", "MPG": 30,
    "HP": 200, "Seats": 5, "Screen": 7.0, "AppleCP": "Wired", "Sound": "Standard",
    "Material": "Cloth", "BlindSpot": "No", "HeatedSeats": "No", "Sunroof": "No",
    "AWD": "No", "ParkingSensors": "No", "RemoteStart": "No",
}


def cars(*rows):
    return pd.DataFrame([{**PLAIN, **row} for row in rows])


def prefs(priorities=(), budget=40000, min_seats=5):
    return {"budget": budget, "min_seats": min_seats, "priorities": list(priorities)}


# Scores at a $40,000 budget with no priorities (2 pts per $1,000 saved, capped at 20):
#   A $40,000 -> 0, B $35,000 -> 10, C $30,000 -> 20, D $38,000 -> 4
LOT = cars(
    {"Model": "A", "Price": 40000},
    {"Model": "B", "Price": 35000},
    {"Model": "C", "Price": 30000},
    {"Model": "D", "Price": 38000},
)


def test_returns_best_scores_first():
    assert list(recommend(LOT, prefs(), top_n=4)["Model"]) == ["C", "B", "D", "A"]


def test_returns_at_most_top_n_cars():
    assert list(recommend(LOT, prefs(), top_n=2)["Model"]) == ["C", "B"]


def test_default_is_top_three():
    assert len(recommend(LOT, prefs())) == 3


def test_includes_match_score_column():
    assert list(recommend(LOT, prefs(), top_n=2)["Match_Score"]) == [20, 10]


def test_cars_over_budget_limit_are_left_out():
    lot = cars({"Model": "ok", "Price": 40000}, {"Model": "too expensive", "Price": 44001})
    assert list(recommend(lot, prefs(), top_n=5)["Model"]) == ["ok"]


def test_cars_with_too_few_seats_are_left_out():
    lot = cars({"Model": "seven", "Seats": 7}, {"Model": "five", "Seats": 5, "Price": 30000})
    assert list(recommend(lot, prefs(min_seats=7), top_n=5)["Model"]) == ["seven"]


def test_no_qualifying_car_gives_empty_result():
    result = recommend(LOT, prefs(min_seats=7))
    assert result.empty
    assert "Match_Score" in result.columns


@pytest.mark.parametrize("given", [["Safety"], ["SAFETY"], [" safety "]])
def test_priorities_ignore_case_and_surrounding_spaces(given):
    lot = cars({"Model": "plain"}, {"Model": "safe", "BlindSpot": "Yes"})
    # safety: plain has no blind-spot monitoring (-40); safe has it (+30)
    assert list(recommend(lot, prefs(given), top_n=2)["Match_Score"]) == [30, -40]


def test_does_not_modify_the_inventory_passed_in():
    before = LOT.copy()
    recommend(LOT, prefs(["safety"]))
    pd.testing.assert_frame_equal(LOT, before)


def test_ties_keep_inventory_order():
    # interleave two score groups: even letters $40,000 (0 pts), odd letters $35,000 (10 pts)
    names = "ABCDEFGHIJKL"
    lot = cars(*({"Model": n, "Price": 35000 if i % 2 else 40000} for i, n in enumerate(names)))
    assert list(recommend(lot, prefs(), top_n=12)["Model"]) == list("BDFHJLACEGIK")


# --- the CLI ------------------------------------------------------------------

def test_cli_prints_top_three_for_typed_answers(monkeypatch, capsys):
    answers = iter(["40000", "n", "Safety, TECH"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    monkeypatch.setattr(engine.time, "sleep", lambda seconds: None)

    engine.run_engine()

    out = capsys.readouterr().out
    assert " #1: 2026 Honda HR-V EX-L" in out
    assert " #2: 2025 Honda Accord Hybrid Sport-L" in out
    assert " #3: 2025 Honda Accord Hybrid EX-L" in out
    assert "Score: 95" in out


# --- presentation fields --------------------------------------------------------

def test_scores_are_rounded_to_one_decimal():
    # $9,705 under a $40,000 budget -> 19.41 points
    lot = cars({"Model": "A", "Price": 30295})
    assert list(recommend(lot, prefs())["Match_Score"]) == [19.4]


def test_each_recommendation_carries_its_reasons():
    lot = cars({"Model": "A", "Price": 38000, "BlindSpot": "Yes"})
    assert list(recommend(lot, prefs(["safety"]))["Reasons"]) == [["$2,000 under budget", "Blind-spot monitoring"]]
