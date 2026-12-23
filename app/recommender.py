"""Turn quiz answers into a short, varied list of things to do.

Pipeline:
1. Hard filters: time window, budget, neighborhood. Nothing outside them is shown.
2. Score each remaining event:
     0.55 * mood match     (share of the chosen moods the event covers)
     0.25 * text match     (TF-IDF similarity between the answers and the event text)
     0.20 * company match  (does it suit who you're going with)
3. Diversify with MMR, so five salsa nights don't crowd out everything else.
4. Optional: an LLM re-ranks the top candidates and writes the "why" line
   (set ANTHROPIC_API_KEY). Without a key the app works the same, minus this step.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import CATEGORIES, COMPANY, NEIGHBORHOODS, Answers, Event, Recommendation

BUDGET_MAX = {"free": 0.0, "under_20": 20.0, "under_50": 50.0, "any": float("inf")}
WEIGHTS = {"mood": 0.55, "text": 0.25, "company": 0.20}


@dataclass
class Window:
    start: datetime
    end: datetime


def time_windows(choices: list[str], now: datetime) -> list[Window]:
    if not choices:
        choices = ["week"]
    day_end = now.replace(hour=23, minute=59, second=0, microsecond=0)
    out = []
    for c in choices:
        if c == "now":
            out.append(Window(now - timedelta(hours=1), now + timedelta(hours=4)))
        elif c == "tonight":
            out.append(Window(max(now, now.replace(hour=17, minute=0)), day_end))
        elif c == "weekend":
            days_to_sat = (5 - now.weekday()) % 7
            sat = (now + timedelta(days=days_to_sat)).replace(hour=0, minute=0, second=0, microsecond=0)
            if now.weekday() == 6:  # it's Sunday: "this weekend" means today
                sat = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
            out.append(Window(max(now, sat), sat + timedelta(days=2) - timedelta(minutes=1)))
        else:  # "week"
            out.append(Window(now, now + timedelta(days=7)))
    return out


def passes_filters(e: Event, a: Answers, now: datetime) -> bool:
    if not any(w.start <= e.start <= w.end for w in time_windows(a.when, now)):
        return False
    if a.budget:
        cap = max(BUDGET_MAX.get(b, float("inf")) for b in a.budget)
        # Unknown price (-1) is only hidden when the person asked for free.
        if e.price_max < 0:
            if cap == 0:
                return False
        elif e.price_min > cap:
            return False
    areas = [x for x in a.area if x != "anywhere"]
    if areas and "anywhere" not in a.area and e.neighborhood and e.neighborhood not in areas:
        return False
    return True


def query_text(a: Answers) -> str:
    parts = [CATEGORIES.get(m, m) for m in a.mood]
    parts += [COMPANY.get(c, c) for c in a.company]
    parts.append(a.text)
    return " ".join(p for p in parts if p)


def mood_score(e: Event, a: Answers) -> float:
    if not a.mood:
        return 0.5
    return len(set(a.mood) & set(e.categories)) / len(set(a.mood))


def company_score(e: Event, a: Answers) -> float:
    if not a.company:
        return 0.5
    return 1.0 if set(a.company) & set(e.company) else 0.0


def why_line(e: Event, a: Answers) -> str:
    bits = [CATEGORIES[c] for c in e.categories if c in a.mood and c in CATEGORIES][:2]
    if e.price_max == 0:
        bits.append("Free")
    elif e.price_min >= 0 and e.price_max > 0:
        bits.append(f"${e.price_min:.0f}–${e.price_max:.0f}" if e.price_max != e.price_min else f"${e.price_max:.0f}")
    if e.neighborhood in NEIGHBORHOODS:
        bits.append(NEIGHBORHOODS[e.neighborhood])
    bits.append(e.start.strftime("%a %-I:%M %p"))
    return " · ".join(bits)


def score_events(events: list[Event], a: Answers, weights: dict | None = None) -> list[tuple[Event, float]]:
    w = weights or WEIGHTS
    if not events:
        return []
    q = query_text(a)
    if q.strip():
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        mat = vec.fit_transform([e.text() for e in events] + [q])
        text_sim = cosine_similarity(mat[-1], mat[:-1]).ravel()
    else:
        text_sim = [0.0] * len(events)
    scored = []
    for e, t in zip(events, text_sim):
        s = w["mood"] * mood_score(e, a) + w["text"] * float(t) + w["company"] * company_score(e, a)
        scored.append((e, round(s, 4)))
    scored.sort(key=lambda x: (-x[1], x[0].start))
    return scored


def diversify(scored: list[tuple[Event, float]], k: int, lam: float = 0.8) -> list[tuple[Event, float]]:
    """Maximal Marginal Relevance on category overlap."""
    chosen: list[tuple[Event, float]] = []
    pool = list(scored)
    while pool and len(chosen) < k:
        def mmr(item):
            e, s = item
            if not chosen:
                return s
            overlap = max(
                len(set(e.categories) & set(c.categories)) / max(len(set(e.categories) | set(c.categories)), 1)
                for c, _ in chosen
            )
            return lam * s - (1 - lam) * overlap
        best = max(pool, key=mmr)
        chosen.append(best)
        pool.remove(best)
    return chosen


def recommend(events: list[Event], a: Answers, k: int = 5, now: datetime | None = None,
              diversify_results: bool = True, use_llm: bool = False,
              weights: dict | None = None) -> list[Recommendation]:
    now = now or datetime.now()
    candidates = [e for e in events if passes_filters(e, a, now)]
    scored = score_events(candidates, a, weights)
    top = diversify(scored, k) if diversify_results else scored[:k]
    recs = [Recommendation(event=e, score=s, why=why_line(e, a)) for e, s in top]
    if use_llm and os.getenv("ANTHROPIC_API_KEY") and recs:
        recs = llm_rerank(scored[: max(15, k)], a, k) or recs
    return recs


# ---------- optional LLM re-ranking ----------

PROMPT = """You help someone in Boston who is bored pick what to do.
Their answers: {answers}

Candidate events (JSON):
{events}

Pick the {k} best for this person, varied rather than repetitive. Return JSON only:
{{"picks": [{{"id": "<event id>", "why": "<one short, friendly sentence, max 16 words>"}}]}}
Use only ids from the list."""


def llm_rerank(scored: list[tuple[Event, float]], a: Answers, k: int) -> list[Recommendation] | None:
    by_id = {e.id: (e, s) for e, s in scored}
    payload = [
        {"id": e.id, "title": e.title, "categories": e.categories, "when": e.start.isoformat(timespec="minutes"),
         "price": [e.price_min, e.price_max], "where": e.neighborhood, "about": e.description[:200]}
        for e, _ in scored
    ]
    body = {
        "model": os.getenv("LLM_MODEL", "claude-sonnet-5-5"),
        "max_tokens": 600,
        "messages": [{"role": "user", "content": PROMPT.format(
            answers=a.model_dump_json(), events=json.dumps(payload), k=k)}],
    }
    try:
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json=body, timeout=30,
        )
        r.raise_for_status()
        text = "".join(b.get("text", "") for b in r.json().get("content", []))
        picks = json.loads(text[text.find("{"): text.rfind("}") + 1])["picks"]
    except (httpx.HTTPError, KeyError, ValueError) as err:
        print(f"[llm] re-rank skipped: {err}")
        return None
    out = []
    for p in picks:
        if p.get("id") in by_id:
            e, s = by_id[p["id"]]
            out.append(Recommendation(event=e, score=s, why=p.get("why") or why_line(e, a)))
    return out[:k] or None
