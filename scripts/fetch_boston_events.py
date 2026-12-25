"""Refresh docs/data/boston.json with real upcoming events from official public feeds.

Sources (both published for reuse):
- MIT Events calendar public API (calendar.mit.edu/api/2), robots.txt Crawl-Delay 1.
  Only events whose audience includes "Public" are kept.
- City of Boston events RSS (boston.gov/rss/events). Virtual events are dropped.

Run: python -m scripts.fetch_boston_events
"""
from __future__ import annotations

import html
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from scripts.dance_schedule import dance_events
from scripts.event_tags import classify

OUT = Path(__file__).resolve().parents[1] / "docs" / "data" / "boston.json"
TZ = ZoneInfo("America/New_York")
HEADERS = {"User-Agent": "BostonBored/0.1 (small personal portfolio; github.com/evarda17/boston-bored)"}
MIT_API = "https://calendar.mit.edu/api/2/events"
BOSTON_RSS = "https://www.boston.gov/rss/events"

TYPE_MOODS = {
    "Performing Arts": ["live_music", "shows"], "Exhibits": ["art"], "Athletics/Recreation": ["outdoors"],
    "Workshops/Fairs": ["learn"], "Conferences/Seminars/Lectures": ["learn"], "Community Event": ["chill"],
    "IAP (Independent Activities Period)": ["learn"],
}
SKIP_TYPES = {"Institute Holidays", "Career Development", "Meetings/Gatherings"}
KEYWORDS = {
    "dancing": ["dance", "salsa", "bachata", "swing", "ballroom", "contra", "disco", "dj "],
    "live_music": ["concert", "jazz", "orchestra", "choir", "band", "recital", "music"],
    "shows": ["film", "screening", "theater", "theatre", "comedy", "improv", "play "],
    "art": ["exhibit", "gallery", "museum", "art "],
    "outdoors": ["park", "common", "garden", "walk", "skating", "outdoor", "tree lighting", "hike"],
    "lights": ["lights", "lighting", "holiday", "winter", "new year", "fireworks"],
    "food_drink": ["food", "tasting", "market", "dinner", "brunch", "coffee", "beer", "wine"],
    "learn": ["workshop", "lecture", "talk", "class", "tour", "seminar"],
    "chill": ["meditation", "yoga", "reading", "book", "library"],
}
FAMILY = ["family", "families", "kids", "children", "all ages", "story time", "storytime"]
BORING = ["enrollment", "assistance", "de-escalation", "training", "webinar", "orientation", "application",
          "office hours", "by phone", "consultation", "immigration", "tax prep", "abutters", "meeting", "hearing", "info session", "clinic", "support group",
          "public comment", "workshop for businesses", "certification", "zoning", "council"]
AREA_WORDS = {
    "cambridge_somerville": ["cambridge", "somerville", "02139", "02138", "02142", "02140", "02143", "02144"],
    "seaport_southie": ["seaport", "south boston", "02210", "02127"],
    "jp_roxbury": ["jamaica plain", "roxbury", "02130", "02119", "02120", "dorchester", "mattapan",
                   "02121", "02122", "02124", "02125", "02126", "roslindale", "02131", "hyde park", "02136"],
    "allston_brighton": ["allston", "brighton", "02134", "02135"],
    "downtown_backbay": ["back bay", "downtown", "beacon hill", "north end", "south end", "fenway",
                         "chinatown", "02108", "02109", "02110", "02111", "02113", "02114", "02115",
                         "02116", "02118", "02199", "02215", "tremont"],
}


def get(client: httpx.Client, url: str, **params) -> httpx.Response:
    for attempt in range(3):            # MIT's calendar is sometimes slow: retry before giving up
        time.sleep(1.0 + 4 * attempt)   # crawl delay, then back off
        try:
            r = client.get(url, params=params, headers=HEADERS, timeout=60)
            r.raise_for_status()
            return r
        except (httpx.TimeoutException, httpx.TransportError):
            if attempt == 2:
                raise


def area_for(text: str) -> str:
    low = text.lower()
    for area, words in AREA_WORDS.items():
        if any(w in low for w in words):
            return area
    return ""


def moods_for(types: list[str], text: str) -> list[str]:
    moods = [m for t in types for m in TYPE_MOODS.get(t, [])]
    low = f" {text.lower()} "
    for mood, words in KEYWORDS.items():
        if any(re.search(rf"(?<!\w){re.escape(w.strip())}", low) for w in words):
            moods.append(mood)
    return list(dict.fromkeys(moods))[:4] or ["learn"]


def company_for(text: str) -> list[str]:
    low = text.lower()
    return ["family", "friends", "solo"] if any(w in low for w in FAMILY) else ["solo", "friends", "date"]


def short(text: str, n: int = 220) -> str:
    text = re.sub(r"\s+", " ", html.unescape(text or "")).strip()
    return text if len(text) <= n else text[: n - 3].rsplit(" ", 1)[0] + "…"


