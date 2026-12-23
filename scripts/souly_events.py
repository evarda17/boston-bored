"""Souly Music Hall (76 Teryan St) events, read from its organizer page on esora.app.

Souly isn't listed on Tomsarkgh. esora's robots.txt allows crawling; we read slowly
and link every event back to its esora page for tickets/reservations.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

ESORA = "https://esora.app"
ORGANIZER = f"{ESORA}/en/organizers/souly-music-hall"
VENUE = "Souly Music Hall"


def _jsonld(soup: BeautifulSoup) -> list[dict]:
    out: list[dict] = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            d = stack.pop()
            if isinstance(d, list):
                stack.extend(d)
            elif isinstance(d, dict):
                stack.extend(d.get("@graph", []) or [])
                stack.extend(d.get("subEvent", []) or [])
                if d.get("startDate") and d.get("name"):
                    out.append(d)
    return out


def _price(offers) -> tuple[int, int]:
    offers = offers[0] if isinstance(offers, list) and offers else offers
    if not isinstance(offers, dict):
        return -1, -1
    lo = offers.get("lowPrice", offers.get("price"))
    hi = offers.get("highPrice", lo)
    try:
        return int(float(lo)), int(float(hi))
    except (TypeError, ValueError):
        return -1, -1


def event_links(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for a in soup.select('a[href*="/events/"]'):
        href = a["href"].split("?")[0]
        if re.search(r"/events/[\w-]+-[0-9a-f]{8}$", href) or re.search(r"/events/[0-9a-f-]{36}$", href):
            url = href if href.startswith("http") else ESORA + href
            if url not in links:
                links.append(url)
    return links


def parse_event_page(html: str, url: str, moods_for, area_for) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    found = []
    seen = set()
    for d in _jsonld(soup):
        try:
            start = datetime.fromisoformat(d["startDate"].replace("Z", "+00:00"))
        except ValueError:
            continue
        if start.tzinfo is None:
            continue
        loc = d.get("location") or {}
        if isinstance(loc, list):
            loc = loc[0] if loc else {}
        venue = loc.get("name", "") if isinstance(loc, dict) else str(loc)
        if "souly" not in venue.lower() and "soul" not in venue.lower():
            continue
        title = re.sub(r"\s+", " ", d["name"]).strip()
        key = (title, start.isoformat())
        if key in seen:
            continue
        seen.add(key)
        desc = re.sub(r"\s+", " ", d.get("description", "") or "").strip()
        if len(desc) > 220:
            desc = desc[:217].rsplit(" ", 1)[0] + "…"
        pmin, pmax = _price(d.get("offers"))
        found.append({
            "id": "s" + re.sub(r"\W", "", url.rsplit("-", 1)[-1])[:12] + start.strftime("%m%d%H%M"),
            "title": {"en": title}, "description": {"en": desc},
            "categories": moods_for("concert", f"{title} {desc} live music dinner"),
            "company": ["friends", "date"],
            "start": start.isoformat(), "hours": 3,
            "venue": VENUE, "area": area_for("76 Teryan St"),
            "price_min": pmin, "price_max": pmax, "url": url, "type": "concert",
        })
    return found


def fetch(client: httpx.Client, get, moods_for, area_for) -> list[dict]:
    events: list[dict] = []
    for url in event_links(get(client, ORGANIZER)):
        try:
            events += parse_event_page(get(client, url), url, moods_for, area_for)
        except httpx.HTTPError as err:
            print(f"skip {url}: {err}")
    return events
