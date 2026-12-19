"""Reading Practice logic: choose passages, show one, grade the quiz and build the result page."""
import json
import math
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from markupsafe import Markup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants import LEVELS
from app.ml import reading_model
from app.models.content import Passage
from app.models.reading import ReadingAttempt

LETTERS = "ABCD"
XP_BASE = 5          # same values as progress_service (POINT_READING / POINT_READING_CORRECT)
XP_PER_CORRECT = 2
WORDS_PER_MINUTE = 120

LEVEL_INFO = {
    "A1": ("Beginner", "தொடக்க நிலை"),
    "A2": ("Elementary", "அடிப்படை நிலை"),
    "B1": ("Intermediate", "இடைநிலை"),
    "B2": ("Upper intermediate", "மேல் இடைநிலை"),
    "C1": ("Advanced", "உயர் நிலை"),
    "C2": ("Proficient", "தேர்ச்சி நிலை"),
}


# ----------------------------------------------------------------------------- helpers
def user_level(user) -> Tuple[str, bool]:
    """Learner level from the placement test. Returns (level, placement_done)."""
    for attr in ("level", "cefr_level", "current_level"):
        value = getattr(user, attr, None)
        if isinstance(value, str) and value.strip().upper() in LEVELS:
            return value.strip().upper(), True
    return "A1", False


def get_passage(db: Session, passage_id: int) -> Optional[Passage]:
    passage = db.get(Passage, passage_id)
    if passage is None or not passage.is_active:
        return None
    return passage


def _minutes(words: int) -> int:
    return max(1, math.ceil((words or 0) / WORDS_PER_MINUTE))


def _sorted_questions(passage: Passage):
    return sorted(passage.questions, key=lambda q: (q.position or 0, q.id))


def _glossary(passage: Passage) -> List[Tuple[str, str]]:
    out = []
    for line in (passage.glossary or "").splitlines():
        english, sep, tamil = line.partition("=")
        if sep and english.strip() and tamil.strip():
            out.append((english.strip(), tamil.strip()))
    return out


def _local(dt: datetime) -> str:
    """Times are stored in UTC; show Indian time."""
    return (dt + timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p")


def _chart(scores: List[int]) -> str:
    """Small rose bar chart of the latest scores (oldest on the left)."""
    if not scores:
        return ""
    width, height, base = 320, 150, 120
    n = len(scores)
    slot = width / n
    bar_w = min(34.0, slot * 0.6)
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Recent reading scores">']
    parts.append(f'<line x1="0" y1="{base}" x2="{width}" y2="{base}" stroke="#fecdd3" stroke-width="1"/>')
    for i, score in enumerate(scores):
        h = max(2.0, score / 100.0 * 90.0)
        x = i * slot + (slot - bar_w) / 2
        y = base - h
        fill = "#e11d48" if i == n - 1 else "#fda4af"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="4" fill="{fill}"/>')
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" '
            f'font-size="11" font-weight="700" fill="#4c0519">{score}%</text>'
        )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{base + 16}" text-anchor="middle" '
            f'font-size="11" fill="#1f2937">{i + 1}</text>'
        )
    parts.append("</svg>")
    return Markup("".join(parts))


def _pct(correct: int, total: int) -> int:
    return round(100.0 * correct / total) if total else 0


# -------------------------------------------------------------------------- home page
def home_data(db: Session, user) -> dict:
    level, placement_done = user_level(user)
    attempts = db.execute(
        select(ReadingAttempt).where(ReadingAttempt.user_id == user.id).order_by(ReadingAttempt.created_at)
    ).scalars().all()

    per_passage: Dict[int, dict] = {}
    scores = []
    for a in attempts:
        pct = _pct(a.correct_count or 0, a.total or 0)
        scores.append(pct)
        info = per_passage.setdefault(a.passage_id, {"attempts": 0, "best": 0})
        info["attempts"] += 1
        info["best"] = max(info["best"], pct)

    passages = db.execute(
        select(Passage).where(Passage.is_active.is_(True), Passage.level == level).order_by(Passage.id)
    ).scalars().all()
    cards = []
    for p in passages:
        info = per_passage.get(p.id, {"attempts": 0, "best": 0})
        words = p.word_count or len((p.body or "").split())
        cards.append({
            "id": p.id, "title": p.title, "topic": p.topic, "words": words,
            "minutes": _minutes(words), "questions": len(p.questions),
            "attempts": info["attempts"], "best": info["best"],
        })

    average = round(sum(scores) / len(scores)) if scores else 0
    level_en, level_ta = LEVEL_INFO.get(level, ("", ""))
    return {
        "level": level, "level_en": level_en, "level_ta": level_ta,
        "placement_done": placement_done,
        "passages_done": len(per_passage), "average": average,
        "cards": cards, "chart": _chart(scores[-8:]),
    }


