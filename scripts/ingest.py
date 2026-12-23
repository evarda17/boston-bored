"""Pull events from every configured source into the app's own database.

    python -m scripts.ingest            # sample data + any feeds in .env
    python -m scripts.ingest --no-sample

Configure sources with environment variables (see .env.example):
    BORED_ICAL_FEEDS = "https://venue.org/events.ics|cambridge_somerville, https://other.org/cal.ics|jp_roxbury"
    TICKETMASTER_API_KEY = "<free key from developer.ticketmaster.com>"
"""
from __future__ import annotations

import argparse
import os

from app.sources import ICalSource, SampleSource, TicketmasterSource
from app.store import Store


def parse_feeds(value: str) -> list[tuple[str, str]]:
    feeds = []
    for item in filter(None, (x.strip() for x in value.split(","))):
        url, _, hood = item.partition("|")
        feeds.append((url.strip(), hood.strip()))
    return feeds


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-sample", action="store_true", help="skip the made-up demo events")
    args = ap.parse_args()

    sources = []
    if not args.no_sample:
        sources.append(SampleSource())
    feeds = parse_feeds(os.getenv("BORED_ICAL_FEEDS", ""))
    if feeds:
        sources.append(ICalSource(feeds))
    sources.append(TicketmasterSource())

    store = Store()
    for src in sources:
        try:
            events = src.fetch()
        except Exception as err:  # one broken feed should never stop the others
            print(f"[{src.name}] failed: {err}")
            continue
        n = store.upsert(events)
        print(f"[{src.name}] {len(events)} events read, {n} written")
    print(f"Database now holds {store.count()} events.")


if __name__ == "__main__":
    main()
