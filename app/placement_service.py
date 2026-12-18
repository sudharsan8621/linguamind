"""Placement test workflow: sessions, question choice, answers and the final result.

The maths lives in app/ml (adaptive.py and level_model.py). This file only talks to the database.
"""
import json
import random
from datetime import datetime

from sqlalchemy import select

from app.constants import LEVEL_INFO, LEVELS
from app.ml import level_model, log
from app.ml.adaptive import MAX_QUESTIONS, N_LEVELS, estimate, is_finished, next_level
from app.models.content import Question
from app.models.learning import Interaction, PlacementSession
from app.models.user import User
from app.topics import TOPICS

LETTERS = "ABCD"
MAX_SECONDS = 180.0  # a learner who walks away is not counted as "very slow"
FIRST_PLACEMENT_XP = 50


def ref_for(session):
    """Interaction rows of one session share this reference."""
    return f"ps-{session.id}"


def get_active_session(db, user_id):
    return (
        db.execute(
            select(PlacementSession)
            .where(PlacementSession.user_id == user_id)
            .where(PlacementSession.status == "active")
            .order_by(PlacementSession.id.desc())
            .limit(1)
        )
        .scalars()
        .first()
    )


def get_last_finished(db, user_id):
    return (
        db.execute(
            select(PlacementSession)
            .where(PlacementSession.user_id == user_id)
            .where(PlacementSession.status == "finished")
            .order_by(PlacementSession.id.desc())
            .limit(1)
        )
        .scalars()
        .first()
    )


def start_session(db, user_id, fresh=False):
    """Continue the active session, or start a new one. fresh=True drops the old unfinished test."""
    active = get_active_session(db, user_id)
    if active is not None and fresh:
        active.status = "abandoned"
        db.commit()
        active = None
    if active is not None:
        return active
    session = PlacementSession(user_id=user_id, status="active", asked_ids="")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def session_answers(db, session):
    """Answers given so far, oldest first: list of (level_idx, correct, seconds, topic)."""
    rows = db.execute(
        select(Interaction.level, Interaction.correct, Interaction.time_taken, Interaction.topic)
        .where(Interaction.session_ref == ref_for(session))
        .where(Interaction.kind == "placement")
        .order_by(Interaction.id)
    ).all()
    return [
        (LEVELS.index(level), bool(correct), float(secs or 0.0), topic)
        for level, correct, secs, topic in rows
        if level in LEVELS
    ]


def _asked_set(session):
    return {int(part) for part in (session.asked_ids or "").split(",") if part.strip().isdigit()}


def _pick_question(db, session, history):
    """Pick the next question: the level the adaptive model wants, never repeated, topics varied."""
    target = next_level([(lvl, ok) for lvl, ok, _, _ in history])
    asked = _asked_set(session)
    recent_topics = [item[3] for item in history[-2:]]
    # closest level first; the target level itself comes first
    order = sorted(range(N_LEVELS), key=lambda lv: (abs(lv - target), lv))
    for lv in order:
        rows = db.execute(
            select(Question.id, Question.topic)
            .where(Question.kind == "placement")
            .where(Question.is_active.is_(True))
            .where(Question.level == LEVELS[lv])
        ).all()
        candidates = [(qid, topic) for qid, topic in rows if qid not in asked]
        if not candidates:
            continue
        fresh = [c for c in candidates if c[1] not in recent_topics] or candidates
        chosen_id = random.choice(fresh)[0]
        question = db.get(Question, chosen_id)
        if question is not None:
            return question
    return None


def current_question(db, session):
    """The question the learner must answer now, or None when the test is over (or has no questions).

    The chosen question is stored in the session, so a page refresh shows the SAME question.
    """
    history = session_answers(db, session)
    if session.current_question_id:
        question = db.get(Question, session.current_question_id)
        if question is not None and question.is_active:
            return question
    _, sd = estimate([(lvl, ok) for lvl, ok, _, _ in history])
    if is_finished(len(history), sd):
        return None
    question = _pick_question(db, session, history)
    if question is None:
        return None
    session.current_question_id = question.id
    session.question_started_at = datetime.utcnow()
    session.asked_ids = ((session.asked_ids or "") + "," + str(question.id)).strip(",")
    db.commit()
    return question


