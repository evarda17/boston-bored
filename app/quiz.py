"""The quiz. Short on purpose: five questions, every one multi-select."""
from .models import CATEGORIES, COMPANY, NEIGHBORHOODS

QUIZ = [
    {"key": "mood", "question": "What are you in the mood for?", "hint": "Pick as many as you like",
     "options": [{"value": k, "label": v} for k, v in CATEGORIES.items()]},
    {"key": "company", "question": "Who's coming?", "hint": "Pick all that apply",
     "options": [{"value": k, "label": v} for k, v in COMPANY.items()]},
    {"key": "when", "question": "When?", "hint": "Pick all that work",
     "options": [{"value": "now", "label": "Right now"}, {"value": "tonight", "label": "Tonight"},
                 {"value": "weekend", "label": "This weekend"}, {"value": "week", "label": "Anytime this week"}]},
    {"key": "budget", "question": "Budget?", "hint": "Pick all that are OK",
     "options": [{"value": "free", "label": "Free"}, {"value": "under_20", "label": "Under $20"},
                 {"value": "under_50", "label": "Under $50"}, {"value": "any", "label": "Doesn't matter"}]},
    {"key": "area", "question": "Where?", "hint": "Pick all that are close enough",
     "options": [{"value": k, "label": v} for k, v in NEIGHBORHOODS.items()]},
]
