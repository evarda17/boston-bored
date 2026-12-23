"""FastAPI app: serves the quiz page and a small JSON API."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .models import Answers, Recommendation
from .quiz import QUIZ
from .recommender import recommend
from .sources import SampleSource
from .store import DEFAULT_DB, Store

STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Boston Bored", version="0.1.0")
store = Store(os.getenv("BORED_DB", DEFAULT_DB))

# First run with an empty database: load the sample events so the demo works.
if store.count() == 0:
    store.upsert(SampleSource().fetch())


class RecommendRequest(BaseModel):
    answers: Answers
    k: int = 5
    use_llm: bool = False


class Feedback(BaseModel):
    event_id: str
    vote: int
    answers: Answers


@app.get("/api/health")
def health():
    return {"ok": True, "events": store.count()}


@app.get("/api/quiz")
def quiz():
    return QUIZ


@app.post("/api/recommend", response_model=list[Recommendation])
def get_recommendations(req: RecommendRequest):
    k = max(1, min(req.k, 10))
    return recommend(store.upcoming(), req.answers, k=k, use_llm=req.use_llm)


@app.post("/api/feedback")
def feedback(fb: Feedback):
    store.add_feedback(fb.event_id, fb.vote, fb.answers.model_dump())
    return store.feedback_summary()


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
