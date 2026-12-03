"""Data cleaning on load: whitespace normalisation and required-column checks."""
import pandas as pd
import pytest

from backend.automatch_engine import REQUIRED_COLUMNS, calculate_score, load_and_clean_data


@pytest.fixture(scope="module")
def cars():
    return load_and_clean_data()


def odyssey_sport_l(cars):
    return cars[cars["Model"] == "2026 Odyssey Sport-L"].iloc[0]


def test_text_cells_have_no_surrounding_whitespace(cars):
    text = cars.select_dtypes(include=["object", "string"])
    padded = [(col, val) for col in text for val in text[col] if val != val.strip()]
    assert padded == []


def test_odyssey_sport_l_awd_value_is_clean(cars):
    # the spreadsheet stores this cell as "No " with a trailing space
    assert odyssey_sport_l(cars)["AWD"] == "No"


def test_odyssey_sport_l_gets_the_no_awd_winter_penalty(cars):
    winter = {"budget": 50000, "min_seats": 5, "priorities": ["winter"]}
    # $6,300 under budget -> +12.6; heated seats +15; remote start +10; no AWD -20
    assert calculate_score(odyssey_sport_l(cars), winter) == pytest.approx(17.6)


def test_missing_required_column_is_reported_by_name(tmp_path, capsys, cars):
    broken = tmp_path / "broken.xlsx"
    cars[[c for c in REQUIRED_COLUMNS if c != "AWD"]].to_excel(broken, index=False)

    assert load_and_clean_data(broken) is None
    assert "missing required columns: AWD" in capsys.readouterr().out
