# Bored in Boston?

**Answer five quick questions, get a short list of things to do in Boston.**

Most event sites show you everything at once. This app does the opposite: it asks what you're in the mood for (dancing, art, a market, something chill…), who you're with, when, your budget and where. Then it gives you **five varied ideas** with a one-line reason for each. Every question is multi-select, because "I'm up for dancing *or* food" is how people actually feel.

<p align="center">
  <img src="docs/quiz.png" width="300" alt="Quiz screen: multi-select mood chips">
  &nbsp;&nbsp;
  <img src="docs/results.png" width="300" alt="Results screen: event cards with a reason line and thumbs up/down">
</p>

## How it works

```
 Sources                    Own database              Recommender                      App
┌───────────────┐        ┌──────────────┐     ┌───────────────────────────┐     ┌────────────┐
│ iCal feeds    │──┐     │              │     │ 1. hard filters           │     │ multi-     │
│ Ticketmaster  │──┼────▶│  SQLite      │────▶│    (time, budget, area)   │────▶│ select     │
│ sample data   │──┘     │  + dedupe    │     │ 2. score = mood + text +  │     │ quiz, 5    │
└───────────────┘        │  + feedback  │◀─┐  │    company match          │     │ ideas,     │
     classify.py tags    └──────────────┘  │  │ 3. MMR diversity          │     │ 👍 / 👎    │
     every event with                      │  │ 4. optional Claude rerank │     └─────┬──────┘
     quiz categories                       │  └───────────────────────────┘           │
                                           └──────────── thumbs up / down ────────────┘
```

- **Sources** (`app/sources/`): each feed is normalized into one `Event` shape. Adding a venue's public calendar is one line in `.env`, with no scraping.
- **Own database** (`app/store.py`): everything is ingested into SQLite, deduplicated across sources (same title + day + venue), so recommendations don't depend on a third-party site being up.
- **Recommender** (`app/recommender.py`):
  1. Hard filters remove anything outside your time window, budget or neighborhoods.
  2. A score combines mood match (55%), TF-IDF text similarity to your answers and free text (25%), and fit for who you're with (20%).
  3. Maximal Marginal Relevance (MMR) keeps the list varied.
  4. With an `ANTHROPIC_API_KEY`, Claude can re-rank the top candidates and write the "why" line. The app works fully without it.
- **Feedback loop**: every 👍 / 👎 is stored with the answers that produced it. That becomes real-user evaluation data during the pilot.

## Measuring quality

Recommenders are easy to make *look* good, so this repo measures them. `evals/queries.json` holds 15 hand-labeled preference sets over the sample events. For each one, I listed the events that person would actually be happy to see, judging from the event descriptions rather than from the recommender's output.

`python -m evals.run_eval` compares three versions at k = 5:

| Version | precision@5 | recall@5 | nDCG@5 | hit@5 | variety |
|---|---|---|---|---|---|
| A. mood only | 0.59 | 0.83 | 0.81 | 1.00 | 4.93 |
| B. hybrid | 0.67 | 0.93 | 0.93 | 1.00 | 4.87 |
| C. hybrid + MMR (shipped) | 0.60 | 0.85 | 0.87 | 1.00 | 5.67 |

*variety = average number of distinct categories in the top 5.*

**What this shows:**
- Adding text and company signals (B) beats mood alone on every relevance metric.
- The diversity step (C) trades a little relevance (nDCG 0.93 → 0.87) for noticeably more variety (4.9 → 5.7 categories). I ship C on purpose: the whole point of the app is to break you out of "the same thing again". The eval makes that trade-off visible instead of hidden.
- The test set is small and the labels are mine, so treat these numbers as a regression check, not a claim about real users. CI fails if the shipped version drops below a quality floor (hit@5 ≥ 0.9, recall@5 ≥ 0.6). The next step is replacing these labels with pilot users' 👍 / 👎.

## Run it

```bash
git clone https://github.com/evarda17/boston-bored.git
cd boston-bored
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload      # open http://localhost:8000
pytest -q                          # unit + API tests
python -m evals.run_eval           # quality metrics
```

The first run loads the made-up sample events, so it works offline. To pull real events, copy `.env.example` to `.env`, add feeds or keys, then:

```bash
python -m scripts.ingest           # add --no-sample to drop the demo data
```

Or with Docker: `docker build -t boston-bored . && docker run -p 8000:8000 boston-bored`

## Data sources

| Source | Status | Notes |
|---|---|---|
| Sample events | ✅ | 42 made-up events (fictional venues, real neighborhoods). Dates are relative to today, so the demo never goes stale. |
| iCal / .ics feeds | ✅ | Any public venue, library, park or university calendar. |
| Ticketmaster Discovery API | ✅ | Concerts, comedy, theater. Free key. |
| The Boston Calendar | 🔜 | The best local listing. Asking about a feed or partnership rather than scraping it. |
| Eventbrite | 🔜 | Its API only returns events for organizations you manage, so this needs organizer partnerships. |

## Project layout

```
app/
  models.py        Event, Answers, categories, neighborhoods
  classify.py      keyword rules that tag events with quiz categories
  sources/         sample, iCal, Ticketmaster (add new feeds here)
  store.py         SQLite store, dedupe, feedback
  recommender.py   filters, scoring, MMR, optional Claude rerank
  quiz.py          the five questions
  main.py          FastAPI app and API
  static/          the quiz page (plain HTML/JS, mobile first)
evals/             labeled test set + metrics
scripts/ingest.py  pull all sources into the database
tests/             pytest suite
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/api/quiz` | The five questions and their options |
| POST | `/api/recommend` | `{"answers": {...}, "k": 5, "use_llm": false}` → ranked ideas with a reason |
| POST | `/api/feedback` | Store a 👍 / 👎 for an event |
| GET | `/api/health` | Status and event count |

## Roadmap

- [ ] Pilot with ~20 Boston friends, and replace hand labels with their feedback
- [ ] Evaluate the Claude re-ranker against the shipped ranker on the same test set
- [ ] Boston Calendar feed, venue iCal list, embeddings for better text matching
- [ ] "Bored in Yerevan": the same app for a second city

---

Built by [Eliza Vardanyan](https://www.linkedin.com/in/eliza-vardanyan), a data analyst in Boston working on location and consumer-behavior data. MIT licensed.
