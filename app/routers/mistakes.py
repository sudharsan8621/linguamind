"""Mistake Tracker pages: weak topics, lessons and short practice sets."""
import re
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app import database, mistake_service
from app.auth import flash, require_user
from app.database import get_db
from app.models.user import User
from app.security import verify_csrf
from app.web import render

router = APIRouter()

TOKEN_KEY = "mp_token"  # session key: the practice set that is waiting for answers
TOPIC_RE = re.compile(r"[a-z0-9_]{1,40}")


def _valid_topic(topic):
    topic = (topic or "").strip().lower()
    if not TOPIC_RE.fullmatch(topic):
        raise HTTPException(status_code=404)
    return topic


@router.get("/mistakes")
def mistakes_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    data = mistake_service.overview(db, user)
    data["active"] = "mistakes"
    return render(request, "mistakes_home.html", data)


@router.get("/mistakes/lesson/{lesson_id}")
def lesson_view(lesson_id: int, request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    lesson = mistake_service.get_lesson(db, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404)
    data = mistake_service.lesson_page(db, user, lesson)
    data["active"] = "mistakes"
    return render(request, "lesson_view.html", data)


@router.get("/mistakes/practice/{topic}")
def practice_page(topic: str, request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    topic = _valid_topic(topic)
    questions = mistake_service.build_set(db, user, topic)
    if not questions:
        raise HTTPException(status_code=404)
    # Remember which questions were shown; the form can only answer these (and only once).
    request.scope["session"][TOKEN_KEY] = {
        "topic": topic,
        "ids": [q.id for q in questions],
        "t": time.time(),
    }
    data = mistake_service.practice_context(db, user, topic, questions)
    data["active"] = "mistakes"
    return render(request, "mistake_practice.html", data)


def _process_submit(request, user, topic, data):
    session = request.scope["session"]
    token = session.get(TOKEN_KEY)
    ids = []
    if isinstance(token, dict) and token.get("topic") == topic:
        try:
            ids = [int(i) for i in token.get("ids", [])]
        except (TypeError, ValueError):
            ids = []
    if not ids:
        flash(request, "This practice set has expired. Here is a fresh one.", "info")
        return RedirectResponse(f"/mistakes/practice/{topic}", status_code=303)

    with database.SessionLocal() as db:
        row = db.get(User, user.id)
        questions = mistake_service.load_set(db, ids)
        if not questions:
            session.pop(TOKEN_KEY, None)
            flash(request, "This practice set is not available any more.", "info")
            return RedirectResponse("/mistakes", status_code=303)
        valid_ids = [q.id for q in questions]
        answers = mistake_service.parse_answers(data, valid_ids)
        if len(answers) < len(valid_ids):
            context = mistake_service.practice_context(
                db, row, topic, questions, chosen=answers, error="Please answer every question before you submit."
            )
            context["active"] = "mistakes"
            return render(request, "mistake_practice.html", context, 400)
        seconds = max(0.0, time.time() - float(token.get("t", time.time())))
        result = mistake_service.grade(db, row, topic, questions, answers, seconds)
        session.pop(TOKEN_KEY, None)  # one set can be submitted only once
        result["active"] = "mistakes"
        return render(request, "mistake_practice_result.html", result)


@router.post("/mistakes/practice/{topic}")
async def practice_submit(topic: str, request: Request, user: User = Depends(require_user)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    topic = _valid_topic(topic)
    data = {key: str(value) for key, value in form.items()}
    return await run_in_threadpool(_process_submit, request, user, topic, data)
