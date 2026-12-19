"""Mistake Tracker: weak topics, recommended lessons and short practice sets.

Every wrong answer is already saved in the interactions table by the other modules.
This service only reads that log (weak topic ML lives in app/ml/weak_topics.py) and
saves the answers of the practice sets it creates itself.
"""
import logging
import random
import time

from sqlalchemy import case, func, select

from app.constants import LEVELS
from app.ml.weak_topics import PROMPT_KINDS, recommend_lessons, topic_label, weak_topics
from app.models.content import Lesson, Question
from app.models.learning import Interaction
from app.progress_service import _to_local_date, local_day_start_utc, local_today

log = logging.getLogger("linguamind.mistakes")

LETTERS = ("A", "B", "C", "D")
SET_SIZE = 5
XP_PER_CORRECT = 2
XP_ALL_RIGHT_BONUS = 3
DAILY_XP_ANSWERS = 40  # XP stops after 40 practice answers a day (no farming)
PRACTICE_KINDS = ("practice", "placement")  # question kinds used for practice sets

KIND_LABELS = {
    "placement": "Placement test",
    "practice": "Practice",
    "grammar": "Grammar Checker",
    "reading": "Reading Practice",
    "vocabulary": "Vocabulary",
    "vocab": "Vocabulary",
}


def _level_index(level):
    return LEVELS.index(level) if level in LEVELS else 0


# ---------- overview ----------
def _question_counts(db, topics):
    if not topics:
        return {}
    rows = db.execute(
        select(Question.topic, func.count(Question.id))
        .where(
            Question.is_active.is_(True),
            Question.kind.in_(PRACTICE_KINDS),
            Question.topic.in_(topics),
        )
        .group_by(Question.topic)
    ).all()
    return {topic: int(count) for topic, count in rows}


def _totals(db, user_id):
    wrong_expr = func.sum(case((Interaction.correct.is_(False), 1), else_=0))
    total, wrong = db.execute(
        select(func.count(Interaction.id), wrong_expr).where(
            Interaction.user_id == user_id, Interaction.is_synthetic.is_(False)
        )
    ).one()
    total, wrong = int(total or 0), int(wrong or 0)
    return total, wrong


def _recent_mistakes(db, user_id, limit=10):
    rows = db.scalars(
        select(Interaction)
        .where(
            Interaction.user_id == user_id,
            Interaction.is_synthetic.is_(False),
            Interaction.correct.is_(False),
        )
        .order_by(Interaction.created_at.desc())
        .limit(limit)
    ).all()
    qids = [r.question_id for r in rows if r.kind in PROMPT_KINDS and r.question_id]
    questions = {}
    if qids:
        questions = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(qids))).all()}
    items = []
    for r in rows:
        kind_label = KIND_LABELS.get(r.kind, (r.kind or "Practice").title())
        q = questions.get(r.question_id) if r.kind in PROMPT_KINDS else None
        prompt, right, yours = f"{kind_label} question", "", ""
        if q is not None:
            prompt = q.prompt
            right = q.options[q.correct_index] if 0 <= q.correct_index < 4 else ""
            if r.chosen in LETTERS:
                yours = q.options[LETTERS.index(r.chosen)]
        items.append(
            {
                "prompt": prompt,
                "right": right,
                "yours": yours,
                "topic": r.topic or "general",
                "label": topic_label(r.topic),
                "kind": kind_label,
                "when": _to_local_date(r.created_at).strftime("%d %b") if r.created_at else "",
            }
        )
    return items


def overview(db, user):
    """Everything the /mistakes page shows."""
    weak = weak_topics(db, user.id)
    counts = _question_counts(db, [w["topic"] for w in weak])
    for w in weak:
        n = counts.get(w["topic"], 0)
        w["practice_count"] = n
        if n:
            w["action_url"], w["action_label"] = f"/mistakes/practice/{w['topic']}", "Practice now"
        elif w["topic"] == "vocabulary":
            w["action_url"], w["action_label"] = "/vocab", "Review words"
        else:
            w["action_url"], w["action_label"] = "/grammar", "Check your grammar"
    recs = recommend_lessons(db, user, weak)
    fallback = []
    if not weak:
        fallback = db.scalars(
            select(Lesson)
            .where(Lesson.is_active.is_(True), Lesson.level == user.level)
            .order_by(Lesson.position, Lesson.id)
            .limit(3)
        ).all()
    total, wrong = _totals(db, user.id)
    return {
        "weak": weak,
        "recs": recs,
        "fallback": fallback,
        "recent": _recent_mistakes(db, user.id),
        "total_answers": total,
        "total_wrong": wrong,
        "accuracy": round(100.0 * (total - wrong) / total) if total else 0,
    }


# ---------- lessons ----------
def get_lesson(db, lesson_id):
    lesson = db.get(Lesson, lesson_id)
    if lesson is None or not lesson.is_active:
        return None
    return lesson


def find_lesson(db, topic, level):
    """The lesson of a topic whose level is closest to the learner's level."""
    lessons = db.scalars(
        select(Lesson).where(Lesson.is_active.is_(True), Lesson.topic == topic)
    ).all()
    if not lessons:
        return None
    me = _level_index(level)
    return min(lessons, key=lambda l: (abs(_level_index(l.level) - me), l.position, l.id))


