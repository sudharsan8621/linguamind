"""Placement test pages: intro, question, answer, result."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import placement_service as svc
from app.auth import flash, require_user
from app.charts import bar_chart_svg
from app.constants import LEVEL_INFO
from app.database import get_db
from app.ml.adaptive import MAX_QUESTIONS
from app.models.content import Question
from app.models.user import User
from app.security import verify_csrf
from app.web import render

router = APIRouter()


@router.get("/placement")
def placement_intro(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    active_session = svc.get_active_session(db, user.id)
    last_session = svc.get_last_finished(db, user.id)
    level_en, level_ta = LEVEL_INFO.get(user.level, LEVEL_INFO["A1"])
    resume = {"count": active_session.question_count} if active_session is not None else None
    last = None
    if last_session is not None:
        last = {
            "level": last_session.final_level,
            "date": last_session.finished_at.strftime("%d %b %Y") if last_session.finished_at else "",
        }
    context = {
        "active": "dashboard",
        "user": user,
        "level_en": level_en,
        "level_ta": level_ta,
        "resume": resume,
        "last": last,
        "max_questions": MAX_QUESTIONS,
    }
    return render(request, "placement_intro.html", context)


@router.post("/placement/start")
def placement_start(
    request: Request,
    csrf_token: str = Form(""),
    fresh: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    svc.start_session(db, user.id, fresh=bool(fresh))
    return RedirectResponse("/placement/question", status_code=303)


@router.get("/placement/question")
def placement_question(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    session = svc.get_active_session(db, user.id)
    if session is None:
        return RedirectResponse("/placement", status_code=303)
    question = svc.current_question(db, session)
    if question is None:
        if (session.question_count or 0) == 0:
            flash(request, "No placement questions are available yet. Please ask an admin to add some.", "error")
            return RedirectResponse("/dashboard", status_code=303)
        svc.finish_session(db, session)
        return RedirectResponse("/placement/result", status_code=303)
    context = {
        "active": "dashboard",
        "question": question,
        "options": list(zip(svc.LETTERS, question.options)),
        "number": (session.question_count or 0) + 1,
        "percent": round(100 * (session.question_count or 0) / MAX_QUESTIONS),
        "max_questions": MAX_QUESTIONS,
    }
    return render(request, "placement_question.html", context)


@router.post("/placement/answer")
def placement_answer(
    request: Request,
    question_id: str = Form(""),
    choice: str = Form(""),
    skip: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    session = svc.get_active_session(db, user.id)
    if session is None:
        return RedirectResponse("/placement", status_code=303)
    try:
        qid = int(question_id)
    except ValueError:
        return RedirectResponse("/placement/question", status_code=303)
    # A stale page or a double click must never be counted twice.
    if session.current_question_id != qid:
        return RedirectResponse("/placement/question", status_code=303)
    question = db.get(Question, qid)
    if question is None:
        session.current_question_id = None
        db.commit()
        return RedirectResponse("/placement/question", status_code=303)

    letter = None
    if not skip:
        picked = choice.strip().upper()
        if len(picked) != 1 or picked not in svc.LETTERS:
            flash(request, "Please choose an answer, or press \"I don't know\".", "error")
            return RedirectResponse("/placement/question", status_code=303)
        letter = picked
    svc.record_answer(db, session, question, letter, user.level)
    return RedirectResponse("/placement/question", status_code=303)


@router.get("/placement/result")
def placement_result(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    session = svc.get_last_finished(db, user.id)
    if session is None:
        if svc.get_active_session(db, user.id) is not None:
            return RedirectResponse("/placement/question", status_code=303)
        return RedirectResponse("/placement", status_code=303)
    result = svc.build_result(db, session)
    chart = ""
    if result["prob_items"]:
        try:
            labels = [level for level, _ in result["prob_items"]]
            values = [percent for _, percent in result["prob_items"]]
            chart = bar_chart_svg(labels, values, "Model confidence by level (%)")
        except Exception:  # noqa: BLE001 - the page still works without the chart
            chart = ""
    return render(
        request,
        "placement_result.html",
        {"active": "dashboard", "user": user, "r": result, "chart": chart},
    )
