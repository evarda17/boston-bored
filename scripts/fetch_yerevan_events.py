"""Build docs/data/yerevan.json from real upcoming events on Tomsarkgh.am.

Tomsarkgh is Armenia's main ticketing site. This script reads its public
category pages and event pages (respecting the 1-second crawl delay in its
robots.txt), keeps only the facts the app needs (title, date and time, venue,
price, a short description and the link back to the ticket page) and writes
them in the app's format. Every card in the app links back to Tomsarkgh.

    python -m scripts.fetch_yerevan_events            # writes docs/data/yerevan.json
    python -m scripts.fetch_yerevan_events --max 150
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from scripts import souly_events, ticketon_events
from scripts.translate_titles import add_translations
from scripts.event_tags import classify

BASE = "https://www.tomsarkgh.am"
CATEGORIES = ["Concert", "Theater", "Opera-Ballet", "Clubs-pubs", "For-kids", "Other"]
OUT = Path(__file__).resolve().parents[1] / "docs" / "data" / "yerevan.json"
YEREVAN_TZ = timezone(timedelta(hours=4))
HEADERS = {"User-Agent": "BoredInYerevan/0.1 (small personal pilot; github.com/evarda17/boston-bored)"}

# Tomsarkgh's own event-type labels -> the app's mood categories.
TYPE_MOODS = {
    "concert": ["live_music"], "classical": ["live_music"], "jazz": ["live_music", "chill"],
    "rock": ["live_music"], "pop": ["live_music"], "folk": ["live_music"],
    "theater": ["shows"], "drama": ["shows"], "comedy": ["shows"], "musical": ["shows", "live_music"],
    "opera": ["shows", "live_music"], "ballet": ["shows", "dancing"], "dance": ["dancing", "shows"],
    "clubs": ["dancing", "food_drink"], "pubs": ["food_drink", "live_music"], "party": ["dancing"],
    "for kids": ["shows", "learn"], "puppetry": ["shows"], "circus": ["shows"],
    "exhibition": ["art"], "museum": ["art", "learn"], "festival": ["outdoors", "live_music"],
    "master class": ["learn"], "workshop": ["learn"], "lecture": ["learn"], "stand up": ["shows"],
    "standup": ["shows"], "cinema": ["shows", "chill"], "other": [],
}
KEYWORD_MOODS = {
    "dancing": ["dance", "party", "dj ", "salsa", "bachata", "պարային", "պարեր", "պարի", "танц"],
    "lights": ["christmas", "new year", "ամանոր", "նոր տարի", "սուրբ ծնունդ", "новый год", "рождеств"],
    "art": ["exhibition", "ցուցահանդես", "выставк", "gallery"],
    "learn": ["master class", "workshop", "lecture", "մաստեր", "дасը", "лекци"],
    "food_drink": ["restaurant", "ռեստորան", "dinner", "wine", "pub", "bar"],
}
FAMILY_WORDS = ["kids", "children", "family", "երեխա", "մանկական", "дет", "семей", "puppet", "տիկնիկ"]

# Street -> district, for the "Where?" question. Unknown addresses are left blank
# and still shown (the area filter only hides events whose district is known).
STREET_AREA = {
    "kentron": ["tumanyan", "abovyan", "baghramyan", "mashtots", "amiryan", "saryan", "teryan", "pushkin",
                "nalbandyan", "koryun", "isahakyan", "moskovyan", "tigran mets", "khanjyan", "sayat-nova",
                "sayat nova", "republic square", "vazgen sargsyan", "aram", "northern ave", "hyusisayin",
                "buzand", "khorenatsi", "nalbandian", "paronyan", "marshal baghramyan", "yeznik koghbatsi",
                "tamanyan", "freedom square", "azatutyan hraparak", "parpetsi", "zakyan", "terian"],
    "arabkir": ["komitas", "kievyan", "baghyan", "arabkir", "mamikonyants", "vagharshyan", "azatutyan",
                "kasyan", "hr. kochar", "kochar", "gyulbenkyan"],
    "malatia": ["sebastia", "ajapnyak", "halabyan", "shinararneri", "bashinjaghyan", "margaryan"],
    "nor_nork": ["nor nork", "gai", "avan", "acharyan", "tsaturyan", "mikoyan"],
    "south": ["shengavit", "erebuni", "bagratunyats", "arshakunyats", "garegin nzhdeh", "tigran petrosyan",
              "artsakh", "rostov", "sasuntsi davit", "david anhaght"],
}


def get(client: httpx.Client, url: str) -> str:
    time.sleep(1.0)  # robots.txt crawl delay
    r = client.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text


def list_events(client) -> dict[str, str]:
    """event id -> Tomsarkgh event-type label, from the category pages."""
    found: dict[str, str] = {}
    for cat in CATEGORIES:
        soup = BeautifulSoup(get(client, f"{BASE}/en/category/{cat}"), "html.parser")
        for box in soup.select(".event-box-item, .top-events-item"):
            a = box.select_one('a[href*="/event/"]')
            m = a and re.search(r"/event/(\d+)", a["href"])
            if not m:
                continue
            label = box.select_one(".event-type")
            found.setdefault(m.group(1), (label.get_text(strip=True) if label else cat.replace("-", " ")).lower())
    return found


PRICE_WORDS = ["արժեք", "մուտքավճար", "տոմս", "price", "цена", "стоимость", "вход"]


def parse_price(text: str) -> tuple[int, int]:
    """Read prices only from the part of the text that talks about price (titles can hold numbers)."""
    t = text.lower()
    if any(w in t for w in ["անվճար", "free entry", "бесплатн", "մուտքն ազատ", "մուտքը ազատ"]):
        return 0, 0
    starts = [t.find(w) for w in PRICE_WORDS if w in t]
    if not starts:
        return -1, -1
    segment = text[min(starts): min(starts) + 160]
    nums = [int(re.sub(r"[,\s]", "", n)) for n in re.findall(r"\d{1,3}(?:[,\s]\d{3})+|\d{3,6}", segment)]
    nums = [n for n in nums if 500 <= n <= 500_000]
    return (min(nums), max(nums)) if nums else (-1, -1)


def area_for(address: str) -> str:
    a = address.lower()
    for area, streets in STREET_AREA.items():
        if any(s in a for s in streets):
            return area
    return ""


def moods_for(label: str, text: str) -> list[str]:
    moods = list(TYPE_MOODS.get(label, []))
    if not moods:
        for key, val in TYPE_MOODS.items():
            if key in label:
                moods += val
    low = f" {text.lower()} "
    for mood, words in KEYWORD_MOODS.items():
        if any(re.search(rf"(?<!\w){re.escape(w.strip())}", low) for w in words):
            moods.append(mood)
    return list(dict.fromkeys(moods)) or ["shows"]


def parse_event(html: str, eid: str, label: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    start_meta = soup.select_one('meta[itemprop="startDate"]')
    if not start_meta:
        return None
    try:
        start = datetime.strptime(start_meta["content"].strip(), "%Y-%m-%d %H:%M").replace(tzinfo=YEREVAN_TZ)
    except ValueError:
        return None
    title_el = soup.select_one("h1.event-name") or soup.select_one('[itemprop="name"]')
    title = title_el.get_text(" ", strip=True) if title_el else ""
    venue_el = soup.select_one('.occurrence_venue [itemprop="name"]')
    addr_el = soup.select_one('.occurrence_venue meta[itemprop="address"]')
    desc_meta = soup.select_one('meta[name="description"]')
    price_text = desc_meta["content"] if desc_meta else ""
    desc_el = soup.select_one(".description")
    desc = desc_el.get_text(" ", strip=True) if desc_el else ""
    if desc.startswith(title):
        desc = desc[len(title):].strip()
    desc = re.sub(r"\s+", " ", desc)
    if len(desc) > 220:
        desc = desc[:217].rsplit(" ", 1)[0] + "…"
    pmin, pmax = parse_price(price_text)
    if pmin < 0:
        pmin, pmax = parse_price(desc)
    text = f"{title} {desc} {label}"
    company = ["friends", "date"]
    if any(w in text.lower() for w in FAMILY_WORDS) or label in ("for kids", "puppetry", "circus"):
        company = ["family"] + ([] if label in ("for kids", "puppetry") else ["friends"])
    address = addr_el["content"] if addr_el else ""
    return {
        "id": f"t{eid}", "title": {"en": title}, "description": {"en": desc},
        "categories": moods_for(label, text), "company": company,
        "start": start.isoformat(), "hours": 2,
        "venue": venue_el.get_text(" ", strip=True) if venue_el else "",
        "area": area_for(address), "price_min": pmin, "price_max": pmax,
        "url": f"{BASE}/en/event/{eid}", "type": label,
    }


VENUE_STOP = {"theatre", "theater", "named", "after", "state", "national", "academic", "center", "centre",
              "restaurant", "music", "yerevan", "house", "concert", "complex", "sports", "great", "small",
              "armenian", "chamber", "artistic", "drama", "ground", "floor"}


def _venue_tokens(name: str) -> set[str]:
    norm = re.sub(r"[^a-zа-яա-ֆ ]", " ", name.lower()).replace("y", "i")
    return {w for w in norm.split() if len(w) >= 4 and w.replace("i", "y") not in VENUE_STOP and w not in VENUE_STOP}


def same_event(a: dict, b: dict) -> bool:
    """Same start minute at what looks like the same venue (sites spell venues differently)."""
    if a["start"][:16] != b["start"][:16]:
        return False
    if _venue_tokens(a["venue"]) & _venue_tokens(b["venue"]):
        return True
    ta, tb = a["title"]["en"].lower(), b["title"]["en"].lower()
    return difflib.SequenceMatcher(None, ta, tb).ratio() > 0.6


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=150, help="max event pages to read")
    ap.add_argument("--days", type=int, default=21, help="keep events within this many days")
    args = ap.parse_args()

    city = json.loads(OUT.read_text())  # keep names, areas, budgets; replace events
    now = datetime.now(YEREVAN_TZ)
    horizon = now + timedelta(days=args.days)
    events = []
    with httpx.Client(follow_redirects=True) as client:
        ids = list_events(client)
        print(f"{len(ids)} events listed across {len(CATEGORIES)} categories")
        for eid, label in list(ids.items())[: args.max]:
            try:
                ev = parse_event(get(client, f"{BASE}/en/event/{eid}"), eid, label)
            except httpx.HTTPError as err:
                print(f"skip {eid}: {err}")
                continue
            if ev and now - timedelta(hours=2) <= datetime.fromisoformat(ev["start"]) <= horizon:
                events.append(ev)
        souly_horizon = now + timedelta(days=90)
        try:
            ticketon = ticketon_events.fetch(client, get, moods_for, area_for, FAMILY_WORDS, horizon, souly_horizon)
        except httpx.HTTPError as err:
            print(f"TicketOn skipped: {err}")
            ticketon = []
        print(f"{len(ticketon)} upcoming Yerevan events read from TicketOn")
        try:
            souly = souly_events.fetch(client, get, moods_for, area_for)
        except httpx.HTTPError as err:
            print(f"Souly (esora) skipped: {err}")
            souly = []
        souly = [e for e in souly if now - timedelta(hours=2) <= datetime.fromisoformat(e["start"]) <= souly_horizon]
        before = len(events)
        for extra in (ticketon, souly):  # Tomsarkgh first, then TicketOn, then esora
            for e in extra:
                if not any(same_event(e, kept) for kept in events):
                    events.append(e)
        print(f"Added {len(events) - before} new events after removing duplicates")
    events.sort(key=lambda e: e["start"])
    if len(events) < 5:
        raise SystemExit(f"Only {len(events)} events parsed; keeping the old file.")
    city["events"] = events
    sent = add_translations(events)
    for e in events:   # tag by what the title and description say, the site category only as a hint
        text = " ".join([*e["title"].values(), *e.get("description", {}).values()])
        e["categories"] = classify(text, e.get("type"))
    print(f"Translated {sent} new title(s); the rest came from the cache or the title itself")
    city["source"] = {"name": "Tomsarkgh.am", "url": BASE, "updated": now.isoformat(timespec="minutes")}
    city["sources"] = [{"name": "Tomsarkgh.am", "url": BASE},
                       {"name": "TicketOn", "url": ticketon_events.BASE},
                       {"name": "esora.app", "url": souly_events.ORGANIZER}]
    OUT.write_text(json.dumps(city, ensure_ascii=False, indent=1))
    known = sum(1 for e in events if e["area"])
    print(f"Saved {len(events)} upcoming events ({known} with a known district) to {OUT}")


if __name__ == "__main__":
    main()
