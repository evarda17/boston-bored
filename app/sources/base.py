from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod

from ..models import Event


class Source(ABC):
    """A place events come from. Add a new feed by subclassing this."""

    name: str = "source"

    @abstractmethod
    def fetch(self) -> list[Event]:
        ...

    @staticmethod
    def make_id(*parts: str) -> str:
        key = "|".join(p.strip().lower() for p in parts if p)
        return hashlib.sha1(key.encode()).hexdigest()[:12]
