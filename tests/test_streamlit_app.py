"""Headless tests for the Streamlit app (app.py) with no network access."""
import re
import socket
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

from backend import automatch_engine as engine

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def download_calls(monkeypatch):
    """Block the network: every HTTP download fails, and so does any raw socket connect."""
    calls = []

    def offline_get(url, *args, **kwargs):
        calls.append(kwargs)
        raise requests.ConnectionError(f"offline: {url}")

    def no_connect(self, address):
        raise OSError(f"network disabled in tests: {address}")

    monkeypatch.setattr(requests, "get", offline_get)
    monkeypatch.setattr(socket.socket, "connect", no_connect)
    return calls


def start(download_calls):
    return AppTest.from_file(APP, default_timeout=30).run()


def card_titles(at):
    """(model name, trim) of each result card in the gallery."""
    pattern = re.compile(r'<h3 style="margin:0;">(.*?)</h3>\s*<p[^>]*>(.*?)</p>', re.S)
    return [pattern.search(m.value).groups() for m in at.markdown if "RANK #" in m.value]


def test_landing_page_renders_offline(download_calls):
    at = start(download_calls)
    assert not at.exception
    assert any("CURRENT MARKET LEADERS" in m.value for m in at.markdown)


def test_animation_downloads_have_a_short_timeout(download_calls):
    start(download_calls)
    assert download_calls, "expected the app to try the animation downloads"
    assert all(0 < call.get("timeout", 0) <= 10 for call in download_calls)


def test_full_flow_offline_shows_three_recommendations(download_calls):
    at = start(download_calls)
    at.button[0].click().run()          # Start Configuration
    assert not at.exception
    at.button[-1].click().run()         # Generate Results (defaults: $40k, 5 seats, safety)
    assert not at.exception
    assert len(card_titles(at)) == 3


def test_gallery_ranks_with_shared_recommend(download_calls):
    # $40k, 5 seats, no priorities: Accord LX scores 20; Civic Sport, Civic LX, HR-V Sport
    # and HR-V LX all tie at 20 too, so the inventory order decides (stable sort)
    at = start(download_calls)
    at.button[0].click().run()
    at.multiselect[0].set_value([]).run()
    at.button[-1].click().run()
    assert card_titles(at) == [("Accord", "LX"), ("Civic", "Sport"), ("Civic", "LX")]


def test_missing_data_file_shows_error_instead_of_crashing(download_calls, monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "DATA_FILE", tmp_path / "absent.xlsx")
    at = start(download_calls)
    assert not at.exception
    assert any("inventory" in e.value.lower() for e in at.error)

    at.button[0].click().run()
    assert not at.exception
    assert any("inventory" in e.value.lower() for e in at.error)


def result_cards(at):
    return [m.value for m in at.markdown if "RANK #" in m.value]


def test_gallery_shows_points_not_percent(download_calls):
    at = start(download_calls)
    at.button[0].click().run()
    at.button[-1].click().run()          # defaults: $40k, 5 seats, safety
    cards = result_cards(at)
    assert not any("%" in card for card in cards)
    assert "65 pts" in cards[0]          # HR-V EX-L: $10,350 under (+20), blind spot (+30), sensors (+15)


def test_gallery_reasons_are_inside_each_card(download_calls):
    at = start(download_calls)
    at.button[0].click().run()
    at.button[-1].click().run()
    first = result_cards(at)[0]
    assert "Blind-spot monitoring" in first
    assert "Parking sensors" in first
    assert first.rstrip().endswith("</div>")


def test_app_does_not_claim_ai_or_live_inventory(download_calls):
    at = start(download_calls)
    landing = " ".join(m.value for m in at.markdown)
    at.button[0].click().run()
    at.button[-1].click().run()
    gallery = " ".join(m.value for m in at.markdown)
    for text in (landing, gallery):
        for claim in ("AI-driven", "30+", "specific VIN", "live inventory"):
            assert claim not in text
