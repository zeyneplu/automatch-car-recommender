"""Tests for backend.automatch_engine.load_and_clean_data."""
import pytest

from backend.automatch_engine import load_and_clean_data


@pytest.fixture
def run_from_elsewhere(tmp_path, monkeypatch):
    """Run with a working directory that holds no data file."""
    monkeypatch.chdir(tmp_path)


def test_loads_inventory_regardless_of_working_directory(run_from_elsewhere):
    df = load_and_clean_data()
    assert df is not None
    assert len(df) == 32


def test_adds_year_and_model_name_columns(run_from_elsewhere):
    df = load_and_clean_data()
    first = df.iloc[0]
    assert first["Model"].startswith("2025 Accord")
    assert first["Year"] == 2025
    assert first["Model_Name"] == "Accord"


def test_reports_how_many_cars_were_loaded(run_from_elsewhere, capsys):
    load_and_clean_data()
    assert "Loaded 32 cars" in capsys.readouterr().out
