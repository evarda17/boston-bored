"""Sample events for demos, tests and the eval set.

The events in data/sample_events.json are made up (fictional venues, realistic
Boston neighborhoods). Dates are stored as offsets from today so the demo never
goes stale.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from pathlib import Path

from ..models import Event
from .base import Source

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "sample_events.json"


class SampleSource(Source):
    name = "sample"

    def __init__(self, path: Path = DEFAULT_PATH, today: date | None = None):
        self.path = Path(path)
        self.today = today or date.today()

    def fetch(self) -> list[Event]:
        rows = json.loads(self.path.read_text())
        events = []
        for r in rows:
            day = self.today + timedelta(days=r["day_offset"])
            start = datetime.combine(day, time.fromisoformat(r["start_time"]))
            end = start + timedelta(hours=r.get("hours", 2))
            events.append(
                Event(
                    id=r["id"],
                    title=r["title"],
                    description=r.get("description", ""),
                    categories=r["categories"],
                    company=r.get("company", ["friends"]),
                    start=start,
                    end=end,
                    venue=r.get("venue", ""),
                    neighborhood=r.get("neighborhood", ""),
                    price_min=r.get("price_min", 0),
                    price_max=r.get("price_max", 0),
                    url=r.get("url", ""),
                    source=self.name,
                )
            )
        return events
