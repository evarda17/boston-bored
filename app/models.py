"""Core data types shared by sources, the store, the recommender and the API."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

# The mood categories the quiz offers. Every event is tagged with one or more.
CATEGORIES = {
    "dancing": "Dancing",
    "live_music": "Live music",
    "art": "Art & museums",
    "markets": "Markets & shopping",
    "food_drink": "Food & drinks",
    "shows": "Shows & comedy",
    "outdoors": "Outdoors",
    "lights": "Light shows & seasonal",
    "learn": "Learn something",
    "chill": "Something chill",
}

# Who the person is going with. Events can suit several.
COMPANY = {
    "solo": "Just me",
    "date": "A date",
    "friends": "Friends",
    "family": "Family / kids",
}

NEIGHBORHOODS = {
    "cambridge_somerville": "Cambridge / Somerville",
    "downtown_backbay": "Downtown / Back Bay",
    "seaport_southie": "Seaport / South Boston",
    "jp_roxbury": "Jamaica Plain / Roxbury",
    "allston_brighton": "Allston / Brighton",
    "anywhere": "Anywhere",
}


class Event(BaseModel):
    """One thing to do. Sources normalize whatever they read into this shape."""

    id: str
    title: str
    description: str = ""
    categories: list[str] = Field(default_factory=list)
    company: list[str] = Field(default_factory=list)
    start: datetime
    end: Optional[datetime] = None
    venue: str = ""
    neighborhood: str = ""
    price_min: float = 0.0
    price_max: float = 0.0
    url: str = ""
    source: str = ""

    @property
    def is_free(self) -> bool:
        return self.price_max == 0

    def text(self) -> str:
        """Text used for keyword matching."""
        labels = " ".join(CATEGORIES.get(c, c) for c in self.categories)
        return f"{self.title}. {self.description}. {labels}. {self.venue}"


class Answers(BaseModel):
    """Quiz answers. Every question is multi-select, so each field is a list."""

    mood: list[str] = Field(default_factory=list)
    company: list[str] = Field(default_factory=list)
    when: list[str] = Field(default_factory=list)  # now, tonight, weekend, week
    budget: list[str] = Field(default_factory=list)  # free, under_20, under_50, any
    area: list[str] = Field(default_factory=list)
    text: str = ""  # optional free text, e.g. "somewhere warm with salsa"


class Recommendation(BaseModel):
    event: Event
    score: float
    why: str
