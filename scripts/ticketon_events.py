"""Yerevan events from TicketOn (ticketon.am).

Event pages are found through the site's public sitemap; robots.txt allows /en/event/
pages (it only disallows /assets/, /sbadmin/ and similar). Each event links back to
its TicketOn page for tickets.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import httpx
from bs4 import BeautifulSoup

BASE = "https://ticketon.am"
SITEMAP = f"{BASE}/sitemap/sitemap_en.xml"
TZ = timezone(timedelta(hours=4))
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
SKIP = {"gift-card"}

# (label, words) checked in order against title + venue + description
LABEL_RULES = [
    ("for kids", ["children", "kids", "for kids", "մանկական", "հեքիաթ", "ներկայացում երեխաների", "детск", "snow queen", "santa"]),
    ("ballet", ["ballet", "բալետ", "балет", "swan lake", "nutcracker"]),
    ("opera", ["opera ", "օպերա", "опера"]),
    ("stand up", ["stand up", "standup", "stand-up", "comedy", "стендап"]),
    ("theater", ["theatre", "theater", "թատրոն", "театр", "spectacle", "ներկայացում", "performance"]),
    ("workshop", ["workshop", "master class", "masterclass", "մաստեր"]),
    ("festival", ["festival", "fest ", "փառատոն"]),
    ("clubs", ["disco", "party", "dj ", "club", "դիսկո"]),
    ("jazz", ["jazz", "ջազ"]),
    ("classical", ["orchestra", "symphon", "quartet", "piano", "violin", "նվագախումբ", "classical"]),
    ("concert", ["concert", "համերգ", "концерт", "live", "music hall", "tribute"]),
]


def guess_label(text: str) -> str:
    low = f" {text.lower()} "
    for label, words in LABEL_RULES:
        if any(w in low for w in words):
            return label
    return "other"   # no clear type in the text: let the tagger decide from the description


def event_urls(xml: str) -> list[str]:
    urls = re.findall(r"<loc>\s*(https://ticketon\.am/en/event/[^<\s]+)\s*</loc>", xml)
    return [u for u in dict.fromkeys(urls) if u.rsplit("/", 1)[-1] not in SKIP]


def _row_start(text: str, now: datetime) -> datetime | None:
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})\w*.*?(\d{1,2}):(\d{2})", text, re.S)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    day, mon, hh, mm = int(m.group(1)), MONTHS[m.group(2).lower()], int(m.group(3)), int(m.group(4))
    for year in (now.year, now.year + 1):
        try:
            dt = datetime(year, mon, day, hh, mm, tzinfo=TZ)
        except ValueError:
            return None
        if dt >= now - timedelta(days=2):
            return dt
    return None


def parse_page(html: str, url: str, now: datetime) -> list[dict]:
    """One dict per schedule row (date/venue/price); caller decides which to keep."""
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.select_one("h1.event__main-title") or soup.select_one("h1")
    title = re.sub(r"\s+", " ", h1.get_text(" ", strip=True)) if h1 else ""
    desc_el = soup.select_one("div.dd")
    desc = re.sub(r"\s+", " ", desc_el.get_text(" ", strip=True)) if desc_el else ""
    desc = re.sub(r"^Description\s*", "", desc)
    if len(desc) > 220:
        desc = desc[:217].rsplit(" ", 1)[0] + "…"
    rows = []
    for tr in soup.select(".schedule .tr"):
        date_el, where_el = tr.select_one(".td.date"), tr.select_one(".td.where")
        if not date_el or not where_el:
            continue
        start = _row_start(date_el.get_text(" ", strip=True), now)
        if not start:
            continue
        city_el = where_el.find("strong")
        city = city_el.get_text(strip=True) if city_el else ""
        if city_el:
            city_el.extract()
        venue = re.sub(r"\s+", " ", where_el.get_text(" ", strip=True))
        price_el = tr.select_one(".price")
        nums = [int(n) for n in re.findall(r"\d{3,7}", price_el.get_text(" ", strip=True))] if price_el else []
        pmin = min(nums) if nums else -1
        pmax = max(nums) if nums else -1
        rows.append({"title": title, "desc": desc, "start": start, "city": city,
                     "venue": venue.title() if venue.isupper() else venue,
                     "price_min": pmin, "price_max": pmax, "url": url})
    return rows


def to_event(row: dict, moods_for, area_for, family_words) -> dict:
    text = f"{row['title']} {row['venue']} {row['desc']}"
    label = guess_label(text)
    company = ["friends", "date"]
    if label == "for kids" or any(w in text.lower() for w in family_words):
        company = ["family"] + ([] if label == "for kids" else ["friends"])
    slug = re.sub(r"\W", "", row["url"].rsplit("/", 1)[-1])[-16:]
    return {
        "id": f"k{slug}{row['start'].strftime('%m%d%H%M')}",
        "title": {"en": row["title"]}, "description": {"en": row["desc"]},
        "categories": moods_for(label, text), "company": company,
        "start": row["start"].isoformat(), "hours": 2,
        "venue": row["venue"], "area": area_for(row["venue"]) or ("kentron" if "souly" in row["venue"].lower() else ""),
        "price_min": row["price_min"], "price_max": row["price_max"],
        "url": row["url"], "type": label,
    }


def fetch(client: httpx.Client, get, moods_for, area_for, family_words, horizon: datetime,
          souly_horizon: datetime, max_pages: int = 250) -> list[dict]:
    now = datetime.now(TZ)
    events = []
    for url in event_urls(get(client, SITEMAP))[:max_pages]:
        try:
            rows = parse_page(get(client, url), url, now)
        except httpx.HTTPError as err:
            print(f"skip {url}: {err}")
            continue
        rows = [r for r in rows if r["city"].lower() in ("yerevan", "երևան", "ереван") and r["start"] >= now - timedelta(hours=2)]
        souly = [r for r in rows if "souly" in r["venue"].lower() and r["start"] <= souly_horizon]
        others = [r for r in rows if "souly" not in r["venue"].lower() and r["start"] <= horizon]
        keep = souly + others[:1]  # every Souly date; next date only for everything else
        events += [to_event(r, moods_for, area_for, family_words) for r in keep]
    return events
