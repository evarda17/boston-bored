"""Turn data/boston_dance_schedule.json (regular dance nights, entered by hand from each
organizer's own site) into dated events for the app."""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from pathlib import Path

from scripts.event_tags import classify

SCHEDULE = Path(__file__).resolve().parents[1] / "data" / "boston_dance_schedule.json"


def _dates(s: dict, first: date, last: date):
    start = max(first, date.fromisoformat(s["from"])) if s.get("from") else first
    d = start
    while d <= last:
        wd = d.weekday()
        if "dates" in s:
            ok = d.isoformat() in s["dates"]
        elif "every_n_weeks" in s:
            anchor = date.fromisoformat(s["from"])
            ok = wd == s["weekday"] and (d - anchor).days % (7 * s["every_n_weeks"]) == 0
        elif "nth_weekday" in s:
            want_wd, n = s["nth_weekday"]
            ok = wd == want_wd and (d.day - 1) // 7 + 1 == n
        else:
            ok = wd in s.get("weekdays", [s.get("weekday")])
        if ok and "season" in s:
            ok = s["season"][0] <= d.strftime("%m-%d") <= s["season"][1]
        if ok and d.isoformat() not in s.get("skip", []):
            yield d
        d += timedelta(days=1)


def dance_events(now: datetime, horizon: datetime) -> list[dict]:
    tz = now.tzinfo
    out = []
    for s in json.loads(SCHEDULE.read_text())["series"]:
        hh, mm = map(int, s["start"].split(":"))
        for d in _dates(s, now.date(), horizon.date()):
            start = datetime.combine(d, time(hh, mm), tzinfo=tz)
            if start < now - timedelta(hours=1):
                continue
            is_class = s.get("kind") == "class"
            # a dance night is dancing; live music only if the organizer's description says so
            tags = ["dancing"] + (["learn"] if is_class else [])
            if "live_music" in classify(s["description"]) and not is_class:
                tags.append("live_music")
            out.append({
                "id": f"d{s['id']}{d.strftime('%m%d')}",
                "title": {"en": s["title"]},
                "description": {"en": s["description"] + " Times can change: check the organizer's page before you go."},
                "categories": tags,
                "company": ["solo", "friends", "date"],
                "start": start.isoformat(), "hours": s["hours"], "venue": s["venue"], "area": s["area"],
                "price_min": s["price"][0], "price_max": s["price"][1], "url": s["url"],
                "type": "dance class" if is_class else "dance social",
            })
    return out
