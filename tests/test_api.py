"""Tests for the FastAPI backend (backend/main.py)."""
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import main

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"


@pytest.fixture
def client():
    return TestClient(main.app)


def models(response):
    return [car["Model"] for car in response.json()]


# --- importing -------------------------------------------------------------------

def test_app_imports_when_run_from_backend_folder():
    # `cd backend && uvicorn main:app` must keep working
    result = subprocess.run(
        [sys.executable, "-c", "import main; print(type(main.app).__name__)"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert result.stdout.strip() == "FastAPI", result.stderr


# --- GET /inventory --------------------------------------------------------------

def test_inventory_returns_every_car(client):
    response = client.get("/inventory")
    assert response.status_code == 200
    assert len(response.json()) == 32


def test_inventory_is_cleaned(client):
    cars = {car["Model"]: car for car in client.get("/inventory").json()}
    # the raw file has "2025 Accord SE " and AWD "No " for the Odyssey Sport-L
    assert "2025 Accord SE" in cars
    assert cars["2026 Odyssey Sport-L"]["AWD"] == "No"


def test_inventory_includes_image_path_and_model_name(client):
    first = client.get("/inventory").json()[0]
    assert first["img"] == "/cars/accord.png"
    assert first["Model_Name"] == "Accord"
    assert first["Year"] == 2025


def test_inventory_reports_missing_data_file(client, monkeypatch, tmp_path):
    monkeypatch.setattr(main.engine, "DATA_FILE", tmp_path / "absent.xlsx")
    response = client.get("/inventory")
    assert response.status_code == 500
    assert "inventory" in response.json()["detail"].lower()


# --- POST /match -----------------------------------------------------------------

def test_match_returns_top_three_best_first(client):
    response = client.post("/match", json={"budget": 40000, "min_seats": 5, "priorities": ["safety", "tech"]})
    assert response.status_code == 200
    assert models(response) == ["2026 HR-V EX-L", "2025 Accord Hybrid Sport-L", "2025 Accord Hybrid EX-L"]
    assert response.json()[0]["Match_Score"] == 95


def test_match_uses_cleaned_data(client):
    # Odyssey Sport-L's "No " AWD used to dodge the winter penalty and rank #2
    response = client.post("/match", json={"budget": 50000, "min_seats": 7, "priorities": ["winter"]})
    assert models(response) == ["2025 Pilot TrailSport", "2025 Pilot Sport", "2026 Odyssey EX-L"]


def test_match_priorities_ignore_case(client):
    lower = client.post("/match", json={"budget": 40000, "min_seats": 5, "priorities": ["safety", "tech"]})
    mixed = client.post("/match", json={"budget": 40000, "min_seats": 5, "priorities": ["Safety", "TECH"]})
    assert models(mixed) == models(lower)


def test_match_with_no_qualifying_car_returns_empty_list(client):
    response = client.post("/match", json={"budget": 20000, "min_seats": 7, "priorities": []})
    assert response.status_code == 200
    assert response.json() == []


def test_match_rejects_missing_budget(client):
    response = client.post("/match", json={"min_seats": 5, "priorities": []})
    assert response.status_code == 422


def test_match_reports_missing_data_file(client, monkeypatch, tmp_path):
    monkeypatch.setattr(main.engine, "DATA_FILE", tmp_path / "absent.xlsx")
    response = client.post("/match", json={"budget": 40000, "min_seats": 5, "priorities": []})
    assert response.status_code == 500


def test_match_returns_rounded_scores_and_reasons(client):
    response = client.post("/match", json={"budget": 50000, "min_seats": 7, "priorities": ["winter"]})
    third = response.json()[2]
    assert third["Model"] == "2026 Odyssey EX-L"
    assert third["Match_Score"] == 19.4          # was 19.409999999999997
    assert third["Reasons"] == ["$7,205 under budget", "Heated seats", "Remote start"]
