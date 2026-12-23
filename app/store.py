"""SQLite store: the app's own database of events, plus pilot feedback.

Every source is ingested into one table, so recommendations never depend on
a third-party site being up at request time.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from .models import Event

DEFAULT_DB = Path(os.getenv("BORED_DB", Path(__file__).resolve().parents[1] / "data" / "bored.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    dedupe_key TEXT UNIQUE,
    payload TEXT NOT NULL,
    start TEXT NOT NULL,
    source TEXT NOT NULL,
    ingested_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    vote INTEGER NOT NULL,          -- 1 = thumbs up, -1 = thumbs down
    answers TEXT NOT NULL,          -- the quiz answers that produced it
    created_at TEXT NOT NULL
);
"""


def dedupe_key(e: Event) -> str:
    """Same title + same day + same venue = same event, whichever source sent it."""
    norm = re.sub(r"[^a-z0-9]+", " ", e.title.lower()).strip()
    venue = re.sub(r"[^a-z0-9]+", " ", e.venue.lower()).strip()
    return f"{norm}|{e.start.date().isoformat()}|{venue}"


class Store:
    def __init__(self, path: Path | str = DEFAULT_DB):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.executescript(SCHEMA)

    def upsert(self, events: list[Event]) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        n = 0
        for e in events:
            cur = self.conn.execute(
                "INSERT INTO events (id, dedupe_key, payload, start, source, ingested_at) VALUES (?,?,?,?,?,?) "
                "ON CONFLICT(dedupe_key) DO UPDATE SET payload=excluded.payload, ingested_at=excluded.ingested_at "
                "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, ingested_at=excluded.ingested_at",
                (e.id, dedupe_key(e), e.model_dump_json(), e.start.isoformat(), e.source, now),
            )
            n += cur.rowcount
        self.conn.commit()
        return n

    def upcoming(self, after: datetime | None = None) -> list[Event]:
        after = after or datetime.now()
        rows = self.conn.execute(
            "SELECT payload FROM events WHERE start >= ? ORDER BY start", (after.replace(hour=0, minute=0).isoformat(),)
        ).fetchall()
        return [Event.model_validate_json(r[0]) for r in rows]

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def add_feedback(self, event_id: str, vote: int, answers: dict) -> None:
        self.conn.execute(
            "INSERT INTO feedback (event_id, vote, answers, created_at) VALUES (?,?,?,?)",
            (event_id, 1 if vote > 0 else -1, json.dumps(answers), datetime.now().isoformat(timespec="seconds")),
        )
        self.conn.commit()

    def feedback_summary(self) -> dict:
        up, down = self.conn.execute(
            "SELECT COALESCE(SUM(vote = 1), 0), COALESCE(SUM(vote = -1), 0) FROM feedback"
        ).fetchone()
        return {"thumbs_up": up, "thumbs_down": down}
