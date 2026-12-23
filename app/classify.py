"""Rule-based tagging for events that arrive without our categories.

Feeds like iCal or Ticketmaster describe events in their own words. These
keyword rules map them onto the quiz categories. They are deliberately simple
and easy to read; the eval set (evals/) tells us when they need work.
"""
from __future__ import annotations

import re

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "dancing": ["dance", "dancing", "salsa", "bachata", "swing", "tango", "disco", "dj set", "ballroom", "contra"],
    "live_music": ["concert", "live music", "band", "jazz", "orchestra", "symphony", "open mic", "acoustic", "quartet"],
    "art": ["museum", "gallery", "exhibit", "exhibition", "art walk", "painting", "sculpture", "mural", "art "],
    "markets": ["market", "bazaar", "fair", "flea", "pop-up shop", "makers", "vintage", "holiday shopping", "craft fair"],
    "food_drink": ["food", "tasting", "brewery", "wine", "beer", "cocktail", "dinner", "brunch", "food truck", "cider"],
    "shows": ["comedy", "improv", "stand-up", "theater", "theatre", "play", "musical", "show", "drag", "film screening"],
    "outdoors": ["hike", "walk", "park", "garden", "kayak", "run", "bike", "outdoor", "skating", "arboretum"],
    "lights": ["lights", "light show", "illumination", "lantern", "holiday lights", "fireworks", "glow"],
    "learn": ["workshop", "class", "lecture", "talk", "course", "lesson", "tour", "panel", "book reading"],
    "chill": ["meditation", "yoga", "reading", "tea", "sound bath", "quiet", "board game", "knitting", "crochet"],
}

COMPANY_KEYWORDS: dict[str, list[str]] = {
    "family": ["kids", "family", "children", "all ages", "toddler"],
    "date": ["date night", "couples", "romantic", "wine", "candlelight"],
    "friends": ["social", "party", "trivia", "group", "pub", "games"],
    "solo": ["workshop", "class", "museum", "lecture", "yoga", "open mic", "meetup"],
}

_FREE = re.compile(r"\bfree\b", re.I)


def _matches(text: str, words: list[str]) -> bool:
    # Whole words only, so "class" doesn't match "classic" or "unclassifiable".
    return any(re.search(rf"\b{re.escape(w.strip())}s?\b", text) for w in words)


def categorize(title: str, description: str = "", hints: list[str] | None = None) -> list[str]:
    """Return quiz categories for an event, most specific first."""
    text = f" {title} {description} {' '.join(hints or [])} ".lower()
    cats = [c for c, words in CATEGORY_KEYWORDS.items() if _matches(text, words)]
    return cats or ["chill"]


def company_for(title: str, description: str = "") -> list[str]:
    text = f" {title} {description} ".lower()
    found = [c for c, words in COMPANY_KEYWORDS.items() if _matches(text, words)]
    # Most events work with friends; say so unless the text says kids-only.
    if "friends" not in found and "family" not in found:
        found.append("friends")
    return found


def looks_free(*texts: str) -> bool:
    return any(_FREE.search(t or "") for t in texts)
