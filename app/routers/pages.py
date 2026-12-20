"""Public pages (home)."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.web import render

router = APIRouter()

FEATURES = [
    {"title": "Placement Test", "tamil": "நிலை தேர்வு", "url": "/placement",
     "text": "An adaptive test of about 20 questions finds your level from A1 to C2."},
    {"title": "Vocabulary Builder", "tamil": "சொல்லகராதி", "url": "/vocab",
     "text": "Daily words with Tamil meanings, examples and spaced repetition."},
    {"title": "Grammar Checker", "tamil": "இலக்கணச் சரிபார்ப்பு", "url": "/grammar",
     "text": "Find mistakes in your sentences and learn why, with a Tamil hint."},
    {"title": "Writing Practice", "tamil": "எழுத்துப் பயிற்சி", "url": "/writing",
     "text": "Write a paragraph and get a score and clear feedback."},
    {"title": "Reading Practice", "tamil": "வாசிப்புப் பயிற்சி", "url": "/reading",
     "text": "Stories and passages that match your level, with questions and a Tamil word list."},
    {"title": "Mistake Tracker", "tamil": "தவறு கண்காணிப்பு", "url": "/mistakes",
     "text": "Find your weak topics and get the next lessons recommended for you."},
    {"title": "Progress and Rewards", "tamil": "முன்னேற்றம்", "url": "/progress",
     "text": "Streaks, XP, badges, a weekly leaderboard and progress charts."},
]

STEPS = [
    {"title": "Find your level", "tamil": "உங்கள் நிலையைக் கண்டறியுங்கள்",
     "text": "Take a short placement test. LinguaMind finds your level from A1 to C2."},
    {"title": "Practise every day", "tamil": "தினமும் பயிற்சி செய்யுங்கள்",
     "text": "Learn new words, check your grammar, write and read passages made for your level."},
    {"title": "Grow with feedback", "tamil": "கருத்துகளுடன் வளருங்கள்",
     "text": "See your weak topics, get the right lessons, and earn streaks and badges."},
]


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    context = {"active": "home", "features": FEATURES, "steps": STEPS}
    return render(request, "home.html", context)