# --------------------------------------------------------------------- reading page
def read_data(db: Session, user, passage: Passage, chosen: Optional[dict] = None, error: str = "") -> dict:
    level, _done = user_level(user)
    chosen = chosen or {}
    words = passage.word_count or len((passage.body or "").split())
    paragraphs = [p.strip() for p in (passage.body or "").split("\n\n") if p.strip()]
    sentences = len(reading_model._sentences(passage.body or ""))

    rows = db.execute(
        select(ReadingAttempt).where(
            ReadingAttempt.user_id == user.id, ReadingAttempt.passage_id == passage.id
        )
    ).scalars().all()
    previous_best = max((_pct(a.correct_count or 0, a.total or 0) for a in rows), default=None)

    # The local model gives its own opinion of the passage level (shown as an "AI difficulty check").
    check = None
    prediction = reading_model.predict_level(db, passage.body or "")
    if prediction:
        check = {
            "level": prediction["level"],
            "confidence": round(prediction["confidence"] * 100),
            "match": prediction["level"] == level,
        }

    questions = []
    for q in _sorted_questions(passage):
        texts = [q.option_a, q.option_b, q.option_c, q.option_d]
        questions.append({
            "id": q.id, "prompt": q.prompt,
            "options": list(zip(LETTERS, texts)),
            "chosen": chosen.get(q.id),
        })
    return {
        "passage": passage, "words": words, "minutes": _minutes(words),
        "paragraphs": paragraphs, "sentences": sentences,
        "attempts": len(rows), "previous_best": previous_best,
        "check": check, "glossary": _glossary(passage), "questions": questions, "error": error,
    }


# --------------------------------------------------------------------------- grading
def read_chosen(form, passage: Passage) -> Dict[int, str]:
    """Collect the chosen letter for each question from the submitted form (ignores anything invalid)."""
    chosen = {}
    for q in passage.questions:
        value = str(form.get(f"q{q.id}") or "").strip().upper()
        if len(value) == 1 and value in LETTERS:
            chosen[q.id] = value
    return chosen


def submit(db: Session, user, passage: Passage, chosen: Dict[int, str],
           seconds: Optional[float]) -> Tuple[Optional[ReadingAttempt], str]:
    questions = _sorted_questions(passage)
    if not questions:
        return None, "This passage has no questions yet."
    if len(chosen) < len(questions):
        return None, "Please answer every question before you submit."

    items = []
    correct = 0
    for q in questions:
        letter = chosen[q.id]
        is_right = LETTERS.index(letter) == q.correct_index
        correct += 1 if is_right else 0
        items.append({"q": q.id, "chosen": letter, "correct": is_right})

    level, _done = user_level(user)
    attempt = ReadingAttempt(
        user_id=user.id, passage_id=passage.id, level=passage.level, user_level=level,
        correct_count=correct, total=len(questions),
        answers=json.dumps({"items": items}), time_taken=seconds,
    )
    db.add(attempt)
    # Older XP counter on the user row (if present); weekly points are also computed from the attempt rows.
    if hasattr(user, "xp"):
        user.xp = (user.xp or 0) + XP_BASE + correct * XP_PER_CORRECT
    db.commit()
    db.refresh(attempt)
    return attempt, ""


# ---------------------------------------------------------------------- result page
def get_result(db: Session, user_id: int, attempt_id: int) -> Optional[dict]:
    attempt = db.get(ReadingAttempt, attempt_id)
    if attempt is None or attempt.user_id != user_id:
        return None
    passage = db.get(Passage, attempt.passage_id)
    if passage is None:
        return None

    try:
        saved = json.loads(attempt.answers or "{}").get("items", [])
    except (ValueError, AttributeError):
        saved = []
    chosen = {int(i.get("q")): i.get("chosen") for i in saved if isinstance(i, dict) and i.get("q") is not None}

    review = []
    for q in _sorted_questions(passage):
        texts = [q.option_a, q.option_b, q.option_c, q.option_d]
        options = []
        for index, (letter, text) in enumerate(zip(LETTERS, texts)):
            options.append({
                "letter": letter, "text": text,
                "is_right": index == q.correct_index,
                "is_chosen": chosen.get(q.id) == letter,
            })
        review.append({"prompt": q.prompt, "options": options, "explanation": q.explanation})

    correct, total = attempt.correct_count or 0, attempt.total or 0
    pct = _pct(correct, total)
    if pct >= 90:
        message, message_ta = "Excellent reading!", "அருமையான வாசிப்பு!"
    elif pct >= 60:
        message, message_ta = "Good job! Keep going.", "நன்று! தொடர்ந்து முயலுங்கள்."
    else:
        message, message_ta = "Read the passage again and try once more.", "மீண்டும் படித்து மறுபடி முயலுங்கள்."

    # Suggest another passage of the same level, preferring one the learner has not read yet.
    read_ids = {
        pid for (pid,) in db.execute(
            select(ReadingAttempt.passage_id).where(ReadingAttempt.user_id == user_id)
        ).all()
    }
    others = db.execute(
        select(Passage).where(
            Passage.is_active.is_(True), Passage.level == passage.level, Passage.id != passage.id
        ).order_by(Passage.id)
    ).scalars().all()
    unread = [p for p in others if p.id not in read_ids]
    next_passage = (unread or others or [None])[0]

    return {
        "passage": passage, "correct": correct, "total": total, "pct": pct,
        "xp": XP_BASE + correct * XP_PER_CORRECT,
        "message": message, "message_ta": message_ta,
        "seconds": attempt.time_taken, "when": _local(attempt.created_at) if attempt.created_at else "",
        "review": review, "glossary": _glossary(passage), "next_passage": next_passage,
    }


def start_marker(passage_id: int) -> dict:
    """Stored in the session when a passage is opened, to measure reading time."""
    return {"id": passage_id, "t": time.time()}


def elapsed_seconds(marker, passage_id: int) -> Optional[float]:
    try:
        if marker and int(marker.get("id")) == passage_id:
            value = time.time() - float(marker.get("t"))
            if 0 < value < 6 * 3600:
                return round(value, 1)
    except (TypeError, ValueError, AttributeError):
        pass
    return None