def record_answer(db, session, question, letter, user_level):
    """Save one answer as an interaction row (this is also future training data)."""
    correct = letter is not None and LETTERS.index(letter) == question.correct_index
    elapsed = 0.0
    if session.question_started_at is not None:
        elapsed = (datetime.utcnow() - session.question_started_at).total_seconds()
    elapsed = round(min(max(elapsed, 1.0), MAX_SECONDS), 1)
    db.add(
        Interaction(
            user_id=session.user_id,
            session_ref=ref_for(session),
            kind="placement",
            question_id=question.id,
            level=question.level,
            topic=question.topic,
            chosen=letter,
            correct=bool(correct),
            time_taken=elapsed,
            user_level=user_level if user_level in LEVELS else None,
            is_synthetic=False,
        )
    )
    session.question_count = (session.question_count or 0) + 1
    if correct:
        session.correct_count = (session.correct_count or 0) + 1
    session.current_question_id = None
    session.question_started_at = None
    db.commit()
    return correct


def finish_session(db, session):
    """Predict the level (rule + ML), save it on the session and on the learner."""
    history = session_answers(db, session)
    rows = [(lvl, ok, secs) for lvl, ok, secs, _ in history]
    result = level_model.predict_placement(db, rows)

    session.status = "finished"
    session.finished_at = datetime.utcnow()
    session.final_level = result["level"]
    session.rule_level = result["rule_level"]
    session.ml_level = result["ml_level"]
    session.confidence = result["confidence"]
    session.theta = result["theta"]
    session.model_version = result["model_version"]
    session.probabilities = result["probabilities_json"]
    session.current_question_id = None

    user = db.get(User, session.user_id)
    if user is not None:
        first_time = not user.placement_done
        user.level = result["level"]
        user.placement_done = True
        if first_time:
            user.xp = (user.xp or 0) + FIRST_PLACEMENT_XP
    db.commit()
    log(
        f"Placement finished for user {session.user_id}: {result['level']} "
        f"(rule {result['rule_level']}, ML {result['ml_level']}, {len(rows)} answers)"
    )
    return result


def build_result(db, session):
    """Everything the result page needs, as plain Python values."""
    history = session_answers(db, session)
    total = len(history)
    right = sum(1 for item in history if item[1])

    per_level = []
    for idx, level in enumerate(LEVELS):
        asked = sum(1 for item in history if item[0] == idx)
        ok = sum(1 for item in history if item[0] == idx and item[1])
        per_level.append(
            {"level": level, "asked": asked, "right": ok, "percent": round(100 * ok / asked) if asked else 0}
        )

    try:
        probs = json.loads(session.probabilities or "{}")
    except ValueError:
        probs = {}
    prob_items = [(level, round(100 * float(probs.get(level, 0.0)))) for level in LEVELS] if probs else []

    wrong = {}
    for _, ok, _, topic in history:
        if not ok and topic in TOPICS:
            wrong[topic] = wrong.get(topic, 0) + 1
    weak = []
    for key, count in sorted(wrong.items(), key=lambda kv: (-kv[1], kv[0]))[:3]:
        info = TOPICS[key]
        weak.append(
            {
                "key": key,
                "english": info[0],
                "tamil": info[1],
                "hint": info[2] if len(info) > 2 else "",
                "wrong": count,
            }
        )

    level_en, level_ta = LEVEL_INFO.get(session.final_level, LEVEL_INFO["A1"])
    return {
        "level": session.final_level,
        "level_en": level_en,
        "level_ta": level_ta,
        "rule_level": session.rule_level,
        "ml_level": session.ml_level,
        "used_ml": session.ml_level is not None,
        "confidence_pct": round(100 * session.confidence) if session.confidence is not None else None,
        "model_version": session.model_version,
        "theta": round(session.theta, 2) if session.theta is not None else None,
        "questions": total,
        "correct": right,
        "accuracy_pct": round(100 * right / total) if total else 0,
        "avg_time": round(sum(item[2] for item in history) / total, 1) if total else 0,
        "per_level": per_level,
        "prob_items": prob_items,
        "weak_topics": weak,
        "finished_on": session.finished_at.strftime("%d %b %Y") if session.finished_at else "",
    }
