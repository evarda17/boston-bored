"""Measure how good the recommendations are on a hand-labeled test set.

Compares three versions so every change to the ranking can be judged by numbers:
  A. mood only        - sort by how many chosen moods an event covers
  B. hybrid           - mood + text similarity + company, no diversity step
  C. hybrid + MMR     - B with diversity re-ranking (what the app ships)

Metrics at k=5: precision, recall, nDCG, hit rate, and variety
(average number of distinct categories in the top 5).

Run:  python -m evals.run_eval            (prints a Markdown table)
"""
from __future__ import annotations

import json
import math
import sys
from datetime import date, datetime
from pathlib import Path

from app.models import Answers
from app.recommender import recommend
from app.sources import SampleSource

HERE = Path(__file__).parent
K = 5

VARIANTS = {
    "A. mood only": dict(weights={"mood": 1.0, "text": 0.0, "company": 0.0}, diversify_results=False),
    "B. hybrid": dict(weights=None, diversify_results=False),
    "C. hybrid + MMR (shipped)": dict(weights=None, diversify_results=True),
}


def ndcg(ranked: list[str], relevant: set[str], k: int) -> float:
    dcg = sum(1 / math.log2(i + 2) for i, e in enumerate(ranked[:k]) if e in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return dcg / ideal if ideal else 0.0


def evaluate() -> dict[str, dict[str, float]]:
    spec = json.loads((HERE / "queries.json").read_text())
    events = SampleSource(today=date.fromisoformat(spec["today"])).fetch()
    now = datetime.fromisoformat(spec["now"])
    results = {}
    for name, kw in VARIANTS.items():
        p = r = n = h = v = 0.0
        for q in spec["queries"]:
            recs = recommend(events, Answers(**q["answers"]), k=K, now=now, **kw)
            ids = [x.event.id for x in recs]
            rel = set(q["relevant"])
            hits = len(set(ids) & rel)
            p += hits / K
            r += hits / len(rel)
            n += ndcg(ids, rel, K)
            h += 1.0 if hits else 0.0
            v += len({c for x in recs for c in x.event.categories})
        m = len(spec["queries"])
        results[name] = {"precision@5": p / m, "recall@5": r / m, "nDCG@5": n / m, "hit@5": h / m, "variety": v / m}
    return results


def to_markdown(results: dict[str, dict[str, float]]) -> str:
    cols = ["precision@5", "recall@5", "nDCG@5", "hit@5", "variety"]
    lines = ["| Version | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for name, m in results.items():
        lines.append(f"| {name} | " + " | ".join(f"{m[c]:.2f}" for c in cols) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    res = evaluate()
    print(to_markdown(res))
    # Guardrail for CI: the shipped version must not fall below these floors.
    shipped = res["C. hybrid + MMR (shipped)"]
    if shipped["hit@5"] < 0.9 or shipped["recall@5"] < 0.6:
        print("\nShipped recommender fell below the quality floor.", file=sys.stderr)
        sys.exit(1)