def lesson_page(db, user, lesson):
    count = _question_counts(db, [lesson.topic]).get(lesson.topic, 0)
    others = db.scalars(
        select(Lesson)
        .where(Lesson.is_active.is_(True), Lesson.topic == lesson.topic, Lesson.id != lesson.id)
        .order_by(Lesson.position, Lesson.id)
        .limit(4)
    ).all()
    return {
        "lesson": lesson,
        "examples": lesson.example_list,
        "topic": lesson.topic,
        "label": topic_label(lesson.topic),
        "practice_count": count,
        "others": others,
    }


# ---------- practice sets ----------
def build_set(db, user, topic):
    """Pick up to 5 questions of one topic: mistakes first, levels close to the learner's."""
    questions = db.scalars(
        select(Question)
        .where(
            Question.is_active.is_(True),
            Question.kind.in_(PRACTICE_KINDS),
            Question.topic == topic,
        )
        .limit(300)
    ).all()
    if not questions:
        return []
    wrong_ids = {
        r[0]
        for r in db.execute(
            select(Interaction.question_id).where(
                Interaction.user_id == user.id,
                Interaction.is_synthetic.is_(False),
                Interaction.correct.is_(False),
                Interaction.kind.in_(PROMPT_KINDS),
                Interaction.question_id.is_not(None),
            )
        ).all()
    }
    me = _level_index(user.level)
    rng = random.Random()
    ranked = sorted(
        questions,
        key=lambda q: (
            0 if q.id in wrong_ids else 1,  # questions the learner got wrong come first
            abs(_level_index(q.level) - me),  # then questions close to the learner's level
            rng.random(),
        ),
    )
    chosen = ranked[:SET_SIZE]
    rng.shuffle(chosen)
    return chosen


def load_set(db, ids):
    found = {
        q.id: q
        for q in db.scalars(
            select(Question).where(Question.id.in_(ids), Question.is_active.is_(True))
        ).all()
    }
    return [found[i] for i in ids if i in found]


def parse_answers(data, ids):
    """data holds q<id> = A-D. Returns id -> letter for valid answers only."""
    answers = {}
    for qid in ids:
        value = str(data.get(f"q{qid}", "")).strip().upper()
        if value in LETTERS:
            answers[qid] = value
    return answers


def question_cards(questions, chosen=None):
    chosen = chosen or {}
    return [
        {
            "id": q.id,
            "prompt": q.prompt,
            "level": q.level,
            "chosen": chosen.get(q.id),
            "options": list(zip(LETTERS, q.options)),
        }
        for q in questions
    ]


def practice_context(db, user, topic, questions, chosen=None, error=None):
    return {
        "topic": topic,
        "label": topic_label(topic),
        "questions": question_cards(questions, chosen),
        "error": error,
        "lesson": find_lesson(db, topic, user.level),
    }


def grade(db, row, topic, questions, answers, seconds):
    """Save every answer as an Interaction, give XP and build the review."""
    today_start = local_day_start_utc(local_today())
    done_today = int(
        db.scalar(
            select(func.count(Interaction.id)).where(
                Interaction.user_id == row.id,
                Interaction.is_synthetic.is_(False),
                Interaction.kind == "practice",
                Interaction.created_at >= today_start,
            )
        )
        or 0
    )
    per_question = min(max(seconds / max(len(questions), 1), 1.0), 120.0)
    ref = f"mp-{row.id}-{int(time.time())}"
    correct = 0
    review = []
    for q in questions:
        letter = answers[q.id]
        ok = LETTERS.index(letter) == q.correct_index
        correct += 1 if ok else 0
        db.add(
            Interaction(
                user_id=row.id,
                session_ref=ref,
                kind="practice",
                question_id=q.id,
                level=q.level,
                topic=q.topic,
                chosen=letter,
                correct=ok,
                time_taken=round(per_question, 1),
                user_level=row.level,
                is_synthetic=False,
            )
        )
        review.append(
            {
                "prompt": q.prompt,
                "correct": ok,
                "explanation": q.explanation,
                "tamil_hint": q.tamil_hint,
                "options": [
                    {
                        "letter": LETTERS[i],
                        "text": text,
                        "is_right": i == q.correct_index,
                        "is_chosen": LETTERS[i] == letter,
                    }
                    for i, text in enumerate(q.options)
                ],
            }
        )
    total = len(questions)
    xp = 0
    if done_today < DAILY_XP_ANSWERS:
        xp = correct * XP_PER_CORRECT
        if total >= 3 and correct == total:
            xp += XP_ALL_RIGHT_BONUS
    row.xp = (row.xp or 0) + xp
    db.commit()

    pct = round(100.0 * correct / total) if total else 0
    if pct >= 80:
        message, message_ta = "Great work! You are getting strong in this topic.", "அருமை! இந்தத் தலைப்பில் நீங்கள் நன்றாகத் தேறி வருகிறீர்கள்."
    elif pct >= 50:
        message, message_ta = "Good try! A little more practice will help.", "நல்ல முயற்சி! இன்னும் கொஞ்சம் பயிற்சி செய்யுங்கள்."
    else:
        message, message_ta = "Do not worry. Read the lesson and try again.", "கவலை வேண்டாம். பாடத்தைப் படித்து மீண்டும் முயலுங்கள்."
    return {
        "topic": topic,
        "label": topic_label(topic),
        "correct": correct,
        "total": total,
        "pct": pct,
        "xp": xp,
        "review": review,
        "message": message,
        "message_ta": message_ta,
        "lesson": find_lesson(db, topic, row.level),
        "again_url": f"/mistakes/practice/{topic}",
        "seconds": round(seconds),
    }
