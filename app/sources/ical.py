"""iCal (.ics) feeds.

Many Boston venues, libraries, parks groups and universities publish public
calendar feeds. This source reads any list of them, so adding a venue is one
line in your .env (BORED_ICAL_FEEDS), with no scraping.
"""
from __future__ import annotations

from datetime import date, datetime, time

import httpx
from icalendar import Calendar

from ..classify import categorize, company_for, looks_free
from ..models import Event
from .base import Source


def _to_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None) if value.tzinfo is None else value.astimezone().replace(tzinfo=None)
    if isinstance(value, date):
        return datetime.combine(value, time(10, 0))
    raise ValueError(f"Unsupported date value: {value!r}")


def parse_ics(text: str, source_name: str = "ical", neighborhood: str = "") -> list[Event]:
    cal = Calendar.from_ical(text)
    events = []
    for comp in cal.walk("VEVENT"):
        title = str(comp.get("SUMMARY", "")).strip()
        if not title or "DTSTART" not in comp:
            continue
        desc = str(comp.get("DESCRIPTION", "")).strip()
        venue = str(comp.get("LOCATION", "")).strip()
        start = _to_dt(comp.decoded("DTSTART"))
        end = _to_dt(comp.decoded("DTEND")) if "DTEND" in comp else None
        events.append(
            Event(
                id=Source.make_id(source_name, title, start.isoformat(), venue),
                title=title,
                description=desc[:600],
                categories=categorize(title, desc),
                company=company_for(title, desc),
                start=start,
                end=end,
                venue=venue,
                neighborhood=neighborhood,
                price_min=0,
                price_max=0 if looks_free(title, desc) else -1,  # -1 = price unknown
                url=str(comp.get("URL", "")),
                source=source_name,
            )
        )
    return events


class ICalSource(Source):
    name = "ical"

    def __init__(self, feeds: list[tuple[str, str]], timeout: float = 15.0):
        """feeds: list of (url, neighborhood key) pairs."""
        self.feeds = feeds
        self.timeout = timeout

    def fetch(self) -> list[Event]:
        out: list[Event] = []
        with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
            for url, hood in self.feeds:
                try:
                    resp = client.get(url)
                    resp.raise_for_status()
                except httpx.HTTPError as err:
                    print(f"[ical] skipped {url}: {err}")
                    continue
                out.extend(parse_ics(resp.text, source_name="ical", neighborhood=hood))
        return out
