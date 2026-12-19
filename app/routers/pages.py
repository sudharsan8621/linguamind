"""Public pages (home)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.config import settings
from app.database import check_db
from app.startup import get_boot_info
from app.web import render

router = APIRouter()

CURRENT_PHASE = 10

FEATURES = [
    {"title": "Placement Test", "tamil": "நிலை தேர்வு",
     "text": "An adaptive test of about 20 questions finds your level from A1 to C2.", "phase": 4},
    {"title": "Vocabulary Builder", "tamil": "சொல்லகராதி",
     "text": "Daily words with Tamil meanings, examples and spaced repetition.", "phase": 5},
    {"title": "Grammar Checker", "tamil": "இலக்கணச் சரிபார்ப்பு",
     "text": "Find mistakes in your sentences and learn why, with a Tamil hint.", "phase": 6},
    {"title": "Writing Practice", "tamil": "எழுத்துப் பயிற்சி",
     "text": "Write a paragraph and get a score and clear feedback from a local model.", "phase": 6},
    {"title": "Reading Practice", "tamil": "வாசிப்புப் பயிற்சி",
     "text": "Stories and passages that match your level, with questions and a Tamil word list.", "phase": 7},
    {"title": "Mistake Tracker", "tamil": "தவறு கண்காணிப்பு",
     "text": "Find your weak topics and get the next lessons recommended for you.", "phase": 8},
    {"title": "Progress and Rewards", "tamil": "முன்னேற்றம்",
     "text": "Streaks, XP, badges, a weekly leaderboard and progress charts.", "phase": 8},
    {"title": "Admin Panel", "tamil": "நிர்வாகப் பலகை",
     "text": "Manage lessons, words, questions and passages, and watch model performance.", "phase": 3},
]

PHASES = [
    (1, "Deployable app and database check"),
    (2, "Accounts and roles"),
    (3, "Content and admin panel"),
    (4, "Placement test"),
    (5, "Vocabulary builder"),
    (6, "Grammar checker and writing practice"),
    (7, "Reading practice"),
    (8, "Progress and rewards"),
    (9, "Daily auto-retrain"),
    (10, "Polish and final check"),
]


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    context = {
        "active": "home",
        "db": check_db(),
        "boot": get_boot_info(),
        "env": settings.env,
        "features": FEATURES,
        "phases": PHASES,
        "current_phase": CURRENT_PHASE,
        "progress": CURRENT_PHASE * 10,
        "now": datetime.now(timezone.utc),
    }
    return render(request, "home.html", context)
