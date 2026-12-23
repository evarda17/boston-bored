from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from scripts.dance_schedule import dance_events


def test_schedule_dates():
    tz = ZoneInfo("America/New_York")
    now = datetime(2026, 12, 23, 12, tzinfo=tz)
    ev = dance_events(now, now + timedelta(days=21))
    days = {(e["id"][1:-4], e["start"][:10]) for e in ev}
    assert ("havana-thu", "2026-12-24") not in days      # Christmas week closure
    assert ("havana-sat", "2026-12-26") in days
    assert ("tambo-monthly", "2027-01-08") in days       # 2nd Friday
    assert not any(e["start"][:10] < "2027-01-11" for e in ev if e["id"].startswith("dryt"))
    assert all("dancing" in e["categories"] for e in ev)
