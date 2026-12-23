from datetime import date, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from app.classify import categorize, looks_free
from app.models import Answers
from app.recommender import passes_filters, recommend, time_windows
from app.sources import SampleSource
from app.sources.ical import parse_ics
from app.sources.ticketmaster import map_event
from app.store import Store

TODAY = date(2026, 12, 21)  # a Monday
NOW = datetime(2026, 12, 21, 12, 0)
FIX = Path(__file__).parent / "fixtures"


def sample():
    return SampleSource(today=TODAY).fetch()


def test_categorize_keywords():
    assert "dancing" in categorize("Bachata social night")
    assert "markets" in categorize("Holiday craft fair", "local makers")
    assert categorize("Something unclassifiable") == ["chill"]
    assert looks_free("Free entry") and not looks_free("Tickets $20")


def test_weekend_window_on_monday():
    (w,) = time_windows(["weekend"], NOW)
    assert w.start.weekday() == 5 and w.start.date() == date(2026, 12, 26)
    assert w.end.date() == date(2026, 12, 27)


def test_budget_free_filters_paid_events():
    a = Answers(budget=["free"], when=["week"])
    for e in sample():
        if passes_filters(e, a, NOW):
            assert e.price_min == 0


def test_area_filter():
    a = Answers(area=["seaport_southie"], when=["week"])
    kept = [e for e in sample() if passes_filters(e, a, NOW)]
    assert kept and all(e.neighborhood == "seaport_southie" for e in kept)


def test_recommend_returns_k_and_matches_mood():
    recs = recommend(sample(), Answers(mood=["dancing"], when=["week"]), k=5, now=NOW)
    assert 1 <= len(recs) <= 5
    assert "dancing" in recs[0].event.categories
    assert recs[0].why


def test_multi_select_moods_are_both_covered():
    recs = recommend(sample(), Answers(mood=["art", "food_drink"], when=["week"]), k=5, now=NOW)
    cats = {c for r in recs for c in r.event.categories}
    assert {"art", "food_drink"} <= cats


def test_ical_parsing():
    events = parse_ics((FIX / "venue.ics").read_text(), neighborhood="cambridge_somerville")
    assert len(events) == 2
    salsa = events[0]
    assert "dancing" in salsa.categories and salsa.price_max == 0
    assert "family" in events[1].company


def test_ticketmaster_mapping():
    raw = {
        "id": "abc", "name": "Jazz Quartet Live", "url": "https://tm.example/abc",
        "dates": {"start": {"localDate": "2026-12-23", "localTime": "20:00:00"}},
        "classifications": [{"segment": {"name": "Music"}, "genre": {"name": "Jazz"}}],
        "priceRanges": [{"min": 25, "max": 60}],
        "_embedded": {"venues": [{"name": "Test Club", "postalCode": "02139"}]},
    }
    e = map_event(raw)
    assert e and "live_music" in e.categories
    assert e.neighborhood == "cambridge_somerville" and e.price_min == 25


def test_store_dedupes_same_event_from_two_sources(tmp_path):
    s = Store(tmp_path / "t.db")
    events = sample()
    s.upsert(events)
    s.upsert(events)
    assert s.count() == len(events)


def test_api_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("BORED_DB", str(tmp_path / "api.db"))
    import importlib
    import app.main as main
    importlib.reload(main)
    client = TestClient(main.app)
    assert client.get("/api/health").json()["events"] > 0
    assert len(client.get("/api/quiz").json()) == 5
    r = client.post("/api/recommend", json={"answers": {"mood": ["chill"], "when": ["week"]}, "k": 3})
    assert r.status_code == 200 and len(r.json()) <= 3
    fb = client.post("/api/feedback", json={"event_id": "s01", "vote": 1, "answers": {}})
    assert fb.json()["thumbs_up"] == 1
    assert client.get("/").status_code == 200
