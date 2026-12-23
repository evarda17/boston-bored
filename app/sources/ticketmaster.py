"""Ticketmaster Discovery API (concerts, comedy, theater, sports).

Needs a free API key from developer.ticketmaster.com in TICKETMASTER_API_KEY.
"""
from __future__ import annotations

import os
from datetime import datetime

import httpx

from ..classify import categorize, company_for
from ..models import Event
from .base import Source

API = "https://app.ticketmaster.com/discovery/v2/events.json"

# Ticketmaster "segment" / "genre" names mapped onto our categories.
GENRE_MAP = {
    "music": "live_music",
    "arts & theatre": "shows",
    "comedy": "shows",
    "theatre": "shows",
    "dance": "dancing",
    "family": "learn",
    "fine art": "art",
}

# ZIP prefixes to neighborhood keys (rough, good enough for filtering).
ZIP_TO_HOOD = {
    "02138": "cambridge_somerville", "02139": "cambridge_somerville", "02140": "cambridge_somerville",
    "02141": "cambridge_somerville", "02142": "cambridge_somerville", "02143": "cambridge_somerville",
    "02144": "cambridge_somerville", "02145": "cambridge_somerville",
    "02108": "downtown_backbay", "02109": "downtown_backbay", "02110": "downtown_backbay",
    "02111": "downtown_backbay", "02114": "downtown_backbay", "02116": "downtown_backbay",
    "02115": "downtown_backbay", "02199": "downtown_backbay", "02215": "downtown_backbay",
    "02210": "seaport_southie", "02127": "seaport_southie",
    "02130": "jp_roxbury", "02119": "jp_roxbury", "02120": "jp_roxbury",
    "02134": "allston_brighton", "02135": "allston_brighton",
}


def map_event(raw: dict) -> Event | None:
    name = raw.get("name", "").strip()
    dates = raw.get("dates", {}).get("start", {})
    when = dates.get("dateTime") or (dates.get("localDate", "") + "T" + dates.get("localTime", "19:00:00"))
    try:
        start = datetime.fromisoformat(when.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None
    hints = []
    for c in raw.get("classifications", []):
        for key in ("segment", "genre", "subGenre"):
            n = (c.get(key) or {}).get("name", "")
            if n:
                hints.append(n)
    cats = {GENRE_MAP[h.lower()] for h in hints if h.lower() in GENRE_MAP}
    cats |= set(categorize(name, "", hints)) - {"chill"}
    venues = raw.get("_embedded", {}).get("venues", [{}])
    venue = venues[0] if venues else {}
    prices = raw.get("priceRanges") or [{}]
    return Event(
        id=Source.make_id("ticketmaster", raw.get("id", name)),
        title=name,
        description=raw.get("info", "") or raw.get("pleaseNote", "") or "",
        categories=sorted(cats) or ["shows"],
        company=company_for(name, " ".join(hints)),
        start=start,
        venue=venue.get("name", ""),
        neighborhood=ZIP_TO_HOOD.get(venue.get("postalCode", ""), ""),
        price_min=float(prices[0].get("min", -1) or -1),
        price_max=float(prices[0].get("max", -1) or -1),
        url=raw.get("url", ""),
        source="ticketmaster",
    )


class TicketmasterSource(Source):
    name = "ticketmaster"

    def __init__(self, api_key: str | None = None, city: str = "Boston", size: int = 100):
        self.api_key = api_key or os.getenv("TICKETMASTER_API_KEY", "")
        self.city = city
        self.size = size

    def fetch(self) -> list[Event]:
        if not self.api_key:
            print("[ticketmaster] no TICKETMASTER_API_KEY set; skipping")
            return []
        params = {"apikey": self.api_key, "city": self.city, "stateCode": "MA", "size": self.size, "sort": "date,asc"}
        resp = httpx.get(API, params=params, timeout=20)
        resp.raise_for_status()
        raw = resp.json().get("_embedded", {}).get("events", [])
        return [e for e in (map_event(r) for r in raw) if e]
