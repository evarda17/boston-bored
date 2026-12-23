# Bored in Boston?

A small web app that asks five quick questions and suggests a short list of things to do in Boston.

<p align="center">
  <img src="docs/quiz.png" width="280" alt="Quiz screen">
  &nbsp;&nbsp;
  <img src="docs/results.png" width="280" alt="Results screen">
</p>

**Try it on your phone:** https://evarda17.github.io/boston-bored/ — Boston and Yerevan, in English, Russian and Armenian (sample events).

## Why

Event sites show you everything at once. This app keeps it simple: tell it your mood, who you're with, when, your budget and where. It returns **five varied ideas**, each with a one-line reason. Every question is multi-select, because "I'm up for dancing *or* food" is how people actually decide.

## Related writing

[The December glow-up: holiday light shows and foot traffic](https://www.precisely.com/blog/cat-location-intelligence/the-december-glow-up-holiday-light-shows-and-foot-traffic/) (Precisely blog, Dec 2026): an interactive analysis of anonymized visit data at 36 zoos and botanical gardens and three downtown tree lightings. Venues with holiday light shows were a median 46% busier than in early November, while zoos without shows were 32% quieter. It's the same question behind this app's "lights" mood: what actually gets people out of the house in winter.

## Web version

`docs/` holds a browser-only version (plain HTML and JavaScript, no server) that GitHub Pages hosts for free. It uses the same ranking idea as the Python app, with simpler keyword text matching instead of TF-IDF, and supports more than one city:

- **Cities:** Boston and Yerevan (`docs/data/<city>.json`)
- **Languages:** English, Russian and Armenian
- **Links:** `?city=yerevan&lang=ru` opens Yerevan in Russian

## Quick start

```bash
git clone https://github.com/evarda17/boston-bored.git
cd boston-bored
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000. The app starts with 42 sample events, so it works right away.

## How it works

1. **Collect events.** Each source (public calendar feeds, Ticketmaster, sample data) is converted into one common format and saved in a local SQLite database. Duplicates are merged.
2. **Filter.** Events outside your time, budget or neighborhoods are removed.
3. **Score.** Each remaining event gets a score:
   - 55%: how many of your chosen moods it matches
   - 25%: text similarity between your answers and the event description (TF-IDF)
   - 20%: whether it suits who you're going with
4. **Keep it varied.** A diversity step (MMR) stops the list from being five of the same thing.
5. **Learn.** Every 👍 / 👎 is saved, to measure and improve the results over time.

## Measuring quality

`evals/queries.json` has 15 test cases: a set of answers plus the events a person would actually want to see. `python -m evals.run_eval` scores three versions of the ranking:

| Version | precision@5 | recall@5 | nDCG@5 | variety |
|---|---|---|---|---|
| Mood only | 0.59 | 0.83 | 0.81 | 4.93 |
| Mood + text + company | 0.67 | 0.93 | 0.93 | 4.87 |
| **+ diversity (used in the app)** | 0.60 | 0.85 | 0.87 | **5.67** |

*Variety = the average number of different categories in the top 5.*

The extra signals improve relevance. The diversity step gives up a little relevance for more varied suggestions, which is the point of the app. The test set is small and hand-labeled, so these numbers are a regression check: the CI build fails if quality drops below a set floor.

## Adding real events

Copy `.env.example` to `.env`, add public calendar feeds (`.ics` links) or a free Ticketmaster API key, then run:

```bash
python -m scripts.ingest            # add --no-sample to skip the demo events
```

| Source | Status |
|---|---|
| Sample events (made up, for the demo) | ✅ |
| Public calendar feeds (.ics) | ✅ |
| Ticketmaster | ✅ |
| The Boston Calendar | Planned |
| Eventbrite | Planned |

## Project structure

```
app/
  main.py          web app and API
  quiz.py          the five questions
  recommender.py   filtering, scoring and diversity
  store.py         SQLite database
  classify.py      tags events with categories
  sources/         event sources (sample, calendar feeds, Ticketmaster)
  static/          the quiz page
evals/             test cases and quality metrics
scripts/ingest.py  loads events from all sources
tests/             unit and API tests
```

## Tests

```bash
pytest -q
python -m evals.run_eval
```

Both run automatically on every push.

## Next steps

- Pilot with friends in Boston and use their feedback as test data
- Add more Boston event sources
- Real events for Yerevan

---

Made by [Eliza Vardanyan](https://www.linkedin.com/in/eliza-vardanyan) in Boston. MIT License.