def mit_events(client, now, horizon) -> list[dict]:
    out, page = [], 1
    while page and page <= 10:
        data = get(client, MIT_API, days=(horizon - now).days + 1, pp=100, page=page).json()
        for wrap in data.get("events", []):
            e = wrap["event"]
            f = e.get("filters") or {}
            audience = [a["name"] for a in f.get("event_audience", [])]
            types = [t["name"] for t in f.get("event_types", [])]
            if e.get("private") or e.get("experience") == "virtual" or "Public" not in audience:
                continue
            if types and set(types) <= SKIP_TYPES:
                continue
            inst = None
            for i in e.get("event_instances", []):
                start = datetime.fromisoformat(i["event_instance"]["start"])
                if now - timedelta(hours=1) <= start <= horizon:
                    inst = i["event_instance"]
                    break
            if not inst:
                continue
            start = datetime.fromisoformat(inst["start"]).astimezone(TZ)
            end = inst.get("end") and datetime.fromisoformat(inst["end"])
            hours = max(1, min(6, round((end - start).total_seconds() / 3600))) if end else 2
            desc = short(e.get("description_text", ""))
            text = f"{e['title']} {desc} {' '.join(types)}"
            cost = e.get("ticket_cost") or ""
            nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", str(cost))]
            if e.get("free") or re.search(r"\bfree\b", str(cost), re.I):
                pmin = pmax = 0
            elif nums:
                pmin, pmax = int(min(nums)), int(max(nums))
            else:
                pmin = pmax = -1
            venue = e.get("location_name") or "MIT"
            out.append({
                "id": f"m{e['id']}", "title": {"en": e["title"].strip()}, "description": {"en": desc},
                "categories": moods_for(types, text), "company": company_for(text),
                "start": start.isoformat(), "hours": hours, "venue": f"{venue} (MIT)",
                "area": "cambridge_somerville", "price_min": pmin, "price_max": pmax,
                "url": e.get("localist_url") or e.get("url"), "type": (types[0] if types else "event").lower(),
            })
        page = data.get("page", {}).get("next_page")
    return out


def _local(day: str, clock: str) -> datetime:
    return datetime.strptime(f"{day} {clock.replace(' ', '').upper()}", "%m/%d/%Y %I:%M%p").replace(tzinfo=TZ)


TIME_RE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4}) - (\d{1,2}:\d{2}\s*[ap]m)", re.I)


def boston_gov_events(client, now, horizon) -> list[dict]:
    root = ET.fromstring(get(client, BOSTON_RSS).content)
    out, seen = [], set()
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        raw = item.findtext("description") or ""
        if link in seen or title.lower().startswith("canceled"):
            continue
        seen.add(link)
        times = TIME_RE.findall(raw)
        if not times:
            continue
        # the <time datetime> is labeled Z but is really local time, so read the visible text
        start = _local(*times[0])
        if not (now - timedelta(hours=1) <= start <= horizon):
            continue
        hours = 2
        if len(times) > 1:
            end = _local(*times[1])
            hours = max(1, min(6, round((end - start).total_seconds() / 3600)))
        addr_m = re.search(r'<p class="address"[^>]*>(.*?)</p>', raw, re.S)
        address = re.sub(r"<[^>]+>", " ", addr_m.group(1)) if addr_m else ""
        address = re.sub(r"\s+", " ", address).replace("United States", "").strip(" ,")
        spans = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<span[^>]*>(.*?)</span>", addr_m.group(1) if addr_m else "", re.S)]
        venue = next((x for x in spans if x), address)
        if "virtual" in address.lower() or not address:
            continue
        body = re.sub(r"<[^>]+>", " ", raw.split("</p>", 3)[-1] if "Address" in raw else raw)
        body = re.split(r"Contact Department:", body)[0]
        desc = short(body)
        text = f"{title} {desc}"
        if any(w in text.lower() for w in BORING):
            continue
        out.append({
            "id": "b" + re.sub(r"\W", "", link.rsplit("/", 1)[-1])[-20:],
            "title": {"en": title}, "description": {"en": desc},
            "categories": moods_for([], text), "company": company_for(text),
            "start": start.isoformat(), "hours": hours, "venue": venue[:60],
            "area": area_for(address), "price_min": 0 if "free" in text.lower() else -1,
            "price_max": 0 if "free" in text.lower() else -1, "url": link, "type": "city event",
        })
    return out


def main() -> None:
    city = json.loads(OUT.read_text())
    now = datetime.now(TZ)
    horizon = now + timedelta(days=21)
    events = []
    previous = city.get("events", [])
    with httpx.Client(follow_redirects=True) as client:
        for name, fn, prefix in [("MIT", mit_events, "m"), ("City of Boston", boston_gov_events, "b")]:
            try:
                got = fn(client, now, horizon)
            except (httpx.HTTPError, ET.ParseError, ValueError) as err:
                # keep yesterday's still-upcoming events from this source rather than losing them all
                got = [e for e in previous if e.get("id", "").startswith(prefix) and "start" in e
                       and datetime.fromisoformat(e["start"]) >= now - timedelta(hours=1)]
                print(f"{name} failed ({err}); kept {len(got)} upcoming events from the last refresh")
            print(f"{len(got)} events from {name}")
            events += got
    for e in events:   # tag by what the title and description say
        text = " ".join([*e["title"].values(), *e.get("description", {}).values()])
        e["categories"] = classify(text, e.get("type"))
    dance = dance_events(now, horizon)
    print(f"{len(dance)} dance nights from the hand-checked studio schedule")
    events += dance
    events.sort(key=lambda e: e["start"])
    if len(events) < 5:
        raise SystemExit(f"Only {len(events)} events parsed; keeping the old file.")
    city["events"] = events
    city["source"] = {"name": "MIT Events, City of Boston", "url": "https://calendar.mit.edu",
                      "updated": now.isoformat(timespec="minutes")}
    city["sources"] = [{"name": "MIT Events", "url": "https://calendar.mit.edu"},
                       {"name": "City of Boston", "url": "https://www.boston.gov/events"},
                       {"name": "dance studios' own sites", "url": "https://www.havanaclubsalsa.com/"}]
    OUT.write_text(json.dumps(city, ensure_ascii=False, indent=1))
    print(f"Saved {len(events)} upcoming Boston events to {OUT}")


if __name__ == "__main__":
    main()
